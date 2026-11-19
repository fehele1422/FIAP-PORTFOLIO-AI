"""
AquaAlerta - Gerador da BASE SIMULADA de consumo de água residencial.

ATENÇÃO: os dados gerados aqui são SIMULADOS (sintéticos), criados apenas
para demonstrar a prova de conceito. Os parâmetros foram calibrados com
referências públicas:
  - consumo médio brasileiro ~154 L/hab/dia e Sudeste ~180 L/hab/dia (SNIS 2016);
  - recomendação da ONU de 110 L/hab/dia para necessidades básicas.

Cada linha representa um dia de leitura de um hidrômetro residencial.
Algumas residências recebem um "vazamento" a partir de um dia sorteado,
que aumenta o consumo total e, principalmente, o consumo de madrugada.
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

PASTA_DATA = Path(__file__).resolve().parent.parent / "data"
ARQUIVO_CSV = PASTA_DATA / "consumo_agua_simulado.csv"

N_RESIDENCIAS = 40
N_DIAS = 90
DATA_INICIAL = date(2026, 8, 1)
PERC_COM_VAZAMENTO = 0.25


def gerar_residencias(semente=42):
    """Cria o cadastro das residências (id, bairro, moradores, perfil de uso)."""
    rnd = random.Random(semente)
    bairros = ["Vila Esperança", "Jardim das Flores", "Parque Novo", "Centro"]
    residencias = []
    for i in range(1, N_RESIDENCIAS + 1):
        residencias.append({
            "residencia_id": i,
            "bairro": rnd.choice(bairros),
            "moradores": rnd.randint(1, 6),
            # perfil individual: algumas casas gastam mais, outras menos
            "litros_por_pessoa": rnd.gauss(155, 30),
        })
    return residencias


def gerar_leituras(residencias, semente=42):
    """Gera as leituras diárias com vazamentos injetados (rótulo simulado)."""
    rnd = random.Random(semente + 1)
    n_vaz = int(len(residencias) * PERC_COM_VAZAMENTO)
    ids_vazamento = set(rnd.sample([r["residencia_id"] for r in residencias], n_vaz))
    inicio_vaz = {rid: rnd.randint(20, 75) for rid in ids_vazamento}
    vazao_vaz = {rid: rnd.uniform(4, 25) for rid in ids_vazamento}  # litros/hora

    linhas = []
    for r in residencias:
        rid = r["residencia_id"]
        for d in range(N_DIAS):
            dia = DATA_INICIAL + timedelta(days=d)
            fim_de_semana = dia.weekday() >= 5
            fator = 1.12 if fim_de_semana else 1.0
            base = max(60, rnd.gauss(r["litros_por_pessoa"], 18)) * r["moradores"] * fator

            # madrugada (0h-5h): uso normal é baixo, às vezes alguém usa a descarga
            madrugada = abs(rnd.gauss(3, 2))
            if rnd.random() < 0.06:  # uso noturno ocasional legítimo
                madrugada += rnd.uniform(15, 45)

            vazando = rid in ids_vazamento and d >= inicio_vaz[rid]
            if vazando:
                vaz_hora = vazao_vaz[rid] * rnd.uniform(0.8, 1.2)
                base += vaz_hora * 24
                madrugada += vaz_hora * 5

            linhas.append({
                "residencia_id": rid,
                "bairro": r["bairro"],
                "moradores": r["moradores"],
                "data": dia.isoformat(),
                "consumo_litros": round(base + madrugada, 1),
                "consumo_madrugada_litros": round(madrugada, 1),
                "vazamento": int(vazando),
            })
    return linhas


def salvar_csv(linhas, caminho=ARQUIVO_CSV):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        escritor.writeheader()
        escritor.writerows(linhas)
    return caminho


if __name__ == "__main__":
    linhas = gerar_leituras(gerar_residencias())
    caminho = salvar_csv(linhas)
    print(f"Base simulada gerada: {caminho} ({len(linhas)} leituras)")
