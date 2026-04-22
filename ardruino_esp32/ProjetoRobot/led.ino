int ledPin;

void iniciarLed(int pino) {
  ledPin = pino;
  pinMode(ledPin, OUTPUT);
  
}

void piscarLed(unsigned long intervalo) {
  static unsigned long tempoAnterior = 0;
  static bool estadoLed = false;

  unsigned long tempoAtual = millis();

  if (tempoAtual - tempoAnterior >= intervalo) {
    tempoAnterior = tempoAtual;
    estadoLed = !estadoLed;
    digitalWrite(ledPin, estadoLed);
  }
}