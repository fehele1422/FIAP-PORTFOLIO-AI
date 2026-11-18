# ESP32 simulado (Wokwi) — telemetria e detecção de anomalias

Arquivos desta pasta:

| Arquivo | Para que serve |
|---|---|
| `sketch.ino` | Código do ESP32: lê 4 sensores, detecta anomalias com `if` e imprime CSV no Monitor Serial |
| `diagram.json` | Circuito do Wokwi (ESP32 + 4 potenciômetros + LED + resistor + buzzer) |
| `evidencias/` | Prints e saída do Monitor Serial (ver "O que o grupo precisa anexar") |

**Link do projeto no Wokwi:** `https://wokwi.com/projects/481057872499118081`

## Como executar no Wokwi

1. Acesse <https://wokwi.com> → *New Project* → **ESP32**.
2. Substitua o conteúdo de `sketch.ino` pelo arquivo desta pasta.
3. Abra a aba `diagram.json` e substitua pelo conteúdo do arquivo desta pasta.
4. Clique em ▶ *Start simulation* e abra o **Monitor Serial**.
5. Gire os potenciômetros para gerar leituras normais e anormais (por exemplo, temperatura acima de 105 °C).
6. Clique em *Save* e copie o link para o README principal.

> O `diagram.json` foi escrito à mão seguindo o formato do Wokwi. Se alguma ligação aparecer solta ao abrir, basta
> religar o fio no editor visual — a tabela abaixo é a referência.

## Ligações

| Componente | Pino do ESP32 | Variável medida |
|---|---|---|
| Potenciômetro 1 (SIG) | GPIO34 | temperatura do motor (60–130 °C) |
| Potenciômetro 2 (SIG) | GPIO35 | rotação (600–4000 rpm) |
| Potenciômetro 3 (SIG) | GPIO32 | velocidade (0–120 km/h) |
| Potenciômetro 4 (SIG) | GPIO33 | nível de combustível (0–100 %) |
| LED vermelho (via resistor 220 Ω) | GPIO26 | acende quando há anomalia |
| Buzzer | GPIO27 | bipa quando há anomalia |

Todos os potenciômetros usam 3V3 e GND; o LED e o buzzer retornam ao GND.

## Limites de anomalia (iguais aos de `src/config.py`)

| Perfil (`PERFIL`) | RPM máx. | Temp. máx. | Velocidade máx. | Combustível mín. |
|---|---|---|---|---|
| 0 — leve urbana | 3000 | 105 °C | 80 km/h | 10 % |
| 1 — média mista | 2300 | 105 °C | 90 km/h | 10 % |
| 2 — pesada rodoviária | 1900 | 105 °C | 90 km/h | 10 % |

Alertas emitidos: `TEMP_ALTA`, `RPM_ALTO`, `VEL_ALTA`, `COMB_BAIXO` (combinados com `|`) ou `OK`.

## Formato da saída (Monitor Serial)

```
# Sem Parar - telemetria simulada (Sprint 2)
veiculo_id,tempo_ms,velocidade_kmh,rpm,temp_motor_c,nivel_combustivel_pct,alerta
VEI-021,2000,72.4,1650,91.2,58.0,OK
VEI-021,4000,75.0,2120,108.5,57.9,TEMP_ALTA|RPM_ALTO
# ALERTA em VEI-021: TEMP_ALTA|RPM_ALTO
```

(Exemplo ilustrativo do formato — os valores reais dependem da posição dos potenciômetros.)

## Do Monitor Serial ao pipeline

O CSV usado no diagnóstico (`data/raw/telemetria_esp32.csv`) tem 60 leituras por veículo por mês e foi **gerado por
`src/generate_data.py`**, que reproduz exatamente o formato e as regras de alerta deste sketch (o simulador Wokwi
não gera meses de histórico). Para incluir uma captura real do Wokwi:

1. Copie a saída do Monitor Serial para `esp32/evidencias/serial_monitor.txt`.
2. Converta para o formato do pipeline (acrescenta `data_hora` a partir de uma data-base):

```python
# a partir da raiz do repositório
import sys; sys.path.insert(0, "src")
from telemetry import converter_serial_wokwi
converter_serial_wokwi("esp32/evidencias/serial_monitor.txt", "2026-11-18 08:00:00",
                       "data/raw/telemetria_wokwi_captura.csv")
```

## O que o grupo precisa anexar em `evidencias/`

- [ ] Print do circuito montado no Wokwi (imagem do circuito)
- [ ] Print do Monitor Serial com leituras `OK`
- [ ] Print do Monitor Serial com pelo menos um alerta e do LED aceso
- [ ] Texto copiado do Monitor Serial (`serial_monitor.txt`)
