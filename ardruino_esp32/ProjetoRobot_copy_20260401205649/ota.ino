#include <WiFi.h>
#include <ArduinoOTA.h>

const char* ssid = "Rogerio 2.4";
const char* password = "36874980";

void iniciarOTA() {

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  Serial.print("Conectando ao WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi conectado");
  Serial.print("IP: ");
  Serial.println(WiFi.localIP());

  // ✅ AQUI é o lugar certo
  ArduinoOTA.setHostname("ESP32_ROBO");

  // 🔐 Senha OTA
  ArduinoOTA.setPassword("1234");

  ArduinoOTA.begin();

  Serial.println("OTA pronto!");
}

// chamar sempre no loop
void atualizarOTA() {
  ArduinoOTA.handle();
}