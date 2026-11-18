"""Gráficos (matplotlib) e diagrama da arquitetura.

Convenções (método de dataviz): cores categóricas em ordem fixa, legenda
sempre presente com 2+ séries, marcas finas, grade discreta, texto em cor de
texto (nunca na cor da série) e um único eixo por gráfico.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch
from sklearn.tree import plot_tree

import config as cfg

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e3e2dd"
GRUPO_COR = {"leve_urbana": "#2a78d6", "media_mista": "#eb6834", "pesada_rodoviaria": "#1baf7a"}
NIVEL_COR = {"eficiente": "#2a78d6", "atencao": "#eda100", "ineficiente": "#e34948"}
NIVEL_ROT = {"eficiente": "Eficiente", "atencao": "Atenção", "ineficiente": "Ineficiente"}
CAT_COR = dict(zip(cfg.CATEGORIAS, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]))
CAT_ROT = {"combustivel": "Combustível", "manutencao": "Manutenção", "pedagio": "Pedágio",
           "multas": "Multas", "impostos": "Impostos", "outros": "Outros"}
GRUPO_ROT = {"leve_urbana": "Leve urbana", "media_mista": "Média mista", "pesada_rodoviaria": "Pesada rodoviária"}

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
    "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "legend.frameon": False,
})


def _salvar(fig, nome):
    cfg.FIGURAS.mkdir(parents=True, exist_ok=True)
    caminho = cfg.FIGURAS / nome
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return caminho


def fig_benchmark(diag):
    """Distribuição do custo/km por grupo, cada ponto = um veículo (cor = nível das regras)."""
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4))
    rng = np.random.default_rng(cfg.RANDOM_STATE)
    for ax, (g, d) in zip(axes, diag.groupby("grupo")):
        ax.boxplot(d["custo_km"], positions=[0], widths=0.45, patch_artist=True, showfliers=False,
                   boxprops=dict(facecolor="#efeee9", edgecolor=INK2, linewidth=1),
                   medianprops=dict(color=INK, linewidth=2), whiskerprops=dict(color=INK2), capprops=dict(color=INK2))
        x = rng.uniform(-0.14, 0.14, len(d))
        ax.scatter(x, d["custo_km"], c=d["nivel_regras"].map(NIVEL_COR), s=55, edgecolor=SURFACE, linewidth=1.5, zorder=3)
        k = 0
        for xi, (_, r) in sorted(zip(x, d.iterrows()), key=lambda t: t[1][1]["custo_km"]):
            if r["nivel_regras"] != "eficiente":
                esq = k % 2 == 1  # alterna os lados para evitar sobreposição de rótulos
                ax.annotate(r["veiculo_id"], (xi, r["custo_km"]), xytext=(-9 if esq else 9, 0), textcoords="offset points",
                            fontsize=8, color=INK2, va="center", ha="right" if esq else "left")
                k += 1
        ax.set_title(GRUPO_ROT[g])
        ax.set_xticks([]); ax.set_xlim(-0.6, 0.9)
        ax.set_ylabel("Custo por km (R$/km)")
        ax.grid(axis="x", visible=False)
    fig.legend(handles=[Line2D([0], [0], marker="o", color="none", markerfacecolor=NIVEL_COR[n], markersize=8,
                               label=NIVEL_ROT[n]) for n in NIVEL_COR] +
                      [Line2D([0], [0], color=INK, linewidth=2, label="Mediana do grupo (referência)")],
               loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.04))
    fig.suptitle("Benchmark: custo por km dos veículos dentro de cada grupo (período completo)", fontweight="bold", y=1.0)
    return _salvar(fig, "fig_01_benchmark_custo_km.png")


def fig_participacao(ind):
    """Participação média de cada categoria no custo total, por grupo."""
    cols = [f"part_{c}_pct" for c in cfg.CATEGORIAS]
    m = ind.groupby("grupo")[cols].mean()
    m = m.loc[["leve_urbana", "media_mista", "pesada_rodoviaria"]]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    esq = np.zeros(len(m))
    for c, col in zip(cfg.CATEGORIAS, cols):
        ax.barh([GRUPO_ROT[g] for g in m.index], m[col], left=esq, color=CAT_COR[c], height=0.55,
                edgecolor=SURFACE, linewidth=2, label=CAT_ROT[c])
        for i, v in enumerate(m[col]):
            if v >= 6:
                ax.text(esq[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=9, color="white", fontweight="bold")
        esq += m[col].values
    ax.set_xlim(0, 100); ax.set_xlabel("% do custo total"); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
    ax.set_title("Participação média de cada categoria no custo total")
    ax.legend(ncol=6, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    return _salvar(fig, "fig_02_participacao_categorias.png")


def fig_ranking_gap(diag, topo=12):
    d = diag.head(topo).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.barh(d["veiculo_id"] + "  (" + d["grupo"].map(GRUPO_ROT) + ")", d["gap_custo_km_pct"],
            color=d["nivel_regras"].map(NIVEL_COR), height=0.6, edgecolor=SURFACE, linewidth=2)
    for i, v in enumerate(d["gap_custo_km_pct"]):
        ax.text(v + (0.4 if v >= 0 else -0.4), i, f"{v:+.1f}%", va="center", ha="left" if v >= 0 else "right", fontsize=9, color=INK2)
    for lim, rot in [(cfg.LIM_ATENCAO_CUSTO, "atenção"), (cfg.LIM_INEFICIENTE_CUSTO, "ineficiente")]:
        ax.axvline(lim, color=INK2, linestyle=(0, (4, 3)), linewidth=1)
        ax.text(lim, len(d) - 0.35, f" {rot} ≥ {lim:.0f}%", fontsize=8, color=INK2, va="bottom")
    ax.set_xlabel("Gap de custo por km vs. mediana do grupo (%)"); ax.grid(axis="y", visible=False)
    ax.set_title(f"Ranking de gap de eficiência: {topo} maiores diferenças por veículo")
    ax.legend(handles=[Patch(facecolor=NIVEL_COR[n], label=NIVEL_ROT[n]) for n in NIVEL_COR], loc="lower right")
    ax.set_xlim(min(0, d["gap_custo_km_pct"].min() - 3), d["gap_custo_km_pct"].max() + 6)
    fig.text(0.01, -0.02, "Cor = nível pelas regras (o pior entre os critérios de custo/km e de consumo); a posição da barra mostra só o gap de custo/km.",
             fontsize=8.5, color=INK2)
    return _salvar(fig, "fig_03_ranking_gap_veiculos.png")


def fig_gap_categoria(gcat, topo=12):
    d = gcat.head(topo).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.barh(d["veiculo_id"] + " · " + d["categoria"].map(CAT_ROT), d["gap_abs_rkm"], color=d["categoria"].map(CAT_COR),
            height=0.6, edgecolor=SURFACE, linewidth=2)
    for i, (v, p) in enumerate(zip(d["gap_abs_rkm"], d["gap_pct"])):
        txt = f"+R$ {v:.2f}/km" + (f"  ({p:+.0f}%)" if pd.notna(p) else "")
        ax.text(v + 0.01, i, txt, va="center", fontsize=9, color=INK2)
    ax.set_xlabel("Gap absoluto vs. mediana do grupo (R$/km)"); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, d["gap_abs_rkm"].max() * 1.35)
    ax.set_title(f"Ranking de gap por categoria: {topo} maiores diferenças (veículo × categoria)")
    usados = [c for c in cfg.CATEGORIAS if c in set(gcat.head(topo)["categoria"])]
    ax.legend(handles=[Patch(facecolor=CAT_COR[c], label=CAT_ROT[c]) for c in usados], loc="lower right")
    return _salvar(fig, "fig_04_ranking_gap_categorias.png")


def fig_correlacao(corr):
    rot = {"gap_custo_km_pct": "Gap custo/km", "gap_consumo_pct": "Gap consumo", "gap_manutencao_pct": "Gap manutenção/km",
           "gap_pedagio_pct": "Gap pedágio/km", "rpm_rel_grupo_pct": "RPM relativo ao grupo",
           "temp_rel_grupo_c": "Temp. relativa ao grupo", "pct_alertas_operacao": "% leituras c/ alerta"}
    cmap = LinearSegmentedColormap.from_list("div", ["#eb6834", "#efeee9", "#2a78d6"])
    fig, ax = plt.subplots(figsize=(7.4, 6))
    im = ax.imshow(corr.values, cmap=cmap, vmin=-1, vmax=1)
    labels = [rot.get(c, c) for c in corr.columns]
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, rotation=40, ha="right")
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels); ax.grid(False)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=8.5,
                    color=INK if abs(corr.values[i, j]) < 0.7 else "white")
    fig.colorbar(im, ax=ax, shrink=0.8, label="Correlação de Pearson")
    ax.set_title("Correlação entre indicadores relativos ao grupo (30 veículos)")
    return _salvar(fig, "fig_05_correlacao.png")


def fig_telemetria(resumo):
    d = resumo.sort_values("veiculo_id")
    tipos = [("temp_alta", "TEMP_ALTA", "#e34948"), ("rpm_alto", "RPM_ALTO", "#eb6834"),
             ("vel_alta", "VEL_ALTA", "#6250d6"), ("comb_baixo", "COMB_BAIXO", "#eda100")]
    fig, ax = plt.subplots(figsize=(12, 4.4))
    base = np.zeros(len(d))
    for col, rot, cor in tipos:
        v = d[col] / d["n_leituras"] * 100
        ax.bar(d["veiculo_id"].str.replace("VEI-", ""), v, bottom=base, color=cor, width=0.7, edgecolor=SURFACE, linewidth=1.5, label=rot)
        base += v.values
    ax.set_xlabel("Veículo (VEI-nnn)  ·  001–010 leve urbana, 011–020 média mista, 021–030 pesada rodoviária")
    ax.set_ylabel("% das leituras com o alerta"); ax.grid(axis="x", visible=False)
    ax.set_title("Anomalias de telemetria por veículo (limites do código ESP32)")
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    return _salvar(fig, "fig_06_anomalias_telemetria.png")


def fig_modelo(res):
    m = res["metricas_arvore"]
    cm = np.array([[m["tn"], m["fp"]], [m["fn"], m["tp"]]])
    cmap = LinearSegmentedColormap.from_list("seq", ["#efeee9", "#2a78d6"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={"width_ratios": [1, 1.3], "wspace": 0.75})
    a1.imshow(cm, cmap=cmap, vmin=0, vmax=cm.max() * 1.1); a1.grid(False)
    for i in range(2):
        for j in range(2):
            a1.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=16, fontweight="bold",
                    color="white" if cm[i, j] > cm.max() * 0.55 else INK)
    a1.set_xticks([0, 1]); a1.set_xticklabels(["Eficiente", "Ineficiente"]); a1.set_yticks([0, 1]); a1.set_yticklabels(["Eficiente", "Ineficiente"])
    a1.set_xlabel("Previsto pelo modelo"); a1.set_ylabel("Rótulo real (regra mensal)")
    a1.set_title(f"Matriz de confusão (teste) — acurácia {m['acuracia']*100:.1f}%")
    imp = res["importancias"].iloc[::-1]
    a2.barh(imp.index, imp.values, color="#2a78d6", height=0.6, edgecolor=SURFACE, linewidth=2)
    a2.set_xlabel("Importância na árvore"); a2.grid(axis="y", visible=False)
    a2.set_title("Atributos que mais pesam na decisão")
    return _salvar(fig, "fig_07_modelo_avaliacao.png")


def fig_arvore(res):
    from model import FEATURES
    fig, ax = plt.subplots(figsize=(15, 6.5))
    plot_tree(res["arvore"], feature_names=FEATURES, class_names=["eficiente", "ineficiente"], filled=True,
              rounded=True, impurity=False, fontsize=8, ax=ax)
    ax.set_title("Árvore de decisão treinada (profundidade máxima 3)")
    return _salvar(fig, "fig_08_arvore_decisao.png")


# --------------------------------------------------------------------------
# Diagrama de arquitetura
# --------------------------------------------------------------------------
def fig_arquitetura():
    fig, ax = plt.subplots(figsize=(15.5, 8.6))
    ax.set_xlim(0, 15.6); ax.set_ylim(0, 9.4); ax.axis("off")

    def caixa(x, y, w, h, titulo, sub, simulado=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15",
                                    facecolor="#fff4ec" if simulado else "#eaf2fc",
                                    edgecolor="#eb6834" if simulado else "#2a78d6",
                                    linewidth=1.8, linestyle=(0, (5, 3)) if simulado else "-"))
        ax.text(x + w / 2, y + h * 0.66, titulo, ha="center", va="center", fontsize=10.5, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=8.6, color=INK2)

    def seta(p0, p1):
        ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.5))

    W, H = 3.25, 1.45
    xs = [0.3, 4.2, 8.1, 12.0]
    # linha 0: ESP32
    caixa(0.3, 7.5, W, H, "ESP32 simulado (Wokwi)", "esp32/sketch.ino · leituras no\nMonitor Serial + alertas", simulado=True)
    # linha 1
    y1 = 5.1
    caixa(xs[0], y1, W, H, "Arquivos de entrada", "data/raw: CSV · TXT · JSON\n+ telemetria CSV (simulados)", simulado=True)
    caixa(xs[1], y1, W, H, "Ingestão e normalização", "src/ingestion.py\nplacas, datas, unidades, categorias")
    caixa(xs[2], y1, W, H, "Verificações de qualidade", "src/quality.py\ndescarta · corrige · sinaliza")
    caixa(xs[3], y1, W, H, "Base integrada mensal", "src/integration.py\nveículo × mês (custos+telemetria)")
    # linha 2
    y2 = 2.3
    caixa(xs[0], y2, W, H, "Indicadores e benchmark", "src/benchmark.py\ncusto/km, km/l, grupos, quartis")
    caixa(xs[1], y2, W, H, "Gap de eficiência", "src/benchmark.py\nabsoluto e % vs. mediana do grupo")
    caixa(xs[2], y2, W, H, "Diagnóstico por regras", "src/diagnosis.py\neficiente · atenção · ineficiente")
    caixa(xs[3], y2, W, H, "Resultados e comparação", "outputs/ (CSV, gráficos, relatórios)\nregras × modelo")
    # linha 3
    caixa(xs[2], 0.2, W, 1.35, "Modelo supervisionado", "src/model.py · Árvore de Decisão\n(+ MLP opcional)")
    # setas
    seta((1.9, 7.5), (1.9, y1 + H))
    for a, b in zip(xs[:3], xs[1:]):
        seta((a + W, y1 + H / 2), (b, y1 + H / 2))
    # cotovelo integração -> indicadores
    ax.plot([xs[3] + W / 2, xs[3] + W / 2], [y1, 4.35], color=INK2, lw=1.5)
    ax.plot([xs[3] + W / 2, xs[0] + W / 2], [4.35, 4.35], color=INK2, lw=1.5)
    seta((xs[0] + W / 2, 4.35), (xs[0] + W / 2, y2 + H))
    for a, b in zip(xs[:3], xs[1:]):
        seta((a + W, y2 + H / 2), (b, y2 + H / 2))
    seta((xs[1] + W, y2 + 0.35), (xs[2], 0.9))          # gap -> modelo (rótulos/atributos)
    seta((xs[2] + W, 0.9), (xs[3] + W / 2, y2))           # modelo -> resultados
    ax.text(xs[1] + W + 0.1, 1.75, "atributos\nrelativos ao grupo", fontsize=8, color=INK2, ha="left")
    ax.legend(handles=[Patch(facecolor="#eaf2fc", edgecolor="#2a78d6", label="Funcional (código executável)"),
                       Patch(facecolor="#fff4ec", edgecolor="#eb6834", linestyle="--", label="Simulado (dados / sensores)")],
              loc="upper right", bbox_to_anchor=(1.0, 1.0), fontsize=10)
    ax.set_title("Arquitetura e fluxo de processamento — Sprint 2 (Calculadora de Redução de Custos de Frota)",
                 fontsize=13, fontweight="bold", loc="left")
    return _salvar(fig, "fig_00_arquitetura.png")
