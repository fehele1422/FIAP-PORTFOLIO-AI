/*
  Challenge Sem Parar - Sprint 2
  Telemetria simulada de um veículo de frota (ESP32 no Wokwi)

  Quatro potenciômetros representam os sensores do veículo:
    GPIO34 -> temperatura do motor (60 a 130 °C)
    GPIO35 -> rotação do motor (600 a 4000 rpm)
    GPIO32 -> velocidade (0 a 120 km/h)
    GPIO33 -> nível de combustível (0 a 100 %)
  Saídas de alerta: LED vermelho (GPIO26) e buzzer (GPIO27).

  A cada INTERVALO_MS o ESP32 imprime UMA linha CSV no Monitor Serial:
    veiculo_id,tempo_ms,velocidade_kmh,rpm,temp_motor_c,nivel_combustivel_pct,alerta

  Os limites de alerta por porte são OS MESMOS de src/config.py
  (LIMITES_TELEMETRIA), para que a telemetria simulada em Python e a do
  ESP32 sigam a mesma regra.

  Para trocar o veículo simulado: altere VEICULO_ID e PERFIL.
*/

#include <Arduino.h>

// ---------------- Identificação do veículo ----------------
const char* VEICULO_ID = "VEI-021";
// PERFIL: 0 = leve urbana | 1 = média mista | 2 = pesada rodoviária
#define PERFIL 2

// ---------------- Pinos ----------------
const int PIN_TEMP   = 34;
const int PIN_RPM    = 35;
const int PIN_VEL    = 32;
const int PIN_COMB   = 33;
const int PIN_LED    = 26;
const int PIN_BUZZER = 27;

// ---------------- Intervalo entre leituras ----------------
const unsigned long INTERVALO_MS = 2000;

// ---------------- Limites por perfil ----------------
struct Limites {
  float rpmMax;
  float tempMax;
  float velMax;
  float combMin;
};

const Limites LIMITES[3] = {
  {3000.0, 105.0, 80.0, 10.0},  // leve urbana
  {2300.0, 105.0, 90.0, 10.0},  // média mista
  {1900.0, 105.0, 90.0, 10.0}   // pesada rodoviária
};

unsigned long ultimaLeitura = 0;

// Mapeia o valor lido do ADC (0..4095) para uma faixa em ponto flutuante
float mapf(int x, int inMin, int inMax, float outMin, float outMax) {
  return outMin + (outMax - outMin) * (float)(x - inMin) / (float)(inMax - inMin);
}

// Bipe de ~150 ms em onda quadrada de 1 kHz (funciona sem depender da versão do core)
void bipe(unsigned int ms) {
  unsigned long t0 = millis();
  while (millis() - t0 < ms) {
    digitalWrite(PIN_BUZZER, HIGH);
    delayMicroseconds(500);
    digitalWrite(PIN_BUZZER, LOW);
    delayMicroseconds(500);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  digitalWrite(PIN_BUZZER, LOW);

  Serial.println("# Sem Parar - telemetria simulada (Sprint 2)");
  Serial.println("veiculo_id,tempo_ms,velocidade_kmh,rpm,temp_motor_c,nivel_combustivel_pct,alerta");
}

void loop() {
  unsigned long agora = millis();
  if (agora - ultimaLeitura < INTERVALO_MS) {
    return;
  }
  ultimaLeitura = agora;

  // --- Leitura dos sensores (potenciômetros) ---
  float temp = mapf(analogRead(PIN_TEMP), 0, 4095, 60.0, 130.0);
  float rpm  = mapf(analogRead(PIN_RPM),  0, 4095, 600.0, 4000.0);
  float vel  = mapf(analogRead(PIN_VEL),  0, 4095, 0.0, 120.0);
  float comb = mapf(analogRead(PIN_COMB), 0, 4095, 0.0, 100.0);

  // --- Detecção de anomalias (estruturas condicionais) ---
  const Limites& lim = LIMITES[PERFIL];
  String alerta = "";
  if (temp > lim.tempMax) alerta += "TEMP_ALTA|";
  if (rpm  > lim.rpmMax)  alerta += "RPM_ALTO|";
  if (vel  > lim.velMax)  alerta += "VEL_ALTA|";
  if (comb < lim.combMin) alerta += "COMB_BAIXO|";

  bool anomalia = alerta.length() > 0;
  if (anomalia) {
    alerta.remove(alerta.length() - 1);  // tira o "|" final
  } else {
    alerta = "OK";
  }

  // --- Sinalização física ---
  digitalWrite(PIN_LED, anomalia ? HIGH : LOW);
  if (anomalia) bipe(150);

  // --- Saída no Monitor Serial (linha CSV) ---
  Serial.print(VEICULO_ID);       Serial.print(",");
  Serial.print(agora);            Serial.print(",");
  Serial.print(vel, 1);           Serial.print(",");
  Serial.print((int)rpm);         Serial.print(",");
  Serial.print(temp, 1);          Serial.print(",");
  Serial.print(comb, 1);          Serial.print(",");
  Serial.println(alerta);

  if (anomalia) {
    Serial.print("# ALERTA em ");
    Serial.print(VEICULO_ID);
    Serial.print(": ");
    Serial.println(alerta);
  }
}
