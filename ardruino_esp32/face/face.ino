#include <MD_MAX72xx.h>

#define HARDWARE_TYPE MD_MAX72XX::GENERIC_HW
#define MAX_DEVICES 4

// Pinos da sua montagem
#define DATA_PIN 27 
#define CLK_PIN 12  
#define CS_PIN 14   

MD_MAX72XX mx = MD_MAX72XX(HARDWARE_TYPE, DATA_PIN, CLK_PIN, CS_PIN, MAX_DEVICES);

byte buffer_recebido[32]; 
unsigned long tempo_ultima_msg = 0;
bool modo_erro = true; 

void setup() {
  Serial.begin(115200); 
  mx.begin();
  mx.control(MD_MAX72XX::INTENSITY, 2); // Brilho seguro
  mx.clear();
  
  // Mostra o erro imediatamente até o Python se ligar
  desenharIconeErro();
  atualizarMatriz();
}

// =========================================================================
// FUNÇÃO AUXILIAR: Desenha pixels num ecrã virtual 16x16
// =========================================================================
void setPixelBuffer(int x, int y, bool estado) {
  if(x < 0 || x > 15 || y < 0 || y > 15) return;
  
  if(y < 8) {
    if(estado) buffer_recebido[x] |= (1 << y);
    else buffer_recebido[x] &= ~(1 << y);
  } else {
    if(estado) buffer_recebido[x + 16] |= (1 << (y - 8));
    else buffer_recebido[x + 16] &= ~(1 << (y - 8));
  }
}

// =========================================================================
// O DESENHO DE EMERGÊNCIA (O "X" gigante com bordas)
// =========================================================================
void desenharIconeErro() {
  for(int i=0; i<32; i++) buffer_recebido[i] = 0;
  
  for(int i=0; i<16; i++) {
    setPixelBuffer(i, i, true);         
    setPixelBuffer(i, 15 - i, true);    
  }
  
  for(int i=0; i<16; i++) {
    setPixelBuffer(i, 0, true);   
    setPixelBuffer(i, 15, true);  
    setPixelBuffer(0, i, true);   
    setPixelBuffer(15, i, true);  
  }
}

// =========================================================================
// O MAPEADOR FÍSICO (Distribui e Corrige o Espelhamento do Hardware)
// =========================================================================
void atualizarMatriz() {
  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::OFF); 
  
  for(int c = 0; c < 8; c++) {
    // A MÁGICA ESTÁ AQUI: (7 - c) inverte a coluna para desdobrar a imagem!
    int col_fisica = 7 - c; 

    mx.setColumn(1, col_fisica, buffer_recebido[c]);       // Topo-Esquerdo
    mx.setColumn(3, col_fisica, buffer_recebido[c + 8]);   // Topo-Direito
    mx.setColumn(0, col_fisica, buffer_recebido[c + 16]);  // Fundo-Esquerdo
    mx.setColumn(2, col_fisica, buffer_recebido[c + 24]);  // Fundo-Direito
  }
  
  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::ON); 
}

// =========================================================================
// LOOP PRINCIPAL E WATCHDOG
// =========================================================================
void loop() {
  if (Serial.available() >= 32) {
    Serial.readBytes(buffer_recebido, 32);
    tempo_ultima_msg = millis(); 
    modo_erro = false;
    atualizarMatriz();
  }

  if (!modo_erro && (millis() - tempo_ultima_msg > 2000)) {
    modo_erro = true;
    desenharIconeErro();
    atualizarMatriz();
  }
}