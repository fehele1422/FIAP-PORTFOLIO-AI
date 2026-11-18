"""Módulo de DADOS — verificações de qualidade.

Cada registro recebe, no máximo, UM motivo de descarte (o primeiro da
sequência abaixo), para que as contagens do relatório não se sobreponham:

  1. campo_obrigatorio_vazio   -> descartado (quarentena)
  2. data_invalida             -> descartado
  3. data_fora_periodo         -> descartado
  4. veiculo_inexistente       -> descartado
  5. valor_negativo_ou_zero    -> descartado
  6. registro_duplicado        -> descartado (mantém a 1ª ocorrência)
  7. valor_incoerente          -> descartado (tanque, consumo, valor máximo)

Problemas menos graves são SINALIZADOS (o registro é mantido com flag):
  - categoria_nao_reconhecida (vai para "outros")
  - preco_litro_atipico

Tudo o que é descartado vai para data/processed/quarentena_registros.csv,
com motivo e linha de origem, para conferência manual.
"""
import numpy as np
import pandas as pd

import config as cfg

ROTULOS = {
    "campo_obrigatorio_vazio": "Campo obrigatório vazio",
    "data_invalida": "Data inválida (não existe no calendário)",
    "data_fora_periodo": "Data fora do período de análise",
    "veiculo_inexistente": "Placa/veículo inexistente no cadastro",
    "valor_negativo_ou_zero": "Valor negativo ou zero indevido",
    "registro_duplicado": "Registro duplicado",
    "valor_incoerente": "Valor/volume/consumo incoerente",
}


def _quarentena(df, mask, motivo, detalhe=""):
    q = df.loc[mask, ["registro_id", "fonte_arquivo", "linha_origem", "placa_original", "data_original",
                      "categoria_original", "valor_reais", "litros", "km_rodados"]].copy()
    q["motivo"] = motivo
    q["detalhe"] = detalhe
    q["tratamento"] = "descartado (quarentena)"
    return q


def verificar_custos(custos, frota):
    """Aplica as verificações aos custos normalizados.

    Retorna (limpos, quarentena, relatorio)."""
    df = custos.copy()
    inicio, fim = pd.Timestamp(cfg.PERIODO_INICIO), pd.Timestamp(cfg.PERIODO_FIM)
    ativo = pd.Series(True, index=df.index)
    quarentenas = []

    def descartar(mask, motivo, detalhe=""):
        nonlocal ativo
        m = mask & ativo
        if m.any():
            quarentenas.append(_quarentena(df, m, motivo, detalhe))
        ativo = ativo & ~m

    eh_comb = df["categoria"] == "combustivel"
    # 1) campos obrigatórios
    vazio = df["placa_norm"].isna() | df["valor_reais"].isna() | df["data_original"].astype(str).str.strip().eq("")
    vazio = vazio | (eh_comb & (df["litros"].isna() | df["km_rodados"].isna()))
    descartar(vazio, "campo_obrigatorio_vazio", "placa, data, valor (e litros/km em combustível)")
    # 2) data inválida / 3) fora do período
    descartar(df["data"].isna(), "data_invalida", "data não existe no calendário")
    descartar((df["data"] < inicio) | (df["data"] > fim), "data_fora_periodo", f"fora de {cfg.PERIODO_INICIO}..{cfg.PERIODO_FIM}")
    # 4) veículo inexistente
    descartar(df["veiculo_id"].isna(), "veiculo_inexistente", "placa não encontrada em frota_cadastro.csv")
    # 5) valor negativo/zero
    descartar(df["valor_reais"] <= 0, "valor_negativo_ou_zero", "valor_reais <= 0")
    # 6) duplicados (sobre o que ainda está ativo)
    chaves = ["veiculo_id", "data", "categoria", "valor_reais", "litros", "km_rodados"]
    dup = df[ativo].duplicated(subset=chaves, keep="first")
    mask_dup = pd.Series(False, index=df.index)
    mask_dup.loc[dup[dup].index] = True
    descartar(mask_dup, "registro_duplicado", "idêntico a um registro anterior (mantida a 1ª ocorrência)")
    # 7) incoerências (usa atributos do cadastro)
    df = df.merge(frota[["veiculo_id", "porte", "capacidade_tanque_l"]], on="veiculo_id", how="left").set_index(df.index)
    cond_tanque = eh_comb & (df["litros"] > cfg.FATOR_MAX_TANQUE * df["capacidade_tanque_l"])
    kml = df["km_rodados"] / df["litros"].replace(0, np.nan)
    lo = df["porte"].map(lambda p: cfg.CONSUMO_PLAUSIVEL_KML.get(p, (0, 1e9))[0])
    hi = df["porte"].map(lambda p: cfg.CONSUMO_PLAUSIVEL_KML.get(p, (0, 1e9))[1])
    cond_kml = eh_comb & ((kml < lo) | (kml > hi))
    vmax = df["categoria"].map(cfg.VALOR_MAX_REGISTRO)
    cond_valor = df["valor_reais"] > vmax
    descartar(cond_tanque, "valor_incoerente", "volume do abastecimento acima da capacidade do tanque")
    descartar(cond_kml, "valor_incoerente", "consumo (km/l) fora da faixa plausível do porte")
    descartar(cond_valor, "valor_incoerente", "valor do registro acima do máximo plausível da categoria")

    limpos = df[ativo].copy()
    # sinalizações (mantém o registro)
    preco = limpos["valor_reais"] / limpos["litros"].replace(0, np.nan)
    lo_p, hi_p = cfg.PRECO_LITRO_FAIXA
    f_preco = (limpos["categoria"] == "combustivel") & ((preco < lo_p) | (preco > hi_p))
    f_cat = ~limpos["categoria_reconhecida"]
    limpos["sinalizacao"] = ""
    limpos.loc[f_preco, "sinalizacao"] = "preco_litro_atipico"
    limpos.loc[f_cat, "sinalizacao"] = limpos.loc[f_cat, "sinalizacao"].where(
        limpos.loc[f_cat, "sinalizacao"] == "", limpos.loc[f_cat, "sinalizacao"] + ";") + "categoria_nao_reconhecida"
    limpos["mes_ref"] = limpos["data"].dt.strftime("%Y-%m")
    limpos["data"] = limpos["data"].dt.strftime("%Y-%m-%d")

    quarentena = pd.concat(quarentenas, ignore_index=True) if quarentenas else pd.DataFrame()

    # ---- relatório -------------------------------------------------------
    linhas = []
    for (arq, motivo), g in quarentena.groupby(["fonte_arquivo", "motivo"]):
        linhas.append(dict(arquivo=arq, verificacao=ROTULOS[motivo], tipo="inconsistência", qtd=len(g),
                           tratamento="descartada (quarentena)",
                           detalhe="; ".join(sorted(g["detalhe"].unique())),
                           exemplo_registro=g["registro_id"].iloc[0]))
    for arq, g in limpos[limpos["sinalizacao"].str.contains("preco_litro_atipico")].groupby("fonte_arquivo"):
        linhas.append(dict(arquivo=arq, verificacao="Preço por litro fora de R$ %.1f–%.1f" % cfg.PRECO_LITRO_FAIXA,
                           tipo="inconsistência", qtd=len(g), tratamento="sinalizada (mantida)",
                           detalhe="valor pago mantido; revisar manualmente", exemplo_registro=g["registro_id"].iloc[0]))
    for arq, g in limpos[limpos["sinalizacao"].str.contains("categoria_nao_reconhecida")].groupby("fonte_arquivo"):
        linhas.append(dict(arquivo=arq, verificacao="Categoria não reconhecida", tipo="inconsistência", qtd=len(g),
                           tratamento="sinalizada (reclassificada como 'outros')",
                           detalhe="categorias: " + ", ".join(sorted(g["categoria_original"].unique())),
                           exemplo_registro=g["registro_id"].iloc[0]))
    # correções de normalização (não eliminam registros)
    for arq, g in limpos.groupby("fonte_arquivo"):
        for chave, texto in [("placa_normalizada", "Placa em formato diferente do cadastro"),
                             ("categoria:", "Sinônimo/abreviação de categoria mapeado (ex.: manut. → manutencao, IPVA → impostos)"),
                             ("unidade:ml->L", "Volume em mL convertido para litros"),
                             ("numero_br_convertido", "Valor em formato brasileiro (R$ 1.234,56) convertido")]:
            q = int(g["correcoes"].str.contains(chave, regex=False).sum())
            if q:
                linhas.append(dict(arquivo=arq, verificacao=texto, tipo="normalização", qtd=q,
                                   tratamento="corrigida automaticamente", detalhe="", exemplo_registro=""))
    relatorio = pd.DataFrame(linhas)
    return limpos, quarentena, relatorio


def verificar_telemetria(tele, frota):
    """Verificações da telemetria. Retorna (limpa, quarentena, relatorio)."""
    df = tele.copy()
    ativo = pd.Series(True, index=df.index)
    qs = []
    nome = cfg.ARQ_TELEMETRIA.name

    def descartar(mask, motivo, detalhe):
        nonlocal ativo
        m = mask & ativo
        if m.any():
            q = df.loc[m, ["registro_id", "linha_origem", "veiculo_id"]].copy()
            q["fonte_arquivo"], q["motivo"], q["detalhe"] = nome, motivo, detalhe
            q["tratamento"] = "descartado (quarentena)"
            qs.append(q)
        ativo = ativo & ~m

    cols = list(cfg.TELEMETRIA_FAIXAS)
    descartar(df[cols + ["data_hora", "veiculo_id"]].isna().any(axis=1) | df["veiculo_id"].eq(""),
              "campo_obrigatorio_vazio", "leitura com campo vazio")
    descartar(~df["veiculo_id"].isin(frota["veiculo_id"]), "veiculo_inexistente", "veiculo_id não está no cadastro")
    fora = pd.Series(False, index=df.index)
    for c, (lo, hi) in cfg.TELEMETRIA_FAIXAS.items():
        fora |= (df[c] < lo) | (df[c] > hi)
    descartar(fora, "valor_incoerente", "leitura fora da faixa física do sensor")
    dup = df[ativo].duplicated(subset=["veiculo_id", "data_hora", "velocidade_kmh", "rpm", "temp_motor_c",
                                       "nivel_combustivel_pct"], keep="first")
    m = pd.Series(False, index=df.index)
    m.loc[dup[dup].index] = True
    descartar(m, "registro_duplicado", "leitura idêntica a uma anterior")

    limpa = df[ativo].copy()
    quarentena = pd.concat(qs, ignore_index=True) if qs else pd.DataFrame()
    linhas = []
    for motivo, g in quarentena.groupby("motivo"):
        linhas.append(dict(arquivo=nome, verificacao=ROTULOS[motivo], tipo="inconsistência", qtd=len(g),
                           tratamento="descartada (quarentena)", detalhe="; ".join(sorted(g["detalhe"].unique())),
                           exemplo_registro=g["registro_id"].iloc[0]))
    return limpa, quarentena, pd.DataFrame(linhas)
