# Kanban — Sprint 2 (espelhar no Trello)

Link do quadro no Trello: https://trello.com/b/KU4W5MvF/challenge-sem-parar-sprint-2

Colunas sugeridas: **Backlog Sprint 3 · A fazer · Em andamento · Concluído (Sprint 2) · Pendente**

## ✅ Concluído nesta Sprint
| Cartão | Entregável | Responsável |
|---|---|---|
| ESP32 no Wokwi com 4 sensores, LED, buzzer e alertas por `if` | `esp32/sketch.ino`, `diagram.json` | `NOME` |
| Geração de dados simulados com inconsistências e ineficiências injetadas | `src/generate_data.py`, `data/raw/` | `NOME` |
| Ingestão e normalização (CSV, TXT, JSON) | `src/ingestion.py`, `data/processed/custos_padronizados.*` | `NOME` |
| Verificações de qualidade + quarentena + relatório | `src/quality.py`, `outputs/relatorio_qualidade.csv` | `NOME` |
| Base integrada mensal (custos + cadastro + telemetria) | `src/integration.py` | `NOME` |
| Benchmark por grupo e gap por veículo/categoria | `src/benchmark.py`, `outputs/` | `NOME` |
| Diagnóstico por regras com limites justificados | `src/diagnosis.py` | `NOME` |
| Modelo supervisionado (árvore) + avaliação + comparação com regras (+ MLP opcional) | `src/model.py` | `NOME` |
| README, dicionário de dados e diagrama da arquitetura | `README.md`, `docs/` | `NOME` |
| Vídeo de até 5 min (não listado no YouTube) | link no README | `NOME` |

## ⏳ Pendente / limitações conhecidas
- Telemetria histórica é simulada por script (o Wokwi não gera meses de dados); anexar prints/captura real do Monitor Serial.
- Modelo avaliado com poucos casos ineficientes no teste (5 meses): resultado ilustrativo.
- Limites das regras ainda não calibrados com dados reais.

## 🔜 Responsabilidades da Sprint 3
| Cartão | Responsável |
|---|---|
| Estimativa de economia em R$ por categoria (fechar parte do gap) | `NOME` |
| Motor de recomendações por causa-raiz (condução, manutenção, rota/pedágio) | `NOME` |
| Referência "leave-one-out" e recalibração dos limites | `NOME` |
| Integração da telemetria real do ESP32/Wokwi ao pipeline | `NOME` |
| (Opcional) extração de dados de PDFs/prints com OCR | `NOME` |
| Documentação e vídeo da Sprint 3 | `NOME` |
