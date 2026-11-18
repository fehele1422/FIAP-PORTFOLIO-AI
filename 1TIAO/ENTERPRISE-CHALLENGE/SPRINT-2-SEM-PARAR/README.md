# FIAP - Faculdade de Informática e Administração Paulista

# Challenge Sem Parar — Sprint 2: Inteligência e Diagnóstico
### Calculadora de Redução de Custos de Frota

**Grupo:** Fernanda Letícia da Silva, João Victor Veneno, Deniel Reinaldo Barbosa e Bernardo Akin Chiusoli Mendes

## 👨‍🎓 Integrantes

| Integrante | RM | Perfil (LinkedIn ou GitHub) | Responsabilidade nesta Sprint |
|---|---|---|---|
| Fernanda Letícia da Silva | 576269 | [GitHub](https://github.com/fehele1422) · [LinkedIn](https://linkedin.com/in/fernanda-leticia-silva) | Desenvolvimento do projeto: ESP32/Wokwi, ingestão e qualidade, integração, benchmark e gap, diagnóstico por regras, modelo, README, GitHub, Trello e vídeo |
| João Victor Veneno | 574509 | — | Apoio na revisão dos dados e da qualidade (conferência dos resultados) |
| Deniel Reinaldo Barbosa | 574459 | — | Apoio na análise do benchmark e do diagnóstico (conferência dos resultados) |
| Bernardo Akin Chiusoli Mendes | 576239 | — | Apoio na documentação e na revisão do vídeo e do Kanban |

## 👩‍🏫 Professores

**Tutor(a):** [Tutoria FIAP](https://github.com/fiap-tutoria)

**Coordenador:** [André Godoi Chiovato](https://www.linkedin.com/in/andregodoichiovato/)

## 📜 Descrição

Segunda etapa do desafio em parceria FIAP × Sem Parar Empresas. Nesta Sprint, os dados de frota deixam de ser arquivos
isolados e viram uma base integrada, com benchmark, gap de eficiência e um primeiro diagnóstico (regras de negócio +
modelo supervisionado introdutório), além de uma simulação de telemetria em ESP32 (Wokwi) com alertas. **Todos os dados
são simulados/fictícios.**

## 🔗 Links do Projeto

| Item | Link |
|---|---|
| 🎥 Vídeo demonstrativo (YouTube, não listado) | https://youtu.be/hGpIvB_IukI |
| 🔌 Projeto no Wokwi (ESP32) | https://wokwi.com/projects/481057872499118081 |
| 📋 Kanban (Trello) | https://trello.com/b/KU4W5MvF/challenge-sem-parar-sprint-2 |

## 📢 Observações Gerais

- **Participação na competição (festival FIAP NEXT):** [ ] Sim, aceitamos participar / **[x] Não vamos participar**
- Todos os dados são simulados; os resultados mostram o funcionamento do fluxo, não resultados reais de uma frota.

---

## Sumário
1. [Evolução do projeto (Sprint 1 → Sprint 2)](#1-evolução-do-projeto-sprint-1--sprint-2)
2. [Arquitetura e fluxo de processamento](#2-arquitetura-e-fluxo-de-processamento)
3. [Estrutura do repositório](#3-estrutura-do-repositório)
4. [Como executar o código](#4-como-executar-o-código)
5. [Dados: fontes e rastreabilidade](#5-dados-fontes-e-rastreabilidade)
6. [Telemetria e detecção de anomalias (ESP32)](#6-telemetria-e-detecção-de-anomalias-esp32)
7. [Ingestão e normalização](#7-ingestão-e-normalização)
8. [Verificações de qualidade](#8-verificações-de-qualidade)
9. [Benchmark de custos](#9-benchmark-de-custos)
10. [Gap de eficiência](#10-gap-de-eficiência)
11. [Diagnóstico por regras de negócio](#11-diagnóstico-por-regras-de-negócio)
12. [Modelo supervisionado introdutório](#12-modelo-supervisionado-introdutório)
13. [Regras × modelo: coincidências e divergências](#13-regras--modelo-coincidências-e-divergências)
14. [O que é funcional e o que é simulado](#14-o-que-é-funcional-e-o-que-é-simulado)
15. [Limitações e cuidados na leitura dos resultados](#15-limitações-e-cuidados-na-leitura-dos-resultados)
16. [Próximos passos (Sprint 3) e Kanban](#16-próximos-passos-sprint-3-e-kanban)

---

## 1. Evolução do projeto (Sprint 1 → Sprint 2)

**Sprint 1 — Entendimento e planejamento.** O grupo compreendeu o problema do gestor de frota (custos de combustível,
manutenção, pedágio, multas e impostos espalhados em fontes diferentes), selecionou as User Stories, organizou os dados
necessários e planejou a arquitetura da Calculadora de Redução de Custos de Frota.
Detalhes das User Stories e dos artefatos: ver a entrega da Sprint 1 do grupo.

**Sprint 2 — Inteligência e Diagnóstico (esta entrega).** O planejamento virou um fluxo funcional e reproduzível:

| Pergunta do gestor | Como esta Sprint responde |
|---|---|
| *Quanto a minha operação realmente custa?* | Custos de 5 categorias integrados em uma base única por veículo e mês, com origem de cada registro identificada (seções 7 e 8) |
| *Onde ela está menos eficiente do que deveria?* | Benchmark por grupo comparável + gap de cada veículo contra a referência do seu grupo (seções 9 e 10) |
| *Como esse diagnóstico foi produzido?* | Regras explícitas com limites justificados (seção 11) e um modelo supervisionado simples para comparação (seções 12 e 13) |

A estimativa de economia em reais e o motor de recomendações ficam para a **Sprint 3**.

---

## 2. Arquitetura e fluxo de processamento

![Arquitetura](outputs/figuras/fig_00_arquitetura.png)

Fluxo implementado: **arquivos de entrada → ingestão e normalização → verificações de consistência → base integrada →
indicadores e benchmark → gap de eficiência → diagnóstico por regras e classificação supervisionada.**

| Módulo | Arquivo | Responsabilidade |
|---|---|---|
| Dados | `src/ingestion.py` | Lê CSV, TXT e JSON; normaliza placas, datas, unidades, números e categorias |
| Dados | `src/quality.py` | Verificações de qualidade; separa o que é descartado (quarentena) do que é mantido/sinalizado |
| Dados | `src/integration.py` | Base mensal por veículo (custos + cadastro + telemetria); exporta o conjunto padronizado |
| Dados | `src/telemetry.py` | Resumo de anomalias; conversor do Monitor Serial do Wokwi |
| Análise | `src/benchmark.py` | Indicadores, benchmark por grupo, gap por veículo e por categoria, correlações |
| Diagnóstico | `src/diagnosis.py` | Classificação por regras (eficiente / atenção / ineficiente) |
| Diagnóstico | `src/model.py` | Árvore de Decisão (e MLP opcional), avaliação e comparação com as regras |
| Apoio | `src/config.py` | **Todos os limites e constantes** em um só lugar |
| Apoio | `src/generate_data.py` | Gera os dados simulados e o gabarito do que foi injetado |
| Apoio | `src/validacao_gabarito.py` | Confere se o pipeline detectou o que foi injetado nos dados |
| Apoio | `src/viz.py`, `src/main.py` | Gráficos e orquestração do pipeline |

---

## 3. Estrutura do repositório

```
.
├── README.md
├── ENTREGA_PORTAL.txt            # arquivo .txt a enviar no Portal do Aluno
├── requirements.txt
├── data/
│   ├── raw/                      # ENTRADAS (cópia preservada; o pipeline nunca as altera)
│   │   ├── frota_cadastro.csv
│   │   ├── custos_combustivel.csv
│   │   ├── custos_manutencao.txt
│   │   ├── custos_pedagio_multas_impostos_outros.json
│   │   └── telemetria_esp32.csv
│   ├── simulacao/gabarito_simulacao.json   # o que foi injetado de propósito (só para validação)
│   └── processed/                # SAÍDAS padronizadas
│       ├── custos_padronizados.csv / .json
│       ├── telemetria_padronizada.csv
│       ├── base_integrada_mensal.csv
│       ├── dataset_modelo_mensal.csv
│       └── quarentena_registros.csv        # registros descartados, com motivo e linha de origem
├── src/                          # código Python (módulos acima)
├── esp32/                        # sketch.ino, diagram.json, README e evidências do Wokwi
├── outputs/                      # relatórios CSV, resumo_execucao.json e figuras/
└── docs/                         # dicionário de dados, roteiro do vídeo, Kanban, checklist
```

---

## 4. Como executar o código

Requisitos: **Python 3.10+** e as bibliotecas de `requirements.txt` (pandas, numpy, scikit-learn, matplotlib).
Testado com Python 3.13, pandas 3.0, numpy 2.5, scikit-learn 1.9 e matplotlib 3.11.

```bash
pip install -r requirements.txt

python src/generate_data.py   # (opcional) recria os dados simulados em data/raw (semente fixa = 42)
python src/main.py            # pipeline completo: lê data/raw e grava data/processed e outputs
```

Entrada → saída de exemplo: `data/raw/custos_combustivel.csv` (linha `ifo6e83,06/05/2026,150.62,L,946.94,650.8`) vira, em
`data/processed/custos_padronizados.csv`, um registro com `veiculo_id`, `data` em ISO (`2026-05-01`), `mes_ref`,
`categoria = combustivel`, `valor_reais`, `litros`, `km_rodados` e a lista de correções aplicadas.

O `main.py` também imprime um resumo e grava `outputs/resumo_execucao.json` com todos os números citados abaixo.
Os resultados são determinísticos: rodar de novo produz os mesmos arquivos.

---

## 5. Dados: fontes e rastreabilidade

**Não há dados reais de clientes da Sem Parar Empresas.** Tudo é fictício e foi gerado por `src/generate_data.py`
(semente fixa), com 3 perfis de frota e **6 meses de histórico (mai–out/2026)**, 30 veículos (10 por perfil).
Nenhuma senha, credencial ou dado pessoal está no repositório.

| Arquivo (`data/raw/`) | Formato | Origem (simulada) | Registros |
|---|---|---|---|
| `frota_cadastro.csv` | CSV (`,`) | Cadastro da frota | 30 |
| `custos_combustivel.csv` | CSV (`,`; datas dd/mm/aaaa) | Abastecimentos | 1.470 |
| `custos_manutencao.txt` | TXT (`\|`; vírgula decimal; comentários `#`) | Oficina parceira | 373 |
| `custos_pedagio_multas_impostos_outros.json` | JSON | Sistema de TAG/financeiro | 1.025 |
| `telemetria_esp32.csv` | CSV | Telemetria no formato do ESP32 | 10.812 |

**Perfis de frota (grupos de comparação):**

| Grupo | Veículos | Exemplo de modelos | Combustível | Uso |
|---|---|---|---|---|
| `leve_urbana` | VEI-001 a 010 | furgão, van de entrega | gasolina/flex | entregas urbanas |
| `media_mista` | VEI-011 a 020 | VUC, caminhão 3/4, toco | diesel | urbano + estrada |
| `pesada_rodoviaria` | VEI-021 a 030 | cavalo mecânico | diesel | rodovia |

**Rastreabilidade — o que foi feito:**
- Os arquivos de entrada em `data/raw/` **não são modificados** pelo pipeline (cópia preservada).
- `outputs/arquivos_processados.csv` registra, a cada execução, cada arquivo lido, formato, origem, nº de registros,
  tamanho e **hash SHA-256**.
- Cada registro padronizado carrega `registro_id`, `fonte_arquivo`, `formato_origem` e as `correcoes` aplicadas; cada
  descarte carrega a linha original e o motivo (`data/processed/quarentena_registros.csv`).
- Os campos estão descritos em [`docs/dicionario_de_dados.md`](docs/dicionario_de_dados.md).

**Inconsistências e ineficiências injetadas de propósito** (conforme pede o enunciado), registradas em
`data/simulacao/gabarito_simulacao.json`: negativos, campos vazios, duplicados, placas inexistentes, datas inválidas,
volumes e valores impossíveis, unidades em mL, categorias desconhecidas, sensor com falha (−999 °C) e 8 veículos com
ineficiências de tipos diferentes (condução agressiva, manutenção excessiva, rota com muito pedágio e uma moderada).

---

## 6. Telemetria e detecção de anomalias (ESP32)

Código, circuito, ligações e instruções: [`esp32/`](esp32/README.md).

- **ESP32 no Wokwi** com 4 potenciômetros (temperatura, rotação, velocidade, nível de combustível), LED e buzzer.
- Leituras a cada 2 s no **Monitor Serial**, em CSV, **com o `veiculo_id`**.
- **Estruturas condicionais (`if`)** comparam cada leitura com os limites do porte do veículo e emitem
  `TEMP_ALTA`, `RPM_ALTO`, `VEL_ALTA` ou `COMB_BAIXO` (ou `OK`), acendendo o LED e acionando o buzzer.

| Perfil | RPM máx. | Temp. máx. | Vel. máx. | Comb. mín. |
|---|---|---|---|---|
| leve urbana | 3000 | 105 °C | 80 km/h | 10 % |
| média mista | 2300 | 105 °C | 90 km/h | 10 % |
| pesada rodoviária | 1900 | 105 °C | 90 km/h | 10 % |

O mesmo conjunto de limites está em `src/config.py` e no `sketch.ino`. Como o Wokwi não gera meses de histórico, o CSV
`data/raw/telemetria_esp32.csv` (60 leituras por veículo por mês) foi gerado por script **reproduzindo o formato e as
regras do sketch**; uma captura real do Monitor Serial pode ser convertida com `telemetry.converter_serial_wokwi`.

**Resultado na telemetria integrada** (10.771 leituras válidas): **8,9 %** das leituras dispararam algum alerta.
Evidências em `outputs/evidencias_anomalias_telemetria.csv` (amostra por tipo de alerta) e
`outputs/anomalias_telemetria_por_veiculo.csv`.

![Anomalias](outputs/figuras/fig_06_anomalias_telemetria.png)

Leitura: VEI-021 (25,6 % das leituras com alerta, quase tudo `RPM_ALTO`), VEI-012 (17,8 %, `RPM_ALTO`),
VEI-024 (20,7 %) e VEI-007 (13,9 %), estes dois com `TEMP_ALTA` (44 e 40 leituras). Um alerta isolado **não** prova
ineficiência: VEI-022 e VEI-030 têm muitos alertas de RPM e custo por km dentro do normal (por isso a telemetria é
usada como apoio, não como critério único).

---

## 7. Ingestão e normalização

`src/ingestion.py` lê três formatos e produz **um esquema único**:

| Fonte | Particularidades tratadas |
|---|---|
| CSV (combustível) | placa em vários formatos, datas dd/mm/aaaa, volume em **L ou mL** (convertido para litros) |
| TXT com `\|` (manutenção) | linhas de comentário `#`, valores em formato brasileiro (`R$ 1.234,56`), tipo escrito de várias formas |
| JSON (pedágio/multas/impostos/outros) | datas ISO, categorias com sinônimos (`IPVA`, `Licenciamento`, `Lavagem`…), campos nulos |

Padronizações aplicadas: **placa** (`abc-1234`, ` ABC1234 ` → `ABC1234`, depois mapeada para `veiculo_id` pelo cadastro),
**datas** (→ `aaaa-mm-dd` e `mes_ref`), **unidades** (litros, km, R$), **categorias** (combustivel, manutencao, pedagio,
multas, impostos, outros). Saída: `data/processed/custos_padronizados.csv` e `.json`.

---

## 8. Verificações de qualidade

**Entrada:** 2.868 registros de custo e 10.812 leituras de telemetria. **Saída:** 2.792 registros de custo válidos
(**76 descartados**) e 10.771 leituras válidas (**41 descartadas**). Cada registro recebe no máximo **um** motivo de
descarte (o primeiro da sequência), então as contagens não se sobrepõem. Os descartados vão para
`data/processed/quarentena_registros.csv`.

| Verificação | Combustível | Manutenção | JSON | Telemetria | Tratamento |
|---|---:|---:|---:|---:|---|
| Campo obrigatório vazio | 8 | 5 | 6 | 8 | descartado |
| Data inválida (ex.: 31/02) | 3 | 2 | 2 | — | descartado |
| Data fora do período (mai–out/2026) | 3 | — | — | — | descartado |
| Veículo/placa inexistente no cadastro | 5 | 3 | 3 | 6 | descartado |
| Valor negativo ou zero | 5 | 3 | 3 | — | descartado |
| Registro duplicado (mantém a 1ª ocorrência) | 6 | 4 | 4 | 12 | descartado |
| Valor/volume/consumo incoerente¹ | 7 | 2 | 2 | 15² | descartado |
| Preço por litro fora de R$ 3,5–9,0 | 3 | — | — | — | **sinalizado (mantido)** |
| Categoria não reconhecida | — | — | 3 | — | **sinalizado** (vai para `outros`) |
| Volume em mL | 8 | — | — | — | **corrigido** (÷ 1000) |

¹ Combustível: volume acima de 125 % do tanque do veículo ou consumo fora da faixa plausível do porte (leve 4–20 km/l,
média 2,5–10, pesada 1,2–5). Demais categorias: valor de um único registro acima do máximo plausível (config.py).
² Telemetria: sensor fora da faixa física (temperatura −999 °C, velocidade 350 km/h).

Correções automáticas de normalização (não eliminam registros): 1.587 placas em formato diferente do cadastro,
354 valores em formato brasileiro e 288 sinônimos de categoria mapeados. Relatório completo e linha a linha:
`outputs/relatorio_qualidade.csv`.

**Cobertura:** a base mensal tem 180 linhas (30 veículos × 6 meses). Dois meses não têm nenhum abastecimento válido
(**VEI-004 em jul/2026** e **VEI-022 em set/2026**); eles **ficam na base, sinalizados**, e são excluídos dos
indicadores por km (sem km não há custo/km).

**Conferência contra o gabarito:** como os dados são simulados, `src/validacao_gabarito.py` compara o que foi injetado
com o que foi detectado: **26 de 26 verificações conferem** (`outputs/validacao_gabarito_qualidade.csv`).

---

## 9. Benchmark de custos

**Critério de comparação.** Grupo = **porte + perfil de uso** (`leve_urbana`, `media_mista`, `pesada_rodoviaria`), para
nunca comparar um caminhão pesado de rodovia com um utilitário leve de entregas urbanas. A **referência é a mediana**
do grupo: ao contrário da média, ela não é puxada pelos próprios veículos ineficientes. Os indicadores usam todos os
meses com cobertura válida (custo/km = custo total ÷ km total; consumo = km ÷ litros; participação = categoria ÷ total).

**Custo por km (R$/km)** — 10 veículos por grupo (`outputs/benchmark_grupos.csv`, que traz também mínimo, máximo e
desvio padrão e os mesmos indicadores por categoria):

| Grupo | Média | **Mediana** | Q1 | Q3 |
|---|---:|---:|---:|---:|
| Leve urbana | 0,97 | **0,92** | 0,91 | 0,99 |
| Média mista | 1,74 | **1,68** | 1,63 | 1,85 |
| Pesada rodoviária | 3,67 | **3,56** | 3,40 | 3,93 |

**Consumo (km/l):**

| Grupo | Média | **Mediana** | Q1 | Q3 |
|---|---:|---:|---:|---:|
| Leve urbana | 8,97 | **9,10** | 8,85 | 9,34 |
| Média mista | 5,26 | **5,49** | 5,14 | 5,54 |
| Pesada rodoviária | 2,50 | **2,56** | 2,47 | 2,65 |

**Participação média de cada categoria no custo total (%):**

| Grupo | Combustível | Manutenção | Pedágio | Multas | Impostos | Outros |
|---|---:|---:|---:|---:|---:|---:|
| Leve urbana | 74,1 | 13,2 | 2,6 | 2,0 | 6,1 | 2,1 |
| Média mista | 67,8 | 17,9 | 6,9 | 0,8 | 5,7 | 0,9 |
| Pesada rodoviária | 67,6 | 16,7 | 12,5 | 0,2 | 2,8 | 0,3 |

Em todos os grupos o combustível pesa de ~68 % a 74 % do custo; o pedágio só é relevante no perfil rodoviário.

![Benchmark](outputs/figuras/fig_01_benchmark_custo_km.png)
![Participação](outputs/figuras/fig_02_participacao_categorias.png)

---

## 10. Gap de eficiência

Para cada veículo: **gap absoluto** (R$/km do veículo − mediana do grupo) e **gap percentual** (absoluto ÷ mediana),
no custo total e **por categoria**. Para consumo, o gap mostra **quanto a mais de combustível por km** o veículo gasta
(`km/l da mediana ÷ km/l do veículo − 1`). Gap % de categoria só é calculado quando a referência é maior que
R$ 0,001/km (evita percentuais sem sentido em categorias quase nulas, como multas).

**Ranking por veículo** (maiores gaps de custo/km — completo em `outputs/gap_por_veiculo.csv`):

| # | Veículo | Grupo | Custo/km | Mediana do grupo | Gap R$/km | Gap % | Gap consumo |
|---|---|---|---:|---:|---:|---:|---:|
| 1 | VEI-012 | média mista | 2,11 | 1,68 | +0,43 | +25,6 % | +29,6 % |
| 2 | VEI-024 | pesada rod. | 4,44 | 3,56 | +0,89 | +24,9 % | +12,4 % |
| 3 | VEI-003 | leve urbana | 1,14 | 0,92 | +0,21 | +23,1 % | +22,4 % |
| 4 | VEI-007 | leve urbana | 1,12 | 0,92 | +0,20 | +21,9 % | +11,1 % |
| 5 | VEI-021 | pesada rod. | 4,06 | 3,56 | +0,50 | +14,0 % | +26,7 % |
| 6 | VEI-026 | pesada rod. | 4,03 | 3,56 | +0,47 | +13,3 % | +4,3 % |
| 7 | VEI-020 | média mista | 1,90 | 1,68 | +0,22 | +12,9 % | +11,6 % |
| 8 | VEI-015 | média mista | 1,89 | 1,68 | +0,21 | +12,4 % | +6,7 % |

**Ranking por categoria** — onde está o desvio (R$/km acima da mediana do grupo; `outputs/gap_por_categoria.csv`):

| # | Veículo · categoria | Gap R$/km | Gap % |
|---|---|---:|---:|
| 1 | VEI-024 · manutenção | +0,67 | +122 % |
| 2 | VEI-021 · combustível | +0,64 | +27 % |
| 3 | VEI-026 · pedágio | +0,40 | +96 % |
| 4 | VEI-012 · combustível | +0,32 | +28 % |
| 5 | VEI-024 · combustível | +0,32 | +13 % |
| 6 | VEI-003 · combustível | +0,15 | +22 % |
| 7 | VEI-015 · pedágio | +0,14 | +131 % |
| 8 | VEI-007 · manutenção | +0,14 | +122 % |

![Ranking por veículo](outputs/figuras/fig_03_ranking_gap_veiculos.png)
![Ranking por categoria](outputs/figuras/fig_04_ranking_gap_categorias.png)

**Análise descritiva.**
- Dois padrões de ineficiência aparecem: **combustível** (VEI-021, VEI-012, VEI-003: consumo 22–30 % acima do grupo)
  e **manutenção** (VEI-024 e VEI-007: gasto por km mais que o dobro da mediana — +122 %).
- O gap percentual engana quando a categoria é pequena (pedágio de VEI-015 é +131 %, mas são R$ 0,14/km); por isso o
  ranking por categoria é ordenado pelo **gap absoluto em R$/km**, que mostra a materialidade.
- VEI-026 e VEI-015 têm o desvio concentrado no **pedágio** (+96 % e +131 %), com consumo próximo ao do grupo: o
  problema é de rota, não de condução.

**Correlação simples** (Pearson, 30 veículos, indicadores *relativos ao grupo* para a diferença de porte não dominar —
`outputs/correlacoes.csv`):

| Par | r |
|---|---:|
| Gap de custo/km × gap de consumo | 0,86 |
| Gap de custo/km × gap de manutenção/km | 0,78 |
| Gap de manutenção/km × temperatura relativa ao grupo | 0,75 |
| Gap de consumo × % de leituras com alerta | 0,65 |
| Gap de consumo × RPM relativo ao grupo | 0,63 |
| Gap de custo/km × gap de pedágio/km | 0,24 |

O consumo e a manutenção explicam a maior parte do gap de custo; o pedágio quase não correlaciona porque só 2 veículos
têm excesso de pedágio. *Atenção:* as correlações com telemetria refletem em parte **como a simulação foi construída**
(veículos com manutenção excessiva foram simulados mais quentes); com dados reais podem ser diferentes.

![Correlação](outputs/figuras/fig_05_correlacao.png)

---

## 11. Diagnóstico por regras de negócio

Dois critérios, ambos contra a **mediana do grupo**; o nível final é o **pior** entre eles (limites em `src/config.py`):

| Critério | Eficiente | **Atenção** | **Ineficiente** |
|---|---|---|---|
| Gap de **custo por km** | < 10 % | ≥ 10 % | ≥ 20 % |
| Gap de **consumo** (a mais de combustível/km) | < 15 % | ≥ 15 % | ≥ 25 % |

**Por que esses limites** (`outputs/dispersao_natural_por_grupo.csv`):
- A variação normal do custo/km entre veículos do mesmo grupo é de ~**5 %** da mediana (MAD/mediana: 5,2 % leve,
  4,4 % média, 5,4 % pesada). **10 % ≈ 2×** essa variação (acima do que o acaso normal explica) e **20 % ≈ 4×**
  (desvio claro).
- Como o combustível é ~68–74 % do custo, **+15 % de consumo equivale a ~+10–11 % no custo/km** (alinhado ao limite de
  atenção) e **+25 % a ~+17–19 %** (próximo ao limite de ineficiência). O critério de consumo captura problemas
  de combustível que o custo total, diluído nas demais categorias, ainda não mostra.
- São limites iniciais, fáceis de explicar ao gestor; com dados reais, devem ser recalibrados (Sprint 3).

**Resultado:** 22 eficientes · **3 em atenção** · **5 ineficientes** (`outputs/diagnostico_regras.csv`, com a
`motivo_regras` e a **categoria de maior desvio** de cada veículo):

| Veículo | Nível | Motivo | Principal desvio |
|---|---|---|---|
| VEI-012 | ineficiente | custo/km +25,6 %; consumo +29,6 % | combustível |
| VEI-024 | ineficiente | custo/km +24,9 % | manutenção |
| VEI-003 | ineficiente | custo/km +23,1 %; consumo +22,4 % | combustível |
| VEI-007 | ineficiente | custo/km +21,9 % | manutenção |
| VEI-021 | ineficiente | custo/km +14,0 %; **consumo +26,7 %** | combustível |
| VEI-026 | atenção | custo/km +13,3 % | pedágio |
| VEI-020 | atenção | custo/km +12,9 % | combustível |
| VEI-015 | atenção | custo/km +12,4 % | pedágio |

VEI-021 mostra por que existem dois critérios: seu custo/km (+14 %) ficaria só em "atenção", mas o consumo 26,7 % acima
do grupo o torna ineficiente.

**Conferência contra o gabarito da simulação:** das 8 ineficiências injetadas, **as 8 foram sinalizadas** (5 como
ineficiente, 3 como atenção) e **nenhum dos 22 veículos normais foi sinalizado** (0 falso positivo).
Isso valida a lógica, mas é um cenário favorável: os desvios injetados são claros e os dados simulados têm pouco ruído.

---

## 12. Modelo supervisionado introdutório

**Tarefa.** Classificar cada **mês de cada veículo** como *ineficiente* (1) ou não (0) — 178 meses válidos
(30 veículos × 6 meses, menos os 2 meses sem abastecimento).

**Rótulo.** `1` se o custo/km do mês supera a mediana do grupo em **≥ 20 %** (o mesmo limite do nível "ineficiente" do
critério de custo das regras); `0` caso contrário (inclui os meses em "atenção"). Resultado: **18 meses ineficientes
(10 %)** e 160 não ineficientes.

**Atributos (8)**, todos relativos ao grupo ou normalizados pelo porte. O custo/km total **não** é atributo (para o
modelo não "copiar" o rótulo):

| Atributo | O que mede |
|---|---|
| `gap_consumo_pct` | % a mais de combustível por km vs. mediana do grupo (no mês) |
| `gap_manutencao_pct` | manutenção por km vs. mediana do grupo, em % |
| `gap_pedagio_pct` | pedágio por km vs. mediana do grupo, em % |
| `part_combustivel_pct` | participação do combustível no custo do mês |
| `km_mes_rel_grupo` | km do mês vs. mediana do grupo (utilização) |
| `pct_alertas_operacao` | % de leituras do mês com `TEMP_ALTA`, `RPM_ALTO` ou `VEL_ALTA` |
| `rpm_rel_limite_pct` | RPM médio como % do limite de RPM do ESP32 do porte |
| `temp_media` | temperatura média do motor no mês |

**Divisão treino/teste.** **Por veículo** (70/30, estratificada pelo nível das regras, `random_state=42`) — meses do
mesmo veículo nunca aparecem nos dois lados:
- **Treino:** 21 veículos / 124 meses (13 ineficientes).
- **Teste (reservado):** 9 veículos — VEI-005, 006, 007, 008, 011, 013, 015, 018, 029 — / 54 meses (5 ineficientes).

**Algoritmo.** `DecisionTreeClassifier(max_depth=3)` do scikit-learn: simples e interpretável (árvore completa em
`outputs/arvore_decisao.txt` e `outputs/figuras/fig_08_arvore_decisao.png`). Sem busca de hiperparâmetros nem validação
cruzada, como o enunciado permite.

**Avaliação no teste (54 meses):**

| | Previsto eficiente | Previsto ineficiente |
|---|---:|---:|
| **Real eficiente** | 46 | 3 |
| **Real ineficiente** | 1 | 4 |

| Medida | Árvore de Decisão | MLP (Ir além) | Baseline "tudo eficiente" |
|---|---:|---:|---:|
| **Acurácia** | **92,6 %** (50/54) | 94,4 % (51/54) | 90,7 % (49/54) |
| Ineficientes encontrados (recall) | **4 de 5** (80 %) | 2 de 5 (40 %) | 0 de 5 |
| Precisão ao apontar "ineficiente" | 4 de 7 (57 %) | 2 de 2 (100 %) | — |

**Como ler.** A acurácia sozinha engana: como só ~10 % dos meses são ineficientes, **um "modelo" que dissesse sempre
"eficiente" já acertaria 90,7 %**. A árvore fica pouco acima dessa linha de base em acurácia, mas é a que **mais
encontra os ineficientes** (4 de 5, contra 2 de 5 do MLP). O MLP acerta mais no total porque erra menos os eficientes,
porém deixa passar 3 dos 5 meses ineficientes. Na árvore, o atributo que mais pesa é o **gap de manutenção/km (74 %
da importância)**, seguido de gap de consumo (10 %), participação do combustível (9 %) e temperatura média (8 %).
No treino a árvore acerta 100 % — sinal de que decora um conjunto pequeno; o resultado do **teste** é o que vale.

**Exemplos de previsões do conjunto de teste** (`outputs/exemplos_previsoes_teste.csv`):

| Veículo · mês | Gap de custo/km no mês | Real | Previsto | Resultado |
|---|---:|---|---|---|
| VEI-007 · 2026-10 | +31,9 % | ineficiente | ineficiente | ✅ acerto: ineficiente detectado |
| VEI-007 · 2026-06 | +23,1 % | ineficiente | ineficiente | ✅ acerto |
| VEI-005 · 2026-05 | −0,5 % | eficiente | eficiente | ✅ acerto: eficiente reconhecido |
| VEI-005 · 2026-06 | +13,2 % | eficiente | eficiente | ✅ acerto |
| VEI-007 · 2026-05 | +16,7 % | eficiente | ineficiente | ❌ falso positivo (perto do limite de 20 %) |
| VEI-007 · 2026-08 | +16 % | eficiente | ineficiente | ❌ falso positivo (perto do limite) |
| VEI-015 · 2026-08 | +17,2 % | eficiente | ineficiente | ❌ falso positivo (perto do limite) |
| VEI-015 · 2026-07 | +20,1 % | ineficiente | eficiente | ❌ falso negativo (pedágio +130 % no mês, atributo que a árvore não usou) |

**Interpretação dos erros:** os 3 falsos positivos são meses com gap entre 16 % e 17 % — o veículo é de fato pior que o
grupo, mas ficou *abaixo* do limite de 20 % que define o rótulo, ou seja, erros de fronteira. O único falso negativo
(VEI-015, jul/26, +20,1 %) vem principalmente de excesso de pedágio, atributo que a árvore ignorou.

![Avaliação do modelo](outputs/figuras/fig_07_modelo_avaliacao.png)

---

## 13. Regras × modelo: coincidências e divergências

Comparação **por veículo** (`outputs/comparacao_regras_modelo.csv`): o modelo classifica o veículo como "ineficiente"
se ≥ 50 % dos seus meses forem previstos como ineficientes. Os 9 veículos de **teste** (fora da amostra) são o que conta;
os de treino aparecem marcados, pois o modelo já os viu.

**Veículos de teste (9):**

| Regras → Modelo | Veículos de teste |
|---|---|
| Ineficiente → ineficiente ✅ | VEI-007 |
| Eficiente → eficiente ✅ | 7 veículos (VEI-005, 006, 008, 011, 013, 018, 029) |
| Atenção → eficiente (faixa intermediária) | VEI-015 |

**Coincidem em 8 dos 9** veículos de teste; o nono (VEI-015) é "atenção", nível que o modelo binário não tem — ele o
trata como eficiente porque seus meses ruins são por pedágio.

**Divergências relevantes (treino, in-sample):**
- **VEI-021** — regras: *ineficiente* (consumo +26,7 %); modelo: *eficiente* (0 de 6 meses). O rótulo do modelo olha só
  o custo/km mensal (+14 % no período, nunca ≥ 20 %), enquanto as regras também olham o consumo. **É a divergência
  mais importante:** o modelo, treinado em rótulos de custo, não vê um problema de combustível que ainda não chegou
  ao custo total.
- **VEI-026** e **VEI-020** — regras: *atenção*; modelo: *eficiente* (apenas 1 de 6 meses de cada um passou de 20 %).
- Os outros 3 ineficientes de treino (VEI-012, 024, 003) coincidem, e nenhum veículo eficiente pelas regras foi
  apontado como ineficiente pelo modelo.

**Conclusão descritiva.** Onde há desvio forte e claro, regras e modelo concordam. As divergências aparecem sempre nas
**faixas de fronteira** (custo/km entre 10 % e 20 %) e quando o problema é de **uma só categoria** (consumo, pedágio).
As regras são mais explicáveis e cobrem 2 critérios; o modelo mostra *quais indicadores operacionais* acompanham o rótulo
(manutenção e consumo) e serve de base para a Sprint 3, mas com 5 ineficientes no teste ele ainda **não é evidência
estatística** de bom desempenho.

---

## 14. O que é funcional e o que é simulado

| Componente | Estado |
|---|---|
| Leitura de CSV, TXT e JSON; normalização; exportação CSV/JSON | **Funcional** |
| Verificações de qualidade, quarentena, relatório e rastreabilidade (SHA-256) | **Funcional** |
| Base integrada, indicadores, benchmark, gap, correlação | **Funcional** |
| Diagnóstico por regras; árvore de decisão; MLP; comparação | **Funcional** |
| Código do ESP32 e circuito no Wokwi (leituras, alertas, LED, buzzer) | **Funcional** (simulador) |
| Todos os **dados** (frota, custos, telemetria histórica) | **Simulados** |
| Telemetria de 6 meses | **Simulada por script** no formato/regras do sketch |
| Estimativa de economia em R$ e recomendações | **Não implementado** — Sprint 3 |

---

## 15. Limitações e cuidados na leitura dos resultados

- **Dados simulados:** os números ilustram o método, não representam nenhuma frota real. As ineficiências foram
  injetadas com efeitos claros; dados reais terão mais ruído e casos ambíguos.
- **Frota pequena** (10 veículos por grupo, 30 no total): quartis e medianas são sensíveis a poucos veículos. A mediana
  do grupo inclui o próprio veículo avaliado (alternativa para a Sprint 3: referência "leave-one-out").
- **Modelo:** só 5 meses ineficientes no teste; 1 erro a mais ou a menos muda a acurácia em ~2 pontos. A referência de
  cada grupo (mediana) usada nos atributos foi calculada com todos os veículos — é uma tabela de referência, não algo
  aprendido, mas é um detalhe a refinar. O rótulo é uma regra de custo, então o modelo aprende a reproduzir um critério
  e não uma "verdade" externa.
- **km vem dos abastecimentos** (km desde o abastecimento anterior); descartar um abastecimento remove também seus km.
- Limites de telemetria e de qualidade são **premissas do projeto**, não normas oficiais.

---

## 16. Próximos passos (Sprint 3) e Kanban

- Estimativa de economia em R$ (fechar parte do gap por categoria) e **motor de recomendações** por causa-raiz
  (condução, manutenção, rota/pedágio).
- Recalibrar limites com mais histórico; testar referência "leave-one-out" e mais atributos de utilização.
- Integrar telemetria real do ESP32/Wokwi e, se houver tempo, extração de dados de PDFs/prints (OCR).

Kanban atualizado (entregue / pendente / responsáveis da Sprint 3): [`docs/kanban_sprint2.md`](docs/kanban_sprint2.md)
— espelhar no Trello e colocar o link no topo deste README.

---

## 🧠 Decisões Técnicas

- **Python + pandas** para ingestão, normalização e integração: reprodutível, simples de auditar e adequado ao volume do desafio.
- **Benchmark pela mediana do grupo** (porte + perfil de uso): resistente a outliers, ao contrário da média.
- **Diagnóstico por regras com limites justificados** (gap de custo/km ≥10% atenção, ≥20% ineficiente): explicável para o gestor.
- **Árvore de decisão (profundidade 3)** como modelo introdutório: interpretável e comparável com as regras; MLP opcional.
- **Divisão treino/teste por veículo**, para que um mesmo veículo não apareça nos dois conjuntos e infle a métrica.
- **ESP32 no Wokwi**: 4 potenciômetros simulam os sensores, LED e buzzer sinalizam alertas, e a saída CSV no Monitor Serial segue o mesmo formato da telemetria simulada em Python.

## 📋 Licença

[TEMPLATE - FIAP PORTFÓLIO AI](https://github.com/fiap-tutoria/FIAP-PORTFOLIO-AI) por [FIAP](https://fiap.com.br/) é licenciado em [Attribution 4.0 International](http://creativecommons.org/licenses/by/4.0/?ref=chooser-v1).
