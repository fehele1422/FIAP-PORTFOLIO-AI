"""Validação do pipeline contra o GABARITO da simulação.

Só faz sentido porque os dados são simulados: sabemos exatamente quais
inconsistências e ineficiências foram injetadas (data/simulacao/). O pipeline
NUNCA lê o gabarito para decidir nada; ele só é usado aqui, depois, para
conferir se o que foi detectado bate com o que foi inserido.
"""
import json

import pandas as pd

import config as cfg

# tipo injetado -> motivo de quarentena esperado
MAPA_QUARENTENA = {
    "valor_negativo": "valor_negativo_ou_zero",
    "volume_incoerente_acima_do_tanque": "valor_incoerente",
    "km_zero_consumo_implausivel": "valor_incoerente",
    "valor_incoerente_acima_do_maximo": "valor_incoerente",
    "sensor_temperatura_invalido_-999": "valor_incoerente",
    "velocidade_incoerente_350": "valor_incoerente",
    "placa_vazia": "campo_obrigatorio_vazio",
    "valor_vazio": "campo_obrigatorio_vazio",
    "valor_nulo": "campo_obrigatorio_vazio",
    "veiculo_vazio": "campo_obrigatorio_vazio",
    "rpm_vazio": "campo_obrigatorio_vazio",
    "veiculo_inexistente": "veiculo_inexistente",
    "data_invalida": "data_invalida",
    "data_fora_do_periodo": "data_fora_periodo",
    "registro_duplicado": "registro_duplicado",
}


def carregar_gabarito():
    return json.loads(cfg.ARQ_GABARITO.read_text(encoding="utf-8"))


def validar_qualidade(gab, quarentena_total, limpos):
    esperado = {}
    for arq, tipos in gab["inconsistencias_injetadas"].items():
        for t, q in tipos.items():
            if t in MAPA_QUARENTENA:
                k = (arq, MAPA_QUARENTENA[t])
                esperado[k] = esperado.get(k, 0) + q
    achado = quarentena_total.groupby(["fonte_arquivo", "motivo"]).size().to_dict()
    linhas = []
    for (arq, motivo), q in sorted(esperado.items()):
        f = int(achado.get((arq, motivo), 0))
        linhas.append(dict(arquivo=arq, motivo=motivo, injetado=q, detectado=f, confere="sim" if q == f else "NÃO"))
    # sinalizações e correções
    sinal = limpos["sinalizacao"]
    extras = [
        ("custos_combustivel.csv", "preco_litro_atipico (sinalizado)",
         gab["inconsistencias_injetadas"]["custos_combustivel.csv"]["preco_litro_atipico_sinalizado"],
         int(sinal.str.contains("preco_litro_atipico").sum())),
        ("custos_pedagio_multas_impostos_outros.json", "categoria_nao_reconhecida (sinalizada)",
         gab["inconsistencias_injetadas"]["custos_pedagio_multas_impostos_outros.json"]["categoria_desconhecida_sinalizada"],
         int(sinal.str.contains("categoria_nao_reconhecida").sum())),
        ("custos_combustivel.csv", "unidade ml->L (corrigida)",
         gab["inconsistencias_injetadas"]["custos_combustivel.csv"]["unidade_ml_convertida"],
         int(limpos["correcoes"].str.contains("unidade:ml->L", regex=False).sum())),
    ]
    for arq, motivo, q, f in extras:
        linhas.append(dict(arquivo=arq, motivo=motivo, injetado=q, detectado=f, confere="sim" if q == f else "NÃO"))
    return pd.DataFrame(linhas)


def validar_diagnostico(gab, diag):
    inj = pd.DataFrame(gab["ineficiencias_injetadas"])[["veiculo_id", "tipo"]]
    d = diag.merge(inj, on="veiculo_id", how="left").fillna({"tipo": "nenhuma"})
    d["injetado"] = d["tipo"] != "nenhuma"
    d["sinalizado_pelas_regras"] = d["nivel_regras"] != "eficiente"
    resumo = dict(
        ineficiencias_injetadas=int(d["injetado"].sum()),
        injetadas_sinalizadas=int((d["injetado"] & d["sinalizado_pelas_regras"]).sum()),
        injetadas_como_ineficiente=int((d["injetado"] & (d["nivel_regras"] == "ineficiente")).sum()),
        veiculos_normais=int((~d["injetado"]).sum()),
        falsos_positivos=int((~d["injetado"] & d["sinalizado_pelas_regras"]).sum()),
    )
    tabela = d[["veiculo_id", "grupo", "tipo", "nivel_regras", "gap_custo_km_pct", "gap_consumo_pct"]].round(2)
    return resumo, tabela.sort_values(["tipo", "veiculo_id"]).reset_index(drop=True)
