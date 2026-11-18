"""Executa o pipeline completo da Sprint 2, do arquivo bruto ao diagnóstico.

Uso (a partir da raiz do repositório):
    python src/generate_data.py   # (opcional) recria os dados simulados
    python src/main.py            # roda tudo e grava data/processed e outputs
"""
import json

import pandas as pd

import benchmark as bm
import config as cfg
import diagnosis as dg
import ingestion
import integration
import model as ml
import quality
import telemetry as tl
import validacao_gabarito as vg
import viz


def salvar(df, nome, pasta=cfg.OUTPUTS, **kw):
    pasta.mkdir(parents=True, exist_ok=True)
    df.to_csv(pasta / nome, index=False, **kw)


def main():
    for p in (cfg.DATA_PROCESSED, cfg.OUTPUTS, cfg.FIGURAS):
        p.mkdir(parents=True, exist_ok=True)
    resumo = {}

    # 1) Ingestão e normalização --------------------------------------------
    print("[1/7] Ingestão e normalização")
    frota, custos, tele, log = ingestion.ingerir_tudo()
    salvar(log, "arquivos_processados.csv")
    resumo["registros_lidos"] = dict(zip(log["arquivo"], log["registros_lidos"].astype(int)))

    # 2) Verificações de qualidade ------------------------------------------
    print("[2/7] Verificações de qualidade")
    limpos, quar_c, rel_c = quality.verificar_custos(custos, frota)
    tele_limpa, quar_t, rel_t = quality.verificar_telemetria(tele, frota)
    relatorio = pd.concat([rel_c, rel_t], ignore_index=True)
    quarentena = pd.concat([quar_c, quar_t], ignore_index=True)
    salvar(relatorio, "relatorio_qualidade.csv")
    quarentena.to_csv(cfg.DATA_PROCESSED / "quarentena_registros.csv", index=False)
    resumo["custos_lidos"], resumo["custos_validos"] = int(len(custos)), int(len(limpos))
    resumo["custos_descartados"] = int(len(quar_c))
    resumo["telemetria_lida"], resumo["telemetria_valida"] = int(len(tele)), int(len(tele_limpa))
    resumo["telemetria_descartada"] = int(len(quar_t))

    # 3) Integração ---------------------------------------------------------
    print("[3/7] Integração e base mensal")
    padronizado = integration.exportar_padronizado(limpos)
    tele_limpa.drop(columns=["linha_origem"]).to_csv(cfg.DATA_PROCESSED / "telemetria_padronizada.csv", index=False)
    base = integration.construir_base_mensal(limpos, frota, tele_limpa)
    base.to_csv(cfg.DATA_PROCESSED / "base_integrada_mensal.csv", index=False)
    resumo["linhas_base_mensal"] = int(len(base))
    resumo["meses_sem_cobertura"] = base.loc[~base["cobertura_ok"], ["veiculo_id", "mes_ref"]].to_dict("records")

    # 4) Telemetria: anomalias ---------------------------------------------
    print("[4/7] Anomalias de telemetria")
    anom = tl.resumo_anomalias_por_veiculo(tele_limpa, frota)
    salvar(anom, "anomalias_telemetria_por_veiculo.csv")
    salvar(tl.evidencias_alertas(tele_limpa), "evidencias_anomalias_telemetria.csv")
    tele_veic = tl.resumo_telemetria_veiculo(tele_limpa)
    resumo["leituras_com_alerta_pct"] = float((tele_limpa["alerta"] != "OK").mean() * 100)

    # 5) Benchmark e gap ----------------------------------------------------
    print("[5/7] Benchmark e gap de eficiência")
    ind = bm.indicadores_veiculo(base, frota)
    ref = bm.referencias(ind)
    bench = bm.benchmark_grupos(ind)
    gaps = bm.gap_veiculos(ind, ref)
    gcat = bm.gap_categorias(ind, ref)
    salvar(ind, "indicadores_por_veiculo.csv")
    salvar(bench, "benchmark_grupos.csv")
    salvar(gaps[["ranking_gap", "veiculo_id", "grupo", "custo_km", "custo_km_ref", "gap_custo_km_abs", "gap_custo_km_pct",
                 "consumo_kml", "consumo_kml_ref", "gap_consumo_pct"]], "gap_por_veiculo.csv")
    salvar(gcat, "gap_por_categoria.csv")
    salvar(bm.ranking_por_categoria(gcat), "ranking_gap_top3_por_categoria.csv")
    corr = bm.correlacoes(ind, gaps, tele_veic)
    corr.round(3).to_csv(cfg.OUTPUTS / "correlacoes.csv")

    # 6) Diagnóstico por regras --------------------------------------------
    print("[6/7] Diagnóstico por regras")
    diag = dg.diagnosticar(gaps, gcat)
    salvar(diag[["veiculo_id", "grupo", "custo_km", "custo_km_ref", "gap_custo_km_pct", "gap_consumo_pct", "nivel_regras",
                 "motivo_regras", "principal_desvio_categoria", "principal_desvio_rkm"]].round(3), "diagnostico_regras.csv")
    salvar(dg.dispersao_natural(ind).round(2), "dispersao_natural_por_grupo.csv")
    resumo["niveis_regras"] = diag["nivel_regras"].value_counts().to_dict()

    # 7) Modelo supervisionado ----------------------------------------------
    print("[7/7] Modelo supervisionado introdutório")
    dataset = ml.montar_dataset(base, ref)
    dataset.to_csv(cfg.DATA_PROCESSED / "dataset_modelo_mensal.csv", index=False)
    res = ml.treinar_e_avaliar(dataset, diag)
    ex = ml.exemplos(res["teste"])
    comp = ml.comparar_com_regras(res, dataset, diag)
    salvar(ex, "exemplos_previsoes_teste.csv")
    salvar(res["teste"][["veiculo_id", "mes_ref", "rotulo", "previsto", "prob_ineficiente", "previsto_mlp", "resultado"]].round(3),
           "previsoes_teste.csv")
    salvar(comp.round(3), "comparacao_regras_modelo.csv")
    pd.DataFrame({"atributo": res["importancias"].index, "importancia": res["importancias"].values.round(4),
                  "descricao": [ml.DESCRICAO_FEATURES[a] for a in res["importancias"].index]}).to_csv(
        cfg.OUTPUTS / "importancia_atributos.csv", index=False)
    (cfg.OUTPUTS / "arvore_decisao.txt").write_text(res["arvore_texto"], encoding="utf-8")
    resumo["modelo"] = dict(
        n_meses_total=int(len(dataset)), n_meses_rotulo_ineficiente=int(dataset["rotulo"].sum()),
        veiculos_treino=res["v_treino"], veiculos_teste=res["v_teste"], n_meses_treino=int(len(res["treino"])),
        n_meses_teste=int(len(res["teste"])), arvore_teste=res["metricas_arvore"], arvore_treino=res["metricas_treino"],
        mlp_teste=res["metricas_mlp"])
    ct = comp[comp["conjunto"] == "teste"]
    resumo["comparacao_teste"] = pd.crosstab(ct["nivel_regras"], ct["previsao_modelo"]).to_dict()

    # Validação contra o gabarito da simulação -------------------------------
    gab = vg.carregar_gabarito()
    v_q = vg.validar_qualidade(gab, quarentena, limpos)
    v_d, tab_d = vg.validar_diagnostico(gab, diag)
    salvar(v_q, "validacao_gabarito_qualidade.csv")
    salvar(tab_d, "validacao_gabarito_diagnostico.csv")
    resumo["validacao_qualidade_confere"] = f"{(v_q['confere'] == 'sim').sum()}/{len(v_q)}"
    resumo["validacao_diagnostico"] = v_d

    # Gráficos ----------------------------------------------------------------
    viz.fig_arquitetura()
    viz.fig_benchmark(diag)
    viz.fig_participacao(ind)
    viz.fig_ranking_gap(diag)
    viz.fig_gap_categoria(gcat)
    viz.fig_correlacao(corr)
    viz.fig_telemetria(anom)
    viz.fig_modelo(res)
    viz.fig_arvore(res)

    (cfg.OUTPUTS / "resumo_execucao.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("\nConcluído. Resultados em", cfg.OUTPUTS)
    print(json.dumps({k: resumo[k] for k in ["custos_lidos", "custos_validos", "niveis_regras", "validacao_qualidade_confere",
                                              "validacao_diagnostico"]}, ensure_ascii=False, indent=1))
    m = resumo["modelo"]["arvore_teste"]
    print(f"Árvore (teste): acurácia {m['acuracia']:.3f} | baseline {m['acuracia_baseline_sempre_eficiente']:.3f} | "
          f"recall ineficiente {m['recall_ineficiente']:.2f}")


if __name__ == "__main__":
    main()
