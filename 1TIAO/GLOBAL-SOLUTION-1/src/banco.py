"""
AquaAlerta - Camada de banco de dados (SQLite).

Guarda as leituras dos hidrômetros e os alertas gerados, permitindo
consultas simples em SQL (ex.: ranking de consumo por bairro).
"""

import csv
import sqlite3
from pathlib import Path

ARQUIVO_DB = Path(__file__).resolve().parent.parent / "data" / "aquaalerta.db"

SQL_CRIAR = """
CREATE TABLE IF NOT EXISTS leituras (
    residencia_id INTEGER NOT NULL,
    bairro TEXT NOT NULL,
    moradores INTEGER NOT NULL,
    data TEXT NOT NULL,
    consumo_litros REAL NOT NULL,
    consumo_madrugada_litros REAL NOT NULL,
    vazamento INTEGER,
    PRIMARY KEY (residencia_id, data)
);
CREATE TABLE IF NOT EXISTS alertas (
    residencia_id INTEGER NOT NULL,
    data TEXT NOT NULL,
    motivo TEXT NOT NULL,
    PRIMARY KEY (residencia_id, data)
);
"""


def conectar(caminho=ARQUIVO_DB):
    con = sqlite3.connect(caminho)
    con.executescript(SQL_CRIAR)
    return con


def importar_csv(con, caminho_csv):
    """Lê o CSV linha a linha e insere no banco (ignora duplicadas)."""
    with open(caminho_csv, encoding="utf-8") as f:
        leitor = csv.DictReader(f)
        registros = [
            (int(l["residencia_id"]), l["bairro"], int(l["moradores"]), l["data"],
             float(l["consumo_litros"]), float(l["consumo_madrugada_litros"]),
             int(l["vazamento"]))
            for l in leitor
        ]
    con.executemany("INSERT OR IGNORE INTO leituras VALUES (?,?,?,?,?,?,?)", registros)
    con.commit()
    return len(registros)


def salvar_alertas(con, alertas):
    """alertas: lista de tuplas (residencia_id, data, motivo)."""
    con.execute("DELETE FROM alertas")
    con.executemany("INSERT INTO alertas VALUES (?,?,?)", alertas)
    con.commit()


def consumo_por_bairro(con):
    sql = """
        SELECT bairro,
               COUNT(DISTINCT residencia_id) AS residencias,
               ROUND(SUM(consumo_litros) / SUM(moradores), 1) AS litros_hab_dia
        FROM leituras
        GROUP BY bairro
        ORDER BY litros_hab_dia DESC
    """
    return con.execute(sql).fetchall()


def residencias_com_alerta(con):
    sql = """
        SELECT residencia_id, COUNT(*) AS dias_em_alerta, MIN(data) AS primeiro_alerta
        FROM alertas GROUP BY residencia_id ORDER BY dias_em_alerta DESC
    """
    return con.execute(sql).fetchall()
