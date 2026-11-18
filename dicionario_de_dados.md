# Dicionário de dados

Todos os dados são **simulados** (gerados por `src/generate_data.py`, semente 42). Período: 2026-05-01 a 2026-10-31.

## Entradas (`data/raw/`)

### `frota_cadastro.csv` — cadastro da frota (CSV, separador `,`)
| Campo | Tipo | Descrição |
|---|---|---|
| `veiculo_id` | texto | Identificador único (`VEI-001` … `VEI-030`) — chave de integração |
| `placa` | texto | Placa no padrão antigo (`ABC-1234`) ou Mercosul (`ABC1D23`) |
| `modelo` | texto | Descrição genérica do veículo |
| `porte` | texto | `leve`, `media` ou `pesada` |
| `perfil_uso` | texto | `urbana`, `mista` ou `rodoviaria` |
| `combustivel` | texto | Tipo de combustível (`gasolina/flex` ou `diesel`) |
| `ano_fabricacao` | inteiro | Ano |
| `capacidade_tanque_l` | inteiro | Capacidade do tanque em litros (usada para detectar abastecimentos impossíveis) |

O pipeline cria `grupo = porte + "_" + perfil_uso` (grupo de comparação do benchmark).

### `custos_combustivel.csv` — abastecimentos (CSV)
| Campo | Descrição |
|---|---|
| `placa` | Placa em formato livre (maiúsc./minúsc., com/sem hífen, espaços) |
| `dt_abastecimento` | Data `dd/mm/aaaa` |
| `volume` | Volume abastecido |
| `unidade` | `L` ou `ml` (mL é convertido para litros) |
| `valor_total_rs` | Valor pago em reais (ponto decimal) |
| `km_percorridos` | Km rodados desde o abastecimento anterior |

### `custos_manutencao.txt` — oficina parceira (TXT, separador `|`)
Linhas iniciadas por `#` são comentários (identificam a fonte). Campos: `placa|data|tipo|descricao|valor`.
Datas `dd/mm/aaaa`; `valor` em formato brasileiro (`1.234,56` ou `R$ 1.234,56`); `tipo` varia
(`Manutenção`, `MANUTENCAO`, `manut.`).

### `custos_pedagio_multas_impostos_outros.json` — TAG/financeiro (JSON)
Objeto com `fonte`, `descricao`, `moeda`, `formato_data` e a lista `registros`, cada um com
`veiculo` (placa), `data` (`aaaa-mm-dd`), `categoria` (com sinônimos), `valor` e `detalhe`.

### `telemetria_esp32.csv` — telemetria (CSV)
| Campo | Descrição |
|---|---|
| `veiculo_id` | Veículo |
| `data_hora` | `aaaa-mm-dd hh:mm:ss` |
| `velocidade_kmh` | Velocidade |
| `rpm` | Rotação do motor |
| `temp_motor_c` | Temperatura do motor (°C) |
| `nivel_combustivel_pct` | Nível do tanque (%) |
| `alerta` | `OK` ou combinação de `TEMP_ALTA`, `RPM_ALTO`, `VEL_ALTA`, `COMB_BAIXO` separados por `\|` |

## Saídas padronizadas (`data/processed/`)

### `custos_padronizados.csv` / `.json` — padrão único de custos
| Campo | Descrição |
|---|---|
| `registro_id` | Identificador do registro (`COMB-`, `MANU-` ou `JSON-` + nº da linha de origem) |
| `veiculo_id` | Veículo (obtido pela placa normalizada) |
| `data` / `mes_ref` | Data `aaaa-mm-dd` e mês de referência `aaaa-mm` |
| `categoria` | `combustivel`, `manutencao`, `pedagio`, `multas`, `impostos` ou `outros` |
| `valor_reais` | Valor em R$ |
| `litros`, `km_rodados` | Só para combustível (litros em L; km desde o abastecimento anterior) |
| `fonte_arquivo`, `formato_origem` | Arquivo e formato de onde veio |
| `sinalizacao` | `preco_litro_atipico` e/ou `categoria_nao_reconhecida` (registro mantido, com aviso) |
| `correcoes` | Correções automáticas aplicadas (`placa_normalizada`, `categoria:…`, `unidade:ml->L`, `numero_br_convertido`) |

### `quarentena_registros.csv` — registros descartados
`registro_id`, `fonte_arquivo`, `linha_origem`, `motivo`, `detalhe`, `tratamento` e os valores originais
(para conferência manual).

### `telemetria_padronizada.csv` — leituras válidas (mesmos campos da entrada + `mes_ref`)

### `base_integrada_mensal.csv` — 1 linha por veículo × mês (180 linhas)
| Campo | Descrição |
|---|---|
| `veiculo_id`, `mes_ref` | Chave |
| `combustivel`, `manutencao`, `pedagio`, `multas`, `impostos`, `outros` | Custo do mês por categoria (R$) |
| `litros`, `km_rodados` | Combustível e km do mês (somados dos abastecimentos válidos) |
| `custo_total`, `custo_km`, `consumo_kml` | Indicadores do mês (vazios se não houver cobertura) |
| `cobertura_ok`, `sinalizacao_mes` | `False` quando o mês não tem abastecimento válido |
| `porte`, `perfil_uso`, `grupo`, `capacidade_tanque_l` | Atributos do cadastro |
| `n_leituras`, `vel_media`, `rpm_medio`, `temp_media` | Telemetria do mês |
| `n_alerta_temp/rpm/vel/comb`, `n_alerta_operacional`, `pct_alertas_operacao` | Contagem de alertas |

### `dataset_modelo_mensal.csv` — base do modelo (meses válidos + atributos relativos ao grupo + `rotulo`)

## Relatórios (`outputs/`)
| Arquivo | Conteúdo |
|---|---|
| `arquivos_processados.csv` | Arquivos lidos, formato, origem, nº de registros, tamanho e SHA-256 |
| `relatorio_qualidade.csv` | Inconsistências, normalizações e tratamento aplicado |
| `indicadores_por_veiculo.csv` | Custo/km, km/l e participação por categoria, por veículo |
| `benchmark_grupos.csv` | Média, mediana, Q1, Q3, mín., máx. e desvio por grupo e indicador |
| `gap_por_veiculo.csv` / `gap_por_categoria.csv` | Gap absoluto e % vs. mediana do grupo (com ranking) |
| `ranking_gap_top3_por_categoria.csv` | 3 maiores gaps de cada categoria |
| `correlacoes.csv` | Matriz de correlação de Pearson |
| `diagnostico_regras.csv` | Nível (eficiente/atencao/ineficiente), motivo e principal desvio |
| `dispersao_natural_por_grupo.csv` | MAD e IQR do custo/km (justificativa dos limites) |
| `previsoes_teste.csv`, `exemplos_previsoes_teste.csv` | Previsões do modelo no teste e exemplos de acertos/erros |
| `importancia_atributos.csv`, `arvore_decisao.txt` | Interpretação da árvore |
| `comparacao_regras_modelo.csv` | Regras × modelo por veículo |
| `anomalias_telemetria_por_veiculo.csv`, `evidencias_anomalias_telemetria.csv` | Anomalias da telemetria |
| `validacao_gabarito_*.csv` | Conferência do pipeline contra o que foi injetado |
| `resumo_execucao.json` | Todos os números principais da execução |
