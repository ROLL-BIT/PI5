#include "Encoders.h"

// ==============================
// Controle de tempo sem delay
// ==============================
unsigned long tempoPrint = 0;
const unsigned long intervaloPrint = 200; // ms

void setup() {

  Serial.begin(115200);

  iniciarESCSerial();     // Seu módulo ESC
  iniciarEncoders();      // Inicializa PCNT

  Serial.println("Sistema iniciado.");
  Serial.println("Digite 'z' para zerar a distancia.");
  iniciarLed(2);   // ← OBRIGATÓRIO para o LED funcionar
}

void loop() {

  atualizarESCSerial();
  piscarLed(1000);

  if (Serial.available()) {
    char comando = Serial.read();

    if (comando == 'z') {
      zerarEncoders();
      Serial.println("Distancia zerada!");
    }
  }

  if (millis() - tempoPrint >= intervaloPrint) {
    tempoPrint = millis();

    float distanciaEsq = getDistanciaEsq();
    float distanciaDir = getDistanciaDir();
    float distanciaMedia = (distanciaEsq + distanciaDir) / 2.0;

    Serial.print("Esq: ");
    Serial.print(distanciaEsq, 2);
    Serial.print(" cm | Dir: ");
    Serial.print(distanciaDir, 2);
    Serial.print(" cm | Media: ");
    Serial.print(distanciaMedia, 2);
    Serial.println(" cm");
  }
}