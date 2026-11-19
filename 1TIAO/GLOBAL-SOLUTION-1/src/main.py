"""
AquaAlerta - programa principal.

Uso:
    python src/main.py              -> executa o pipeline completo
    python src/main.py --consultar  -> menu para consultar uma residência
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import analise
import banco
import gerar_dados
import modelo

ARQUIVO_CSV = gerar_dados.ARQUIVO_CSV


def preparar_base():
    if not ARQUIVO_CSV.exists():
        gerar_dados.salvar_csv(gerar_dados.gerar_leituras(gerar_dados.gerar_residencias()))
    df, removidos = analise.carregar_dados(ARQUIVO_CSV)
    return analise.criar_variaveis(df), removidos


def pipeline():
    print("=" * 60)
    print("AquaAlerta - Monitoramento de consumo de água (POC)")
    print("Base SIMULADA - ver docs/ para origem e limitações")
    print("=" * 60)

    df, removidos = preparar_base()
    print(f"\n[1] Dados carregados: {len(df)} leituras de "
          f"{df['residencia_id'].nunique()} residências ({removidos} removidas na limpeza)")

    print("\n[2] Resumo estatístico:")
    print(analise.resumo_estatistico(df).to_string())

    media_casa = df.groupby("residencia_id")["litros_hab_dia"].mean()
    faixas = media_casa.apply(analise.classificar_faixa).value_counts()
    print("\n[3] Residências por faixa de consumo per capita:")
    for faixa, qtd in faixas.items():
        print(f"    {faixa:<22} {qtd:>3} residências")

    # Regra simples (linha de base)
    df["alerta_regra"] = df.apply(lambda l: 1 if analise.regra_alerta(l) else 0, axis=1)

    # Modelo de classificação
    treino, teste = modelo.separar_por_residencia(df)
    arvore = modelo.treinar(treino)
    prev_teste = arvore.predict(teste[modelo.FEATURES])
    m_modelo = modelo.avaliar(teste["vazamento"], prev_teste)
    m_regra = modelo.avaliar(teste["vazamento"], teste["alerta_regra"])
    print(f"\n[4] Treino: {treino['residencia_id'].nunique()} casas | "
          f"Teste: {teste['residencia_id'].nunique()} casas")
    print(f"    {'Métrica':<10}{'Regra simples':>15}{'Árvore de decisão':>20}")
    for k in m_modelo:
        print(f"    {k:<10}{m_regra[k]:>15}{m_modelo[k]:>20}")

    df["alerta_modelo"] = arvore.predict(df[modelo.FEATURES])

    # Banco de dados
    con = banco.conectar()
    n = banco.importar_csv(con, ARQUIVO_CSV)
    alertas = [(int(r.residencia_id), r.data.date().isoformat(), "Árvore de decisão")
               for r in df[df["alerta_modelo"] == 1].itertuples()]
    banco.salvar_alertas(con, alertas)
    print(f"\n[5] Banco SQLite: {n} leituras importadas, {len(alertas)} alertas gravados")
    print("    Consumo por bairro (L/hab/dia):")
    for bairro, casas, lhd in banco.consumo_por_bairro(con):
        print(f"      {bairro:<18} {casas:>2} casas  {lhd:>6}")
    print("    Residências com alerta (top 5):")
    for rid, dias, primeiro in banco.residencias_com_alerta(con)[:5]:
        print(f"      Casa {rid:>2}: {dias:>2} dias em alerta, desde {primeiro}")
    con.close()

    # Gráficos
    analise.grafico_distribuicao(df)
    casa_exemplo = int(df[df["vazamento"] == 1]["residencia_id"].iloc[0])
    analise.grafico_residencia(df, casa_exemplo, analise.PASTA_DOCS / "grafico_residencia_exemplo.png")
    modelo.grafico_matriz(teste["vazamento"], prev_teste)
    print(f"\n[6] Gráficos salvos em docs/ (casa de exemplo: {casa_exemplo})")
    return df, m_modelo, m_regra


def menu_consulta():
    df, _ = preparar_base()
    treino, _ = modelo.separar_por_residencia(df)
    arvore = modelo.treinar(treino)
    while True:
        entrada = input("\nNº da residência (1-40) ou 'sair': ").strip().lower()
        if entrada == "sair":
            break
        if not entrada.isdigit() or int(entrada) not in df["residencia_id"].values:
            print("Residência inválida.")
            continue
        casa = df[df["residencia_id"] == int(entrada)]
        ultimos = casa.tail(7)
        previsoes = arvore.predict(ultimos[modelo.FEATURES])
        media = casa["litros_hab_dia"].mean()
        print(f"Moradores: {casa['moradores'].iloc[0]} | Média: {media:.0f} L/hab/dia "
              f"-> {analise.classificar_faixa(media)}")
        if previsoes.sum() >= 3:
            print(f"ALERTA: {previsoes.sum()} dos últimos 7 dias com padrão de vazamento. "
                  "Verifique torneiras, descargas e o hidrômetro com tudo fechado.")
        else:
            print("Sem sinal de vazamento nos últimos 7 dias.")


if __name__ == "__main__":
    if "--consultar" in sys.argv:
        menu_consulta()
    else:
        pipeline()
