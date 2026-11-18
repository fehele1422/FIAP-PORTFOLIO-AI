"""Configuração central do projeto (caminhos, constantes e limites).

Todos os limites usados no diagnóstico ficam aqui para que possam ser
justificados, auditados e ajustados em um único lugar.
"""
from pathlib import Path

# --------------------------------------------------------------------------
# Caminhos
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_SIMULACAO = ROOT / "data" / "simulacao"
OUTPUTS = ROOT / "outputs"
FIGURAS = OUTPUTS / "figuras"
DOCS = ROOT / "docs"

# Arquivos de entrada (dados brutos, nunca alterados pelo pipeline)
ARQ_FROTA = DATA_RAW / "frota_cadastro.csv"
ARQ_COMBUSTIVEL = DATA_RAW / "custos_combustivel.csv"
ARQ_MANUTENCAO = DATA_RAW / "custos_manutencao.txt"
ARQ_OUTROS_JSON = DATA_RAW / "custos_pedagio_multas_impostos_outros.json"
ARQ_TELEMETRIA = DATA_RAW / "telemetria_esp32.csv"
ARQ_GABARITO = DATA_SIMULACAO / "gabarito_simulacao.json"

# --------------------------------------------------------------------------
# Parâmetros gerais
# --------------------------------------------------------------------------
RANDOM_STATE = 42
PERIODO_INICIO = "2026-05-01"
PERIODO_FIM = "2026-10-31"

CATEGORIAS = ["combustivel", "manutencao", "pedagio", "multas", "impostos", "outros"]

# Sinônimos de categoria encontrados nas fontes -> categoria padrão
MAPA_CATEGORIAS = {
    "combustivel": "combustivel",
    "abastecimento": "combustivel",
    "manutencao": "manutencao",
    "manut.": "manutencao",
    "manut": "manutencao",
    "revisao": "manutencao",
    "pedagio": "pedagio",
    "tag": "pedagio",
    "multa": "multas",
    "multas": "multas",
    "imposto": "impostos",
    "impostos": "impostos",
    "ipva": "impostos",
    "licenciamento": "impostos",
    "outros": "outros",
    "lavagem": "outros",
    "estacionamento": "outros",
    "rastreador": "outros",
}

# --------------------------------------------------------------------------
# Verificações de qualidade
# --------------------------------------------------------------------------
# Faixa fisicamente plausível de consumo (km/l) por porte, usada para
# detectar abastecimentos incoerentes (ex.: km = 0 ou volume impossível).
CONSUMO_PLAUSIVEL_KML = {
    "leve": (4.0, 20.0),
    "media": (2.5, 10.0),
    "pesada": (1.2, 5.0),
}
# Um abastecimento não pode ultrapassar o tanque (com folga de 25%)
FATOR_MAX_TANQUE = 1.25
# Faixa plausível de preço por litro (R$/l). Fora dela: SINALIZA (mantém)
PRECO_LITRO_FAIXA = (3.5, 9.0)
# Valor máximo plausível de um único registro, por categoria (R$)
VALOR_MAX_REGISTRO = {
    "combustivel": 20000.0,
    "manutencao": 40000.0,
    "pedagio": 5000.0,
    "multas": 3000.0,
    "impostos": 5000.0,
    "outros": 2000.0,
}
# Telemetria: faixas físicas válidas dos sensores
TELEMETRIA_FAIXAS = {
    "velocidade_kmh": (0.0, 200.0),
    "rpm": (0.0, 6000.0),
    "temp_motor_c": (-20.0, 160.0),
    "nivel_combustivel_pct": (0.0, 100.0),
}

# --------------------------------------------------------------------------
# Limites de anomalia de telemetria (os MESMOS usados no código do ESP32)
# --------------------------------------------------------------------------
LIMITES_TELEMETRIA = {
    #           rpm_max  temp_max  vel_max  comb_min
    "leve":   {"rpm_max": 3000.0, "temp_max": 105.0, "vel_max": 80.0, "comb_min": 10.0},
    "media":  {"rpm_max": 2300.0, "temp_max": 105.0, "vel_max": 90.0, "comb_min": 10.0},
    "pesada": {"rpm_max": 1900.0, "temp_max": 105.0, "vel_max": 90.0, "comb_min": 10.0},
}

# --------------------------------------------------------------------------
# Diagnóstico por regras de negócio (gap em % contra a mediana do grupo)
# --------------------------------------------------------------------------
# Custo por km: quanto acima da referência do grupo
LIM_ATENCAO_CUSTO = 10.0
LIM_INEFICIENTE_CUSTO = 20.0
# Consumo: quanto MAIS combustível por km o veículo gasta vs. o grupo
LIM_ATENCAO_CONSUMO = 15.0
LIM_INEFICIENTE_CONSUMO = 25.0

# --------------------------------------------------------------------------
# Modelo supervisionado introdutório
# --------------------------------------------------------------------------
# Um mês de um veículo é rotulado "ineficiente" quando o custo/km do mês
# supera a referência do grupo em pelo menos este percentual (mesmo limite
# do nível "ineficiente" do critério de custo das regras).
LIM_ROTULO_MENSAL = LIM_INEFICIENTE_CUSTO
TAMANHO_TESTE = 0.30
ARVORE_PROFUNDIDADE = 3
