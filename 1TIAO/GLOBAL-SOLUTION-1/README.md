# FIAP - Faculdade de Informática e Administração Paulista

<p align="center">
<a href="https://www.fiap.com.br/">
  <img src="../../assets/logo-fiap.png" 
       alt="FIAP - Faculdade de Informática e Administração Paulista" 
       width="40%">
</a>
</p>

<br>

# AquaAlerta – detecção de vazamentos e desperdício de água em residências

## Grupo
Fernanda Letícia da Silva, João Victor Veneno, Deniel Reinaldo Barbosa e Bernardo Akin Chiusoli Mendes

## 👨‍🎓 Integrantes: 
- <a href="https://www.linkedin.com/in/fernanda-leticia-silva">Fernanda Letícia da Silva – RM 576269</a>
- João Victor Veneno – RM 574509
- Deniel Reinaldo Barbosa – RM 574459
- Bernardo Akin Chiusoli Mendes – RM 576239

## 👩‍🏫 Professores:

### Tutor(a)
- <a href="https://github.com/fiap-tutoria">Tutoria FIAP</a>
  
### Coordenador(a)
- <a href="https://www.linkedin.com/in/andregodoichiovato/">André Godoi Chiovato</a>

## 📜 Descrição

**Problema.** Vazamentos ocultos (descarga com defeito, cano trincado, boia de caixa d'água) costumam passar despercebidos até a conta chegar. Famílias de baixa renda são as mais afetadas: pagam pela água perdida e muitas vezes não sabem ler o hidrômetro. Segundo o SNIS (2016), o brasileiro consome em média ~154 L/hab/dia (Sudeste ~180), contra 110 L/hab/dia recomendados pela ONU.

**Público beneficiado.** Moradores de residências e condomínios populares, associações de bairro e a companhia de saneamento, que pode priorizar visitas técnicas.

**Solução.** O AquaAlerta lê registros diários de hidrômetros, trata os dados, calcula indicadores (consumo per capita, % de consumo na madrugada, desvio em relação ao padrão da própria casa) e usa uma **Árvore de Decisão** para sinalizar dias com padrão de vazamento. A ideia central: entre 0h e 5h quase ninguém usa água; consumo constante nesse horário é forte indício de vazamento. Os dados e alertas ficam em um **banco SQLite**, consultável por SQL, e o morador pode consultar sua casa em um menu simples.

**Disciplinas integradas.** Python (funções, decisão, repetição, leitura de CSV), estatística (média, desvio, quartis, z-score), Pandas/Matplotlib, Machine Learning (classificação com scikit-learn, comparação com regra simples) e banco de dados (SQLite).

**ODS.** ODS 6 (Água potável e saneamento, meta 6.4 – eficiência no uso da água), ODS 11 (Cidades sustentáveis) e ODS 12 (Consumo responsável).

**Resultados (base simulada, 12 casas de teste nunca vistas pelo modelo):** recall 0,97 e F1 0,92 da árvore, contra recall 0,72 e F1 0,84 da regra fixa. Saída completa em `docs/saida_execucao.txt`.

> ⚠️ **Os dados são SIMULADOS** (gerados por `src/gerar_dados.py`, semente fixa), calibrados com referências públicas do SNIS e da ONU. Os resultados demonstram o funcionamento da POC, não o desempenho em campo.

## 📁 Estrutura de pastas 

* **`data/`** `consumo_agua_simulado.csv` (3.600 leituras: 40 casas × 90 dias) e `aquaalerta.db` (banco SQLite gerado pelo programa).
* **`docs/`** Gráficos gerados, saída da execução e dos testes, e o PDF de entrega.
* **`src/`**
  * `gerar_dados.py` – gera a base simulada com vazamentos injetados;
  * `analise.py` – limpeza, variáveis, estatística, faixas de consumo e gráficos;
  * `modelo.py` – treino/teste por residência, Árvore de Decisão e métricas;
  * `banco.py` – criação do banco SQLite, importação e consultas SQL;
  * `main.py` – pipeline completo e menu de consulta por residência;
  * `test_aquaalerta.py` – 7 testes automatizados (unittest).
* **`README.md`** Este arquivo.

## 📎 Links e Observações

### 🔗 Links do Projeto

* **[Vídeo demonstrativo no YouTube (não listado)](https://youtu.be/I_N1ipPhiDk)** – demonstração da solução em até 5 minutos.

### 🧠 Decisões Técnicas

> **Árvore de Decisão (profundidade 3):** modelo interpretável — dá para explicar ao morador *por que* houve alerta — e suficiente para poucas variáveis.
> **Divisão treino/teste por residência:** o modelo é avaliado em casas que nunca viu, evitando métricas otimistas.
> **Regra simples como linha de base:** mostra o ganho real do ML (recall de 0,72 → 0,97).
> **SQLite:** banco sem servidor, embutido no Python, adequado a uma POC.
> **Sensores/ESP32:** não usados nesta POC; a evolução natural é um sensor de vazão (ex.: YF-S201) com ESP32 enviando as leituras ao mesmo banco.

### 📢 Observações Gerais

* **Participação na Competição:** [ ] Sim, aceitamos participar / [x] Não vamos participar.
* Limitações: base simulada; leitura diária com faixa da madrugada separada exige hidrômetro inteligente ou sensor; o modelo gera alguns falsos positivos em dias de uso noturno legítimo.

## 🔧 Como executar o código

Pré-requisitos: Python 3.10+.

```bash
pip install -r requirements.txt
python src/gerar_dados.py          # gera data/consumo_agua_simulado.csv
python src/main.py                 # pipeline: estatística, modelo, banco e gráficos
python src/main.py --consultar     # menu de consulta por residência
python -m unittest discover src -v # testes
```

---

## 📋 Licença

<img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/cc.svg?ref=chooser-v1"><img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/by.svg?ref=chooser-v1"><p xmlns:cc="http://creativecommons.org/ns#" xmlns:dct="http://purl.org/dc/terms/"><a property="dct:title" rel="cc:attributionURL" href="https://github.com/fiap-tutoria/FIAP-PORTFOLIO-AI">TEMPLATE - FIAP PORTFÓLIO AI</a> por <a rel="cc:attributionURL dct:creator" property="cc:attributionName" href="https://fiap.com.br">FIAP</a> está licenciado sobre <a href="http://creativecommons.org/licenses/by/4.0/?ref=chooser-v1" target="_blank" rel="license noopener noreferrer" style="display:inline-block;">Attribution 4.0 International</a>.</p>
