"""Módulo de DADOS — integração.

Junta custos padronizados + cadastro + telemetria em uma base mensal por
veículo (chave: veiculo_id + mes_ref).
"""
import numpy as np
import pandas as pd

import config as cfg

PERIODOS = [str(p) for p in pd.period_range("2026-05", "2026-10", freq="M")]
COLS_PADRONIZADO = ["registro_id", "veiculo_id", "data", "mes_ref", "categoria", "valor_reais", "litros",
                    "km_rodados", "fonte_arquivo", "formato_origem", "sinalizacao", "correcoes"]


def exportar_padronizado(limpos):
    """Exporta o conjunto padronizado de custos (CSV e JSON)."""
    pad = limpos[COLS_PADRONIZADO].sort_values(["data", "veiculo_id", "categoria"]).reset_index(drop=True)
    pad.to_csv(cfg.DATA_PROCESSED / "custos_padronizados.csv", index=False)
    pad.to_json(cfg.DATA_PROCESSED / "custos_padronizados.json", orient="records", force_ascii=False, indent=1)
    return pad


def agregar_telemetria(tele_limpa):
    t = tele_limpa.copy()
    for tipo in ["TEMP_ALTA", "RPM_ALTO", "VEL_ALTA", "COMB_BAIXO"]:
        t[f"alerta_{tipo.lower()}"] = t["alerta"].str.contains(tipo, regex=False).astype(int)
    t["alerta_operacional"] = ((t["alerta_temp_alta"] + t["alerta_rpm_alto"] + t["alerta_vel_alta"]) > 0).astype(int)
    g = t.groupby(["veiculo_id", "mes_ref"]).agg(
        n_leituras=("registro_id", "count"), vel_media=("velocidade_kmh", "mean"), rpm_medio=("rpm", "mean"),
        temp_media=("temp_motor_c", "mean"), n_alerta_temp=("alerta_temp_alta", "sum"),
        n_alerta_rpm=("alerta_rpm_alto", "sum"), n_alerta_vel=("alerta_vel_alta", "sum"),
        n_alerta_comb=("alerta_comb_baixo", "sum"), n_alerta_operacional=("alerta_operacional", "sum"),
    ).reset_index()
    g["pct_alertas_operacao"] = g["n_alerta_operacional"] / g["n_leituras"] * 100
    return g


def construir_base_mensal(limpos, frota, tele_limpa):
    """Base integrada: 1 linha por veículo x mês (grade completa, mesmo sem dados)."""
    grade = pd.MultiIndex.from_product([frota["veiculo_id"], PERIODOS], names=["veiculo_id", "mes_ref"]).to_frame(index=False)
    custos = limpos.pivot_table(index=["veiculo_id", "mes_ref"], columns="categoria", values="valor_reais",
                                aggfunc="sum", fill_value=0.0)
    for c in cfg.CATEGORIAS:
        if c not in custos.columns:
            custos[c] = 0.0
    custos = custos[cfg.CATEGORIAS].reset_index()
    uso = limpos[limpos["categoria"] == "combustivel"].groupby(["veiculo_id", "mes_ref"]).agg(
        litros=("litros", "sum"), km_rodados=("km_rodados", "sum")).reset_index()
    base = grade.merge(custos, on=["veiculo_id", "mes_ref"], how="left").merge(uso, on=["veiculo_id", "mes_ref"], how="left")
    for c in cfg.CATEGORIAS + ["litros", "km_rodados"]:
        base[c] = base[c].fillna(0.0)
    base["custo_total"] = base[cfg.CATEGORIAS].sum(axis=1)
    base["cobertura_ok"] = (base["litros"] > 0) & (base["km_rodados"] > 0)
    base["custo_km"] = np.where(base["cobertura_ok"], base["custo_total"] / base["km_rodados"].replace(0, np.nan), np.nan)
    base["consumo_kml"] = np.where(base["cobertura_ok"], base["km_rodados"] / base["litros"].replace(0, np.nan), np.nan)
    base["sinalizacao_mes"] = np.where(base["cobertura_ok"], "", "mes_sem_abastecimento_excluido_dos_indicadores")
    # (a coluna "combustivel" do cadastro é o TIPO de combustível; aqui "combustivel" é custo)
    base = base.merge(frota[["veiculo_id", "porte", "perfil_uso", "grupo", "capacidade_tanque_l"]],
                      on="veiculo_id", how="left")
    base = base.merge(agregar_telemetria(tele_limpa), on=["veiculo_id", "mes_ref"], how="left")
    return base
