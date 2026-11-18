"""Módulo de DADOS — telemetria: resumo de anomalias e leitura do Monitor Serial.

O código do ESP32 imprime linhas no formato:
  veiculo_id,tempo_ms,velocidade_kmh,rpm,temp_motor_c,nivel_combustivel_pct,alerta
Para usar uma captura real do Wokwi no pipeline, converta-a com
`converter_serial_wokwi` (acrescenta data_hora a partir de uma data-base).
"""
from pathlib import Path

import pandas as pd

TIPOS_ALERTA = ["TEMP_ALTA", "RPM_ALTO", "VEL_ALTA", "COMB_BAIXO"]


def resumo_anomalias_por_veiculo(tele_limpa, frota):
    t = tele_limpa.copy()
    for a in TIPOS_ALERTA:
        t[a] = t["alerta"].str.contains(a, regex=False).astype(int)
    t["com_alerta"] = (t["alerta"] != "OK").astype(int)
    g = t.groupby("veiculo_id").agg(n_leituras=("registro_id", "count"), n_com_alerta=("com_alerta", "sum"),
                                    **{a.lower(): (a, "sum") for a in TIPOS_ALERTA}).reset_index()
    g["pct_leituras_com_alerta"] = g["n_com_alerta"] / g["n_leituras"] * 100
    return g.merge(frota[["veiculo_id", "grupo"]], on="veiculo_id").sort_values("pct_leituras_com_alerta", ascending=False)


def resumo_telemetria_veiculo(tele_limpa):
    """Médias de telemetria por veículo e % de leituras com alerta operacional."""
    t = tele_limpa.copy()
    t["op"] = t["alerta"].str.contains("TEMP_ALTA|RPM_ALTO|VEL_ALTA").astype(int)
    return t.groupby("veiculo_id").agg(vel_media=("velocidade_kmh", "mean"), rpm_medio=("rpm", "mean"),
                                       temp_media=("temp_motor_c", "mean"), pct_alertas_operacao=("op", "mean")
                                       ).reset_index().assign(pct_alertas_operacao=lambda d: d["pct_alertas_operacao"] * 100)


def evidencias_alertas(tele_limpa, por_tipo=5):
    """Amostra de leituras que dispararam cada tipo de alerta (evidência)."""
    partes = []
    for a in TIPOS_ALERTA:
        m = tele_limpa[tele_limpa["alerta"].str.contains(a, regex=False)].head(por_tipo).copy()
        m.insert(0, "tipo_alerta", a)
        partes.append(m)
    cols = ["tipo_alerta", "veiculo_id", "data_hora", "velocidade_kmh", "rpm", "temp_motor_c", "nivel_combustivel_pct", "alerta"]
    return pd.concat(partes)[cols].reset_index(drop=True)


def converter_serial_wokwi(arquivo_txt, data_base, saida_csv=None):
    """Converte a saída do Monitor Serial (copiada para .txt) em CSV com data_hora.

    Ignora linhas vazias e comentários ('#'). `data_base` ex.: '2026-11-18 08:00:00'.
    """
    linhas = [l.strip() for l in Path(arquivo_txt).read_text(encoding="utf-8").splitlines()
              if l.strip() and not l.strip().startswith("#")]
    cab = linhas[0].split(",")
    dados = [l.split(",") for l in linhas[1:] if l.count(",") == len(cab) - 1]
    df = pd.DataFrame(dados, columns=cab)
    df["data_hora"] = pd.Timestamp(data_base) + pd.to_timedelta(pd.to_numeric(df["tempo_ms"]), unit="ms")
    df["data_hora"] = df["data_hora"].dt.strftime("%Y-%m-%d %H:%M:%S")
    df = df[["veiculo_id", "data_hora", "velocidade_kmh", "rpm", "temp_motor_c", "nivel_combustivel_pct", "alerta"]]
    if saida_csv:
        df.to_csv(saida_csv, index=False)
    return df
