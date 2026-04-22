#include <ESP32Servo.h>

// Definições de hardware e variáveis globais
#define PIN_ESC1 12
#define PIN_ESC2 13
#define RPM_MAX 165.0

Servo esc1;
Servo esc2;
float rpm1 = 0;
float rpm2 = 0;
unsigned long tempoArmamento = 0;
bool escArmado = false;

void iniciarESCSerial() {
  esc1.setPeriodHertz(50);
  esc2.setPeriodHertz(50);
  esc1.attach(PIN_ESC1, 1000, 2000);
  esc2.attach(PIN_ESC2, 1000, 2000);
  esc1.writeMicroseconds(1500);
  esc2.writeMicroseconds(1500);
  tempoArmamento = millis();
}

void atualizarESCSerial() {
  // Sistema de armamento seguro (5 segundos)
  if (!escArmado) {
    if (millis() - tempoArmamento >= 5000) {
      escArmado = true;
      Serial.println("ESCs prontos! Digite os valores de RPM.");
    }
    return;
  }

   //-200 -200 PARA FRENTE
   //200 200 PARA ATRAS


  // Só altera a velocidade se você enviar algo no Serial
  if (Serial.available() > 0) {
    float leitura1 = Serial.parseFloat();
    float leitura2 = Serial.parseFloat();
    
    // Limpa o buffer para evitar leituras fantasmas ou o motor parar
    while(Serial.available() > 0) Serial.read();

    rpm1 = leitura1;
    rpm2 = leitura2;

    // Cálculo do sinal PWM (1000 a 2000ms)
    int pwm1 = constrain(1500 + (rpm1 / RPM_MAX) * 500, 1000, 2000);
    int pwm2 = constrain(1500 + (rpm2 / RPM_MAX) * 500, 1000, 2000);

    esc1.writeMicroseconds(pwm1);
    esc2.writeMicroseconds(pwm2);

    Serial.print("M1: "); Serial.print(rpm1);
    Serial.print(" | M2: "); Serial.println(rpm2);
  }
}