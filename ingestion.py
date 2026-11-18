"""Módulo de DADOS — ingestão e normalização.

Lê as fontes de custo em três formatos (CSV, TXT delimitado por "|" e JSON),
o cadastro da frota e a telemetria, e devolve tudo em um esquema único.
Nesta etapa NADA é descartado: os problemas são apenas normalizados e
registrados; a decisão de descartar/sinalizar é do módulo quality.py.
"""
import hashlib
import json
import re
import unicodedata

import numpy as np
import pandas as pd

import config as cfg

COLUNAS_PADRAO = [
    "registro_id", "fonte_arquivo", "formato_origem", "linha_origem",
    "placa_original", "placa_norm", "veiculo_id",
    "data_original", "data", "categoria_original", "categoria", "categoria_reconhecida",
    "valor_reais", "litros", "km_rodados", "unidade_original", "correcoes",
]


# --------------------------------------------------------------------------
# Funções de normalização
# --------------------------------------------------------------------------
def sem_acento(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()


def normalizar_placa(p):
    """'abc-1234', ' ABC1234 ' -> 'ABC1234' (vazio -> None)."""
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return None
    s = re.sub(r"[^A-Za-z0-9]", "", str(p)).upper()
    return s or None


def normalizar_categoria(c):
    """Devolve (categoria_padrao, reconhecida?)."""
    chave = sem_acento(c)
    if chave in cfg.MAPA_CATEGORIAS:
        return cfg.MAPA_CATEGORIAS[chave], True
    return "outros", False


def parse_numero_br(s):
    """'R$ 1.234,56' -> 1234.56 ; '-350,00' -> -350.0 ; '' -> NaN."""
    if s is None:
        return np.nan
    t = str(s).replace("R$", "").replace(" ", "").strip()
    if not t:
        return np.nan
    t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return np.nan


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


# --------------------------------------------------------------------------
# Cadastro da frota
# --------------------------------------------------------------------------
def ler_frota(caminho=cfg.ARQ_FROTA):
    frota = pd.read_csv(caminho, dtype={"placa": str})
    frota["placa_norm"] = frota["placa"].map(normalizar_placa)
    frota["grupo"] = frota["porte"] + "_" + frota["perfil_uso"]
    return frota


# --------------------------------------------------------------------------
# Leitores por formato (cada um devolve o esquema único, ainda sem remoções)
# --------------------------------------------------------------------------
def _finalizar(df, prefixo, frota):
    df["placa_norm"] = df["placa_original"].map(normalizar_placa)
    mapa = dict(zip(frota["placa_norm"], frota["veiculo_id"]))
    df["veiculo_id"] = df["placa_norm"].map(mapa)
    cat = df["categoria_original"].map(normalizar_categoria)
    df["categoria"] = cat.map(lambda x: x[0])
    df["categoria_reconhecida"] = cat.map(lambda x: x[1])
    df["registro_id"] = [f"{prefixo}-{int(n):05d}" for n in df["linha_origem"]]

    def _correcoes(r):
        c = []
        if r["placa_norm"] and str(r["placa_original"]) != r["placa_norm"]:
            c.append("placa_normalizada")
        if r["categoria_reconhecida"] and sem_acento(r["categoria_original"]) != r["categoria"]:
            c.append(f"categoria:{r['categoria_original']}->{r['categoria']}")
        if str(r["unidade_original"]).lower() == "ml":
            c.append("unidade:ml->L")
        if r["formato_origem"] == "txt":
            c.append("numero_br_convertido")
        return ";".join(c)

    df["correcoes"] = df.apply(_correcoes, axis=1)
    return df[COLUNAS_PADRAO]


def ler_combustivel_csv(caminho, frota):
    raw = pd.read_csv(caminho, dtype=str, keep_default_na=False)
    n = len(raw)
    unidade = raw["unidade"].str.strip().str.lower()
    volume = pd.to_numeric(raw["volume"], errors="coerce")
    litros = np.where(unidade == "ml", volume / 1000.0, volume)
    df = pd.DataFrame({
        "fonte_arquivo": caminho.name, "formato_origem": "csv",
        "linha_origem": np.arange(2, n + 2),  # linha 1 = cabeçalho
        "placa_original": raw["placa"],
        "data_original": raw["dt_abastecimento"],
        "data": pd.to_datetime(raw["dt_abastecimento"], format="%d/%m/%Y", errors="coerce"),
        "categoria_original": "Combustível",
        "valor_reais": pd.to_numeric(raw["valor_total_rs"], errors="coerce"),
        "litros": litros,
        "km_rodados": pd.to_numeric(raw["km_percorridos"], errors="coerce"),
        "unidade_original": raw["unidade"],
    })
    return _finalizar(df, "COMB", frota)


def ler_manutencao_txt(caminho, frota):
    """TXT com '|' : ignora linhas de comentário (#) e guarda o nº da linha real."""
    cabecalho, linhas = None, []
    for i, ln in enumerate(caminho.read_text(encoding="utf-8").splitlines(), start=1):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        partes = [p.strip() for p in ln.split("|")]
        if cabecalho is None:
            cabecalho = partes
            continue
        linhas.append([i] + partes)
    raw = pd.DataFrame(linhas, columns=["linha"] + cabecalho)
    df = pd.DataFrame({
        "fonte_arquivo": caminho.name, "formato_origem": "txt",
        "linha_origem": raw["linha"],
        "placa_original": raw["placa"],
        "data_original": raw["data"],
        "data": pd.to_datetime(raw["data"], format="%d/%m/%Y", errors="coerce"),
        "categoria_original": raw["tipo"],
        "valor_reais": raw["valor"].map(parse_numero_br),
        "litros": np.nan, "km_rodados": np.nan, "unidade_original": "",
    })
    return _finalizar(df, "MANU", frota)


def ler_outros_json(caminho, frota):
    doc = json.loads(caminho.read_text(encoding="utf-8"))
    raw = pd.DataFrame(doc["registros"])
    n = len(raw)
    df = pd.DataFrame({
        "fonte_arquivo": caminho.name, "formato_origem": "json",
        "linha_origem": np.arange(1, n + 1),  # posição no array "registros"
        "placa_original": raw["veiculo"].fillna(""),
        "data_original": raw["data"],
        "data": pd.to_datetime(raw["data"], format="%Y-%m-%d", errors="coerce"),
        "categoria_original": raw["categoria"],
        "valor_reais": pd.to_numeric(raw["valor"], errors="coerce"),
        "litros": np.nan, "km_rodados": np.nan, "unidade_original": "",
    })
    return _finalizar(df, "JSON", frota), doc.get("fonte", "")


def ler_telemetria(caminho, frota):
    raw = pd.read_csv(caminho, dtype=str, keep_default_na=False)
    n = len(raw)
    df = pd.DataFrame({
        "registro_id": [f"TELE-{i:05d}" for i in range(2, n + 2)],
        "linha_origem": np.arange(2, n + 2),
        "veiculo_id": raw["veiculo_id"].str.strip().str.upper(),
        "data_hora": pd.to_datetime(raw["data_hora"], format="%Y-%m-%d %H:%M:%S", errors="coerce"),
        "velocidade_kmh": pd.to_numeric(raw["velocidade_kmh"], errors="coerce"),
        "rpm": pd.to_numeric(raw["rpm"], errors="coerce"),
        "temp_motor_c": pd.to_numeric(raw["temp_motor_c"], errors="coerce"),
        "nivel_combustivel_pct": pd.to_numeric(raw["nivel_combustivel_pct"], errors="coerce"),
        "alerta": raw["alerta"].str.strip(),
    })
    df["mes_ref"] = df["data_hora"].dt.strftime("%Y-%m")
    return df


# --------------------------------------------------------------------------
# Orquestração da ingestão
# --------------------------------------------------------------------------
def ingerir_tudo():
    """Lê todas as fontes. Retorna (frota, custos_norm, telemetria_raw, log_arquivos)."""
    frota = ler_frota()
    comb = ler_combustivel_csv(cfg.ARQ_COMBUSTIVEL, frota)
    manu = ler_manutencao_txt(cfg.ARQ_MANUTENCAO, frota)
    outros, fonte_json = ler_outros_json(cfg.ARQ_OUTROS_JSON, frota)
    tele = ler_telemetria(cfg.ARQ_TELEMETRIA, frota)
    custos = pd.concat([comb, manu, outros], ignore_index=True)

    descricao = {
        cfg.ARQ_FROTA.name: ("csv", "cadastro da frota (simulado)", len(frota)),
        cfg.ARQ_COMBUSTIVEL.name: ("csv", "abastecimentos (simulado)", len(comb)),
        cfg.ARQ_MANUTENCAO.name: ("txt", "oficina parceira (simulado)", len(manu)),
        cfg.ARQ_OUTROS_JSON.name: ("json", f"{fonte_json} (simulado)", len(outros)),
        cfg.ARQ_TELEMETRIA.name: ("csv", "telemetria ESP32/Wokwi (simulada)", len(tele)),
    }
    caminhos = {cfg.ARQ_FROTA.name: cfg.ARQ_FROTA, cfg.ARQ_COMBUSTIVEL.name: cfg.ARQ_COMBUSTIVEL,
                cfg.ARQ_MANUTENCAO.name: cfg.ARQ_MANUTENCAO, cfg.ARQ_OUTROS_JSON.name: cfg.ARQ_OUTROS_JSON,
                cfg.ARQ_TELEMETRIA.name: cfg.ARQ_TELEMETRIA}
    log = pd.DataFrame([
        dict(arquivo=nome, pasta="data/raw", formato=f, origem=o, registros_lidos=q,
             tamanho_bytes=caminhos[nome].stat().st_size, sha256=sha256(caminhos[nome]))
        for nome, (f, o, q) in descricao.items()
    ])
    return frota, custos, tele, log
