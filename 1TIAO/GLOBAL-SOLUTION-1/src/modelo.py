"""
AquaAlerta - Modelo de classificação (Árvore de Decisão) para suspeita de vazamento.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, f1_score,
                             precision_score, recall_score)
from sklearn.tree import DecisionTreeClassifier

FEATURES = ["litros_hab_dia", "consumo_madrugada_litros", "perc_madrugada", "z_score"]
PASTA_DOCS = Path(__file__).resolve().parent.parent / "docs"


def separar_por_residencia(df, perc_teste=0.3, semente=7):
    """Separa treino/teste POR RESIDÊNCIA, para o modelo ser avaliado
    em casas que ele nunca viu (evita resultado otimista)."""
    ids = df["residencia_id"].drop_duplicates().sample(frac=1, random_state=semente).tolist()
    n_teste = int(len(ids) * perc_teste)
    ids_teste = set(ids[:n_teste])
    teste = df[df["residencia_id"].isin(ids_teste)]
    treino = df[~df["residencia_id"].isin(ids_teste)]
    return treino, teste


def treinar(treino, profundidade=3):
    modelo = DecisionTreeClassifier(max_depth=profundidade, class_weight="balanced",
                                    random_state=0)
    modelo.fit(treino[FEATURES], treino["vazamento"])
    return modelo


def avaliar(y_real, y_previsto):
    return {
        "acuracia": round(accuracy_score(y_real, y_previsto), 3),
        "precisao": round(precision_score(y_real, y_previsto, zero_division=0), 3),
        "recall": round(recall_score(y_real, y_previsto, zero_division=0), 3),
        "f1": round(f1_score(y_real, y_previsto, zero_division=0), 3),
    }


def grafico_matriz(y_real, y_previsto, caminho=None):
    caminho = caminho or PASTA_DOCS / "matriz_confusao.png"
    fig, ax = plt.subplots(figsize=(4.6, 4))
    ConfusionMatrixDisplay.from_predictions(
        y_real, y_previsto, display_labels=["Normal", "Vazamento"],
        cmap="Blues", ax=ax, colorbar=False)
    ax.set_title("Matriz de confusão (casas de teste)")
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)
    return caminho
