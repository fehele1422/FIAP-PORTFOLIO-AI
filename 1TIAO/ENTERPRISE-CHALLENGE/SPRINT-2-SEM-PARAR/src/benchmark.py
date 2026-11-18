"""Módulo de ANÁLISE — indicadores, benchmark por grupo e gap de eficiência.

Grupo de comparação = porte + perfil de uso (leve_urbana, media_mista,
pesada_rodoviaria). Referência = MEDIANA do grupo (robusta a outliers: os
próprios veículos ineficientes não puxam a referência para cima).
"""
import numpy as np
import pandas as pd

import config as cfg

EPS_REF = 0.001  # R$/km: abaixo disso o gap % de categoria não é calculado


def indicadores_veiculo(base, frota):
    """Indicadores de todo o período por veículo (usa só meses com cobertura OK)."""
    ok = base[base["cobertura_ok"]]
    agg = ok.groupby("veiculo_id").agg(
        meses_validos=("mes_ref", "nunique"), km_total=("km_rodados", "sum"), litros_total=("litros", "sum"),
        custo_total=("custo_total", "sum"), **{f"custo_{c}": (c, "sum") for c in cfg.CATEGORIAS},
    ).reset_index()
    agg["custo_km"] = agg["custo_total"] / agg["km_total"]
    agg["consumo_kml"] = agg["km_total"] / agg["litros_total"]
    for c in cfg.CATEGORIAS:
        agg[f"custo_{c}_km"] = agg[f"custo_{c}"] / agg["km_total"]
        agg[f"part_{c}_pct"] = agg[f"custo_{c}"] / agg["custo_total"] * 100
    return agg.merge(frota[["veiculo_id", "placa", "modelo", "porte", "perfil_uso", "grupo"]], on="veiculo_id")


def benchmark_grupos(ind):
    """Estatísticas descritivas por grupo (formato longo)."""
    indicadores = ["custo_km", "consumo_kml"] + [f"custo_{c}_km" for c in cfg.CATEGORIAS] + \
                  [f"part_{c}_pct" for c in cfg.CATEGORIAS]
    linhas = []
    for g, d in ind.groupby("grupo"):
        for i in indicadores:
            s = d[i]
            linhas.append(dict(grupo=g, indicador=i, n_veiculos=int(s.count()), media=s.mean(), mediana=s.median(),
                               q1=s.quantile(0.25), q3=s.quantile(0.75), minimo=s.min(), maximo=s.max(),
                               desvio_padrao=s.std()))
    return pd.DataFrame(linhas)


def referencias(ind):
    """Tabela de referência: mediana do grupo para cada indicador relevante."""
    cols = ["custo_km", "consumo_kml"] + [f"custo_{c}_km" for c in cfg.CATEGORIAS]
    ref = ind.groupby("grupo")[cols].median()
    ref.columns = [f"{c}_ref" for c in cols]
    return ref.reset_index()


def gap_veiculos(ind, ref):
    """Gap de eficiência por veículo vs. a referência do grupo."""
    g = ind.merge(ref, on="grupo")
    g["gap_custo_km_abs"] = g["custo_km"] - g["custo_km_ref"]
    g["gap_custo_km_pct"] = g["gap_custo_km_abs"] / g["custo_km_ref"] * 100
    # % a MAIS de combustível por km (litros/km), equivale a kml_ref / kml_veiculo - 1
    g["gap_consumo_pct"] = (g["consumo_kml_ref"] / g["consumo_kml"] - 1) * 100
    g["gap_consumo_kml_abs"] = g["consumo_kml"] - g["consumo_kml_ref"]
    g = g.sort_values("gap_custo_km_pct", ascending=False).reset_index(drop=True)
    g["ranking_gap"] = np.arange(1, len(g) + 1)
    return g


def gap_categorias(ind, ref):
    """Gap por veículo x categoria (R$/km vs. mediana do grupo)."""
    g = ind.merge(ref, on="grupo")
    partes = []
    for c in cfg.CATEGORIAS:
        d = g[["veiculo_id", "grupo"]].copy()
        d["categoria"] = c
        d["custo_km"] = g[f"custo_{c}_km"]
        d["referencia_grupo"] = g[f"custo_{c}_km_ref"]
        d["gap_abs_rkm"] = d["custo_km"] - d["referencia_grupo"]
        d["gap_pct"] = np.where(d["referencia_grupo"] > EPS_REF, d["gap_abs_rkm"] / d["referencia_grupo"] * 100, np.nan)
        partes.append(d)
    out = pd.concat(partes, ignore_index=True)
    out = out.sort_values("gap_abs_rkm", ascending=False).reset_index(drop=True)
    out["ranking_gap_abs"] = np.arange(1, len(out) + 1)
    return out


def ranking_por_categoria(gcat, top=3):
    return (gcat.sort_values("gap_abs_rkm", ascending=False).groupby("categoria").head(top)
            .sort_values(["categoria", "gap_abs_rkm"], ascending=[True, False]).reset_index(drop=True))


def correlacoes(ind, gaps, tele_veiculo):
    """Correlação de Pearson entre indicadores RELATIVOS (gap % contra o grupo),
    evitando que a diferença entre grupos domine a correlação."""
    d = gaps[["veiculo_id", "grupo", "gap_custo_km_pct", "gap_consumo_pct"]].copy()
    cm = ind[["veiculo_id", "custo_manutencao_km"]].merge(gaps[["veiculo_id", "grupo"]], on="veiculo_id")
    cm["gap_manutencao_pct"] = cm["custo_manutencao_km"] / cm.groupby("grupo")["custo_manutencao_km"].transform("median") * 100 - 100
    cp = ind[["veiculo_id", "custo_pedagio_km"]].merge(gaps[["veiculo_id", "grupo"]], on="veiculo_id")
    cp["gap_pedagio_pct"] = cp["custo_pedagio_km"] / cp.groupby("grupo")["custo_pedagio_km"].transform("median") * 100 - 100
    t = tele_veiculo.merge(gaps[["veiculo_id", "grupo"]], on="veiculo_id")
    t["rpm_rel_grupo_pct"] = t["rpm_medio"] / t.groupby("grupo")["rpm_medio"].transform("median") * 100 - 100
    t["temp_rel_grupo_c"] = t["temp_media"] - t.groupby("grupo")["temp_media"].transform("median")
    d = (d.merge(cm[["veiculo_id", "gap_manutencao_pct"]], on="veiculo_id")
          .merge(cp[["veiculo_id", "gap_pedagio_pct"]], on="veiculo_id")
          .merge(t[["veiculo_id", "rpm_rel_grupo_pct", "temp_rel_grupo_c", "pct_alertas_operacao"]], on="veiculo_id"))
    return d.drop(columns=["veiculo_id", "grupo"]).corr(method="pearson")
