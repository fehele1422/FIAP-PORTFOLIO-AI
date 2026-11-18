"""Módulo de DIAGNÓSTICO — classificação por regras de negócio.

Duas medidas são avaliadas contra a referência (mediana) do grupo:
  * gap de custo por km   (quanto o R$/km está acima do grupo)
  * gap de consumo        (quanto MAIS combustível por km o veículo gasta)
O nível final é o PIOR entre os dois critérios. Os limites ficam em config.py.

  custo/km:  >= 20 % ineficiente | >= 10 % atenção | senão eficiente
  consumo :  >= 25 % ineficiente | >= 15 % atenção | senão eficiente
"""
import numpy as np
import pandas as pd

import config as cfg

NIVEIS = ["eficiente", "atencao", "ineficiente"]


def _nivel(valor, lim_atencao, lim_inef):
    if pd.isna(valor):
        return 0
    if valor >= lim_inef:
        return 2
    if valor >= lim_atencao:
        return 1
    return 0


def classificar_veiculo(gap_custo_pct, gap_consumo_pct):
    n_custo = _nivel(gap_custo_pct, cfg.LIM_ATENCAO_CUSTO, cfg.LIM_INEFICIENTE_CUSTO)
    n_cons = _nivel(gap_consumo_pct, cfg.LIM_ATENCAO_CONSUMO, cfg.LIM_INEFICIENTE_CONSUMO)
    nivel = max(n_custo, n_cons)
    motivos = []
    if n_custo > 0:
        motivos.append(f"custo/km {gap_custo_pct:+.1f}% vs grupo")
    if n_cons > 0:
        motivos.append(f"consumo {gap_consumo_pct:+.1f}% vs grupo")
    return NIVEIS[nivel], "; ".join(motivos) if motivos else "dentro da faixa do grupo"


def diagnosticar(gaps, gcat):
    """Aplica as regras a todos os veículos e indica a categoria que mais pesa."""
    d = gaps.copy()
    res = d.apply(lambda r: classificar_veiculo(r["gap_custo_km_pct"], r["gap_consumo_pct"]), axis=1)
    d["nivel_regras"] = res.map(lambda x: x[0])
    d["motivo_regras"] = res.map(lambda x: x[1])
    topo = (gcat.sort_values("gap_abs_rkm", ascending=False).groupby("veiculo_id").head(1)
            [["veiculo_id", "categoria", "gap_abs_rkm"]]
            .rename(columns={"categoria": "principal_desvio_categoria", "gap_abs_rkm": "principal_desvio_rkm"}))
    d = d.merge(topo, on="veiculo_id", how="left")
    # só cita a categoria de maior desvio quando o veículo não está eficiente
    d.loc[d["nivel_regras"] == "eficiente", ["principal_desvio_categoria", "principal_desvio_rkm"]] = [None, np.nan]
    return d.sort_values("gap_custo_km_pct", ascending=False).reset_index(drop=True)


def dispersao_natural(ind):
    """Dispersão do custo por km dentro de cada grupo, para justificar os limites.

    MAD = mediana dos desvios absolutos em relação à mediana (robusta: os
    próprios veículos ineficientes quase não a alteram). Em % da mediana."""
    def mad_pct(s):
        return (s - s.median()).abs().median() / s.median() * 100

    def iqr_pct(s):
        return (s.quantile(0.75) - s.quantile(0.25)) / s.median() * 100

    g = ind.groupby("grupo")["custo_km"]
    return pd.DataFrame({"mad_sobre_mediana_pct": g.agg(mad_pct), "iqr_sobre_mediana_pct": g.agg(iqr_pct)}).reset_index()
