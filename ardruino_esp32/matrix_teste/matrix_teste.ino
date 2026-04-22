#include <MD_MAX72xx.h>

// --- CONFIGURAÇÃO DE HARDWARE ---
#define HARDWARE_TYPE MD_MAX72XX::GENERIC_HW
#define MAX_DEVICES 4

#define DATA_PIN 27 // Laranja
#define CLK_PIN 12  // Verde
#define CS_PIN 14   // Amarelo

MD_MAX72XX mx = MD_MAX72XX(HARDWARE_TYPE, DATA_PIN, CLK_PIN, CS_PIN, MAX_DEVICES);

void setup() {
  mx.begin();
  mx.control(MD_MAX72XX::INTENSITY, 1); // Brilho suave
  mx.clear();
}

// ==============================================================================
// FUNÇÃO DE MAPEAMENTO 16x16 (Transforma coordenadas X,Y em sinal para as 4 matrizes)
// ==============================================================================
void drawPixel(int x, int y, bool state) {
  if (x < 0 || x > 15 || y < 0 || y > 15) return;

  int matriz = 0;
  // Define em qual das 4 matrizes o ponto está (Layout em Z)
  if (y < 8) {
    matriz = (x < 8) ? 0 : 1;
  } else {
    matriz = (x < 8) ? 2 : 3;
  }

  // Ajusta para as coordenadas locais (0-7) de cada módulo
  int localX = x % 8;
  int localY = y % 8;

  // MD_MAX72XX usa índice invertido (3-matriz) para cascata GENERIC_HW
  int dispositivo_fisico = 3 - matriz;
  int coluna_global = (dispositivo_fisico * 8) + localX;

  mx.setPoint(localY, coluna_global, state);
}

// ==============================================================================
// ANIMAÇÃO: CÍRCULOS CONCÊNTRICOS (EXPANSÃO E CONTRAÇÃO)
// ==============================================================================
void animacaoPulso() {
  // Crescer
  for (int raio = 1; raio < 9; raio++) {
    mx.clear();
    desenharQuadrado(8 - raio, 8 - raio, raio * 2);
    delay(70);
  }
  // Diminuir
  for (int raio = 8; raio > 0; raio--) {
    mx.clear();
    desenharQuadrado(8 - raio, 8 - raio, raio * 2);
    delay(70);
  }
}

void desenharQuadrado(int x, int y, int tam) {
  for (int i = 0; i < tam; i++) {
    drawPixel(x + i, y, true);          // Topo
    drawPixel(x + i, y + tam - 1, true); // Fundo
    drawPixel(x, y + i, true);          // Esquerda
    drawPixel(x + tam - 1, y + i, true); // Direita
  }
}

// ==============================================================================
// ANIMAÇÃO: VARREDURA DE RADAR (SCANNER)
// ==============================================================================
void animacaoScanner() {
  for (int x = 0; x < 16; x++) {
    mx.clear();
    for (int y = 0; y < 16; y++) {
      drawPixel(x, y, true);
      if (x > 0) drawPixel(x - 1, y, true); // Rastro de luz
    }
    delay(40);
  }
  for (int x = 15; x >= 0; x--) {
    mx.clear();
    for (int y = 0; y < 16; y++) {
      drawPixel(x, y, true);
      if (x < 15) drawPixel(x + 1, y, true);
    }
    delay(40);
  }
}

void loop() {
  // Executa ciclos das duas animações
  for (int i = 0; i < 3; i++) animacaoPulso();
  delay(500);
  for (int i = 0; i < 2; i++) animacaoScanner();
  mx.clear();
  delay(1000);
}