"""
AquaAlerta - Tratamento, estatística e gráficos.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PASTA_DOCS = Path(__file__).resolve().parent.parent / "docs"
REFERENCIA_ONU = 110      # L/hab/dia - necessidades básicas (ONU)
REFERENCIA_SUDESTE = 180  # L/hab/dia - média aproximada do Sudeste (SNIS 2016)


def carregar_dados(caminho_csv):
    """Lê o CSV, converte tipos e remove registros inválidos."""
    df = pd.read_csv(caminho_csv, parse_dates=["data"])
    antes = len(df)
    df = df.dropna()
    df = df[(df["consumo_litros"] > 0) & (df["moradores"] > 0)]
    df = df.drop_duplicates(subset=["residencia_id", "data"])
    removidos = antes - len(df)
    return df.reset_index(drop=True), removidos


def criar_variaveis(df, janela_base=14):
    """Cria as variáveis (features) usadas pela regra e pelo modelo.

    - litros_hab_dia: consumo por morador
    - perc_madrugada: % do consumo do dia que ocorreu entre 0h e 5h
    - z_score: quanto o dia se afasta da linha de base da própria casa
      (média e desvio dos primeiros `janela_base` dias)
    """
    df = df.sort_values(["residencia_id", "data"]).copy()
    df["litros_hab_dia"] = df["consumo_litros"] / df["moradores"]
    df["perc_madrugada"] = 100 * df["consumo_madrugada_litros"] / df["consumo_litros"]

    base = (df.groupby("residencia_id").head(janela_base)
              .groupby("residencia_id")["consumo_litros"].agg(["mean", "std"]))
    df = df.join(base, on="residencia_id")
    df["z_score"] = (df["consumo_litros"] - df["mean"]) / df["std"]
    return df.drop(columns=["mean", "std"])


def classificar_faixa(litros_hab_dia):
    """Estrutura de decisão: classifica o consumo per capita em faixas."""
    if litros_hab_dia <= REFERENCIA_ONU:
        return "Adequado (<=110)"
    elif litros_hab_dia <= REFERENCIA_SUDESTE:
        return "Moderado (110-180)"
    else:
        return "Alto (>180)"


def regra_alerta(linha, limite_madrugada=25, limite_z=2.5):
    """Regra simples (sem ML) usada como linha de base para comparação."""
    if linha["consumo_madrugada_litros"] > limite_madrugada and linha["z_score"] > limite_z:
        return "Madrugada alta + consumo fora do padrão"
    return None


def resumo_estatistico(df):
    return df[["consumo_litros", "litros_hab_dia", "consumo_madrugada_litros"]].describe().round(1)


def grafico_distribuicao(df, caminho=None):
    caminho = caminho or PASTA_DOCS / "grafico_per_capita.png"
    media_casa = df.groupby("residencia_id")["litros_hab_dia"].mean()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.hist(media_casa, bins=12, color="#2a7fba", edgecolor="white")
    ax.axvline(REFERENCIA_ONU, color="#2e9d5b", ls="--", lw=2, label="ONU: 110 L/hab/dia")
    ax.axvline(REFERENCIA_SUDESTE, color="#d1495b", ls="--", lw=2, label="Sudeste: ~180 L/hab/dia")
    ax.set_title("Consumo médio por morador nas 40 residências (base simulada)")
    ax.set_xlabel("Litros por habitante por dia")
    ax.set_ylabel("Nº de residências")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    return caminho


def grafico_residencia(df, residencia_id, caminho=None):
    caminho = caminho or PASTA_DOCS / f"grafico_residencia_{residencia_id}.png"
    casa = df[df["residencia_id"] == residencia_id]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(casa["data"], casa["consumo_litros"], color="#2a7fba", label="Consumo total (L)")
    ax.plot(casa["data"], casa["consumo_madrugada_litros"], color="#d1495b",
            label="Consumo 0h-5h (L)")
    if "alerta_modelo" in casa:
        alertas = casa[casa["alerta_modelo"] == 1]
        ax.scatter(alertas["data"], alertas["consumo_litros"], color="#d1495b", s=14,
                   zorder=3, label="Alerta do modelo")
    ax.set_title(f"Residência {residencia_id}: consumo diário e alertas")
    ax.set_ylabel("Litros")
    ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1, 0.18))
    ax.spines[["top", "right"]].set_visible(False)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    return caminho
