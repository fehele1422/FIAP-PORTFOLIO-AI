"""Módulo de DIAGNÓSTICO — modelo supervisionado introdutório.

Tarefa: classificar cada MÊS de cada veículo como "ineficiente" (1) ou não (0).

Rótulo  : 1 se o custo/km do mês supera a referência do grupo em >= 20 %
          (LIM_ROTULO_MENSAL, o mesmo limite do nível "ineficiente" das regras).
Atributos: indicadores operacionais e de utilização, TODOS relativos ao grupo
          (o custo/km total NÃO entra como atributo, para o modelo não
          "copiar" o rótulo): gap de consumo, gap de manutenção/km, gap de
          pedágio/km, participação do combustível, utilização (km do mês vs.
          grupo), % de leituras de telemetria com alerta, RPM médio relativo
          ao limite do ESP32 e temperatura média do motor.
Divisão : por VEÍCULO (70 % treino / 30 % teste, estratificada pelo nível das
          regras), para que meses do mesmo veículo não apareçam nos dois lados.
Algoritmo: Árvore de Decisão (profundidade máx. 3) — simples e interpretável.
          Opcional ("Ir além"): MLPClassifier para comparação.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

import config as cfg
from benchmark import EPS_REF

FEATURES = ["gap_consumo_pct", "gap_manutencao_pct", "gap_pedagio_pct", "part_combustivel_pct",
            "km_mes_rel_grupo", "pct_alertas_operacao", "rpm_rel_limite_pct", "temp_media"]

DESCRICAO_FEATURES = {
    "gap_consumo_pct": "% a mais de combustível por km vs. a mediana do grupo (no mês)",
    "gap_manutencao_pct": "gasto de manutenção por km vs. a mediana do grupo, em % (no mês)",
    "gap_pedagio_pct": "gasto de pedágio por km vs. a mediana do grupo, em % (no mês)",
    "part_combustivel_pct": "participação do combustível no custo total do mês (%)",
    "km_mes_rel_grupo": "km rodados no mês vs. a mediana do grupo (%) — utilização",
    "pct_alertas_operacao": "% de leituras do mês com TEMP_ALTA, RPM_ALTO ou VEL_ALTA (telemetria)",
    "rpm_rel_limite_pct": "RPM médio do mês como % do limite de RPM do ESP32 do porte",
    "temp_media": "temperatura média do motor no mês (°C)",
}


def montar_dataset(base, ref):
    d = base[base["cobertura_ok"]].merge(ref, on="grupo", how="left").copy()
    d["gap_custo_km_mes_pct"] = (d["custo_km"] / d["custo_km_ref"] - 1) * 100
    d["gap_consumo_pct"] = (d["consumo_kml_ref"] / d["consumo_kml"] - 1) * 100
    d["gap_manutencao_pct"] = np.where(d["custo_manutencao_km_ref"] > EPS_REF,
                                       (d["manutencao"] / d["km_rodados"]) / d["custo_manutencao_km_ref"] * 100 - 100, np.nan)
    d["gap_pedagio_pct"] = np.where(d["custo_pedagio_km_ref"] > EPS_REF,
                                    (d["pedagio"] / d["km_rodados"]) / d["custo_pedagio_km_ref"] * 100 - 100, np.nan)
    d["part_combustivel_pct"] = d["combustivel"] / d["custo_total"] * 100
    d["km_mes_rel_grupo"] = (d["km_rodados"] / d.groupby("grupo")["km_rodados"].transform("median") - 1) * 100
    d["rpm_rel_limite_pct"] = d["rpm_medio"] / d["porte"].map(lambda p: cfg.LIMITES_TELEMETRIA[p]["rpm_max"]) * 100
    d["rotulo"] = (d["gap_custo_km_mes_pct"] >= cfg.LIM_ROTULO_MENSAL).astype(int)
    return d.dropna(subset=FEATURES).reset_index(drop=True)


def _metricas(y, pred):
    cm = confusion_matrix(y, pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    return dict(acuracia=float(accuracy_score(y, pred)),
                acuracia_baseline_sempre_eficiente=float((np.asarray(y) == 0).mean()),
                tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp),
                recall_ineficiente=float(tp / (tp + fn)) if (tp + fn) else float("nan"),
                precisao_ineficiente=float(tp / (tp + fp)) if (tp + fp) else float("nan"),
                n=int(len(y)), n_ineficientes=int((np.asarray(y) == 1).sum()))


def treinar_e_avaliar(dataset, diag):
    """Treina a árvore (e, opcionalmente, um MLP) e avalia nos veículos de teste."""
    veic = diag[["veiculo_id", "nivel_regras"]]
    v_treino, v_teste = train_test_split(veic["veiculo_id"], test_size=cfg.TAMANHO_TESTE,
                                         stratify=veic["nivel_regras"], random_state=cfg.RANDOM_STATE)
    v_treino, v_teste = set(v_treino), set(v_teste)
    tr = dataset[dataset["veiculo_id"].isin(v_treino)]
    te = dataset[dataset["veiculo_id"].isin(v_teste)].copy()

    arv = DecisionTreeClassifier(max_depth=cfg.ARVORE_PROFUNDIDADE, random_state=cfg.RANDOM_STATE)
    arv.fit(tr[FEATURES], tr["rotulo"])
    te["previsto"] = arv.predict(te[FEATURES])
    te["prob_ineficiente"] = arv.predict_proba(te[FEATURES])[:, 1]
    te["resultado"] = np.where(te["previsto"] == te["rotulo"], "acerto", "erro")
    m_arv = _metricas(te["rotulo"], te["previsto"])
    m_treino = _metricas(tr["rotulo"], arv.predict(tr[FEATURES]))

    mlp = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(16,), max_iter=3000, random_state=cfg.RANDOM_STATE))
    mlp.fit(tr[FEATURES], tr["rotulo"])
    te["previsto_mlp"] = mlp.predict(te[FEATURES])
    m_mlp = _metricas(te["rotulo"], te["previsto_mlp"])

    imp = pd.Series(arv.feature_importances_, index=FEATURES).sort_values(ascending=False)
    return dict(arvore=arv, mlp=mlp, treino=tr, teste=te, v_treino=sorted(v_treino), v_teste=sorted(v_teste),
                metricas_arvore=m_arv, metricas_treino=m_treino, metricas_mlp=m_mlp, importancias=imp,
                arvore_texto=export_text(arv, feature_names=FEATURES))


def exemplos(teste, n=4):
    """Exemplos de previsões corretas e incorretas (conjunto de teste)."""
    cols = ["veiculo_id", "mes_ref", "grupo", "gap_custo_km_mes_pct", "gap_consumo_pct", "gap_manutencao_pct",
            "pct_alertas_operacao", "rotulo", "previsto", "prob_ineficiente", "resultado"]
    erros = teste[teste["resultado"] == "erro"].sort_values("prob_ineficiente", ascending=False)
    acertos_pos = teste[(teste["resultado"] == "acerto") & (teste["rotulo"] == 1)].sort_values("prob_ineficiente", ascending=False)
    acertos_neg = teste[(teste["resultado"] == "acerto") & (teste["rotulo"] == 0)].sort_values("prob_ineficiente")
    ex = pd.concat([acertos_pos.head(n), acertos_neg.head(n), erros.head(2 * n)])
    ex = ex[cols].copy()
    ex["tipo"] = np.where(ex["resultado"] == "acerto",
                          np.where(ex["rotulo"] == 1, "acerto: ineficiente detectado", "acerto: eficiente reconhecido"),
                          np.where(ex["rotulo"] == 1, "erro: ineficiente NÃO detectado (falso negativo)",
                                   "erro: eficiente marcado como ineficiente (falso positivo)"))
    return ex.round(2).reset_index(drop=True)


def comparar_com_regras(res, dataset, diag):
    """Compara, por veículo, o nível das regras com a previsão do modelo.

    Previsão do modelo por veículo = "ineficiente" se >= 50 % dos meses forem
    previstos como ineficientes. Veículos de TREINO são marcados (in-sample)."""
    d = dataset.copy()
    d["previsto"] = res["arvore"].predict(d[FEATURES])
    v = d.groupby("veiculo_id").agg(n_meses=("mes_ref", "count"), meses_previstos_ineficiente=("previsto", "sum"),
                                    meses_rotulo_ineficiente=("rotulo", "sum")).reset_index()
    v["prop_meses_previstos_ineficiente"] = v["meses_previstos_ineficiente"] / v["n_meses"]
    v["previsao_modelo"] = np.where(v["prop_meses_previstos_ineficiente"] >= 0.5, "ineficiente", "eficiente")
    v["conjunto"] = np.where(v["veiculo_id"].isin(res["v_teste"]), "teste", "treino")
    out = diag[["veiculo_id", "grupo", "gap_custo_km_pct", "gap_consumo_pct", "nivel_regras"]].merge(v, on="veiculo_id")

    def _leitura(r):
        if r["nivel_regras"] == "ineficiente":
            return "coincide" if r["previsao_modelo"] == "ineficiente" else "diverge (modelo mais brando)"
        if r["nivel_regras"] == "eficiente":
            return "coincide" if r["previsao_modelo"] == "eficiente" else "diverge (modelo mais severo)"
        return "regras: atenção (faixa intermediária) — modelo: " + r["previsao_modelo"]

    out["leitura"] = out.apply(_leitura, axis=1)
    return out.sort_values(["conjunto", "gap_custo_km_pct"], ascending=[False, False]).reset_index(drop=True)
