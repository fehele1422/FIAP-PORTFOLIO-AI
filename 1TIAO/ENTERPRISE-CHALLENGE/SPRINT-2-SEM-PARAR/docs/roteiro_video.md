# Roteiro do vídeo (até 5 minutos, narração humana)

Regras do enunciado: **até 5 min**, narração por voz (ou legenda), publicado no **YouTube como "não listado"**,
com o link no `.txt` do Portal do Aluno **e** no README. Mostrar o fluxo **da leitura dos arquivos ao diagnóstico**,
explicando o **benchmark, os principais gaps, as anomalias e os resultados básicos do modelo**.

Dica: grave a tela com o terminal aberto na raiz do repositório e o VS Code ao lado; ensaie uma vez com cronômetro.
Cada integrante pode narrar um bloco (todos devem aparecer contribuindo).

| Tempo | Bloco | O que mostrar na tela | O que dizer (sugestão — adapte com suas palavras) |
|---|---|---|---|
| 0:00–0:25 | **Abertura** | Título do README e diagrama (`fig_00_arquitetura.png`) | "Somos o grupo X. Esta é a Sprint 2 do Challenge Sem Parar. O gestor de frota quer saber quanto a operação custa e onde ela está menos eficiente. Vamos mostrar o fluxo, da leitura dos arquivos ao diagnóstico." |
| 0:25–1:05 | **ESP32 / telemetria** | Wokwi: circuito, rodar, girar potenciômetro até estourar a temperatura; Monitor Serial com `TEMP_ALTA`, LED aceso | "Simulamos um veículo no ESP32. Quatro potenciômetros representam temperatura, rotação, velocidade e combustível. A cada 2 segundos o Monitor Serial imprime a leitura com o ID do veículo. Se passar dos limites do porte, o `if` do código aciona o LED, o buzzer e o alerta." |
| 1:05–1:40 | **Dados e ingestão** | `data/raw/` (CSV, TXT, JSON); rodar `python src/main.py` | "Temos 5 fontes em 3 formatos, com placas, datas e unidades diferentes. O Python lê tudo e padroniza em um único esquema, com a origem de cada registro." |
| 1:40–2:25 | **Qualidade** | `outputs/relatorio_qualidade.csv` e `quarentena_registros.csv` | "Inserimos inconsistências de propósito: negativos, vazios, duplicados, placas inexistentes e valores impossíveis. Foram descartados 76 registros de custo e 41 leituras, todos na quarentena com o motivo. Também sinalizamos 6 registros e corrigimos milhares de placas e formatos. E conferimos contra o gabarito: 26 de 26 verificações batem." |
| 2:25–3:10 | **Benchmark e gap** | `fig_01_benchmark_custo_km.png`, `fig_03_ranking_gap_veiculos.png`, `fig_04_ranking_gap_categorias.png` | "Comparamos cada veículo só com o seu grupo: leve urbana, média mista e pesada rodoviária, usando a mediana como referência. O maior gap é do VEI-012, 25,6% acima do grupo. Por categoria, o maior desvio é a manutenção do VEI-024: R$ 0,67 por km a mais." |
| 3:10–3:50 | **Diagnóstico por regras** | `outputs/diagnostico_regras.csv` | "Regras: atenção a partir de 10% acima do grupo e ineficiente a partir de 20%, ou consumo 15% e 25% acima. Os limites vêm da variação normal de cerca de 5%. Resultado: 22 eficientes, 3 em atenção e 5 ineficientes." |
| 3:50–4:35 | **Modelo** | `fig_07_modelo_avaliacao.png`, `outputs/comparacao_regras_modelo.csv` | "Treinamos uma árvore de decisão. Rótulo: mês com custo/km 20% acima do grupo. Treino com 21 veículos e teste com 9. Acurácia de 92,6%, mas atenção: dizer sempre 'eficiente' já daria 90,7%. Por isso olhamos também que a árvore achou 4 dos 5 meses ineficientes. Regras e modelo coincidem em 8 dos 9 veículos de teste; o nono, VEI-015, está em atenção; no treino, o VEI-021 diverge: as regras o veem como ineficiente pelo consumo (+26,7%), mas o custo/km ainda não passa do limite do modelo." |
| 4:35–5:00 | **Fechamento** | README: "funcional vs. simulado" e próximos passos | "Tudo funciona localmente e é reproduzível. Os dados são simulados. Na Sprint 3 vêm a estimativa de economia em reais e as recomendações. Obrigado!" |

**Checklist antes de publicar:** duração ≤ 5:00 · voz audível · sem senhas na tela · publicado como *Não listado* ·
link colado no `ENTREGA_PORTAL.txt` e no README.
