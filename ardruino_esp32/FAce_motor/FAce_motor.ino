#include <MD_MAX72xx.h>

// --- CONFIGURAÇÃO DA MATRIZ ---
#define HARDWARE_TYPE MD_MAX72XX::GENERIC_HW
#define MAX_DEVICES 4
#define DATA_PIN 27 
#define CLK_PIN 12  
#define CS_PIN 14   
MD_MAX72XX mx = MD_MAX72XX(HARDWARE_TYPE, DATA_PIN, CLK_PIN, CS_PIN, MAX_DEVICES);

// --- CONFIGURAÇÃO DOS MOTORES (DRV8833) ---
#define IN1 32 // Marrom (Motor Direito)
#define IN2 33 // Preto (Motor Direito)
#define IN3 25 // Branco (Motor Esquerdo)
#define IN4 26 // Cinza (Motor Esquerdo)

// --- VARIÁVEIS DO SISTEMA ---
byte buffer_recebido[36]; // 32 bytes matriz + 4 bytes motores
unsigned long tempo_ultima_msg = 0;
bool modo_erro = true; 

// --- VARIÁVEIS DE ACELERAÇÃO (TURBO ATIVADO) ---
float vel_atual_L = 0;
float vel_atual_R = 0;
int vel_alvo_L = 0;
int vel_alvo_R = 0;
unsigned long tempo_rampa = 0;
// PASSO AUMENTADO PARA 15.0 (Arranque rápido e com torque)
const float PASSO_ACELERACAO = 10.0; 

void setup() {
  Serial.begin(115200); 
  
  // Inicia Pinos dos Motores
  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);
  digitalWrite(IN1, LOW); digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW); digitalWrite(IN4, LOW);

  // Inicia Matriz
  mx.begin();
  mx.control(MD_MAX72XX::INTENSITY, 2); 
  mx.clear();
  
  desenharIconeErro();
  atualizarMatriz();
}

// =========================================================================
// MOTOR DE RAMPA (Suavidade + Força)
// =========================================================================
void processarMotores() {
  if (millis() - tempo_rampa > 10) { 
    tempo_rampa = millis();

    // Rampa Esquerda
    if (vel_atual_L < vel_alvo_L) {
      vel_atual_L += PASSO_ACELERACAO;
      if (vel_atual_L > vel_alvo_L) vel_atual_L = vel_alvo_L;
    } else if (vel_atual_L > vel_alvo_L) {
      vel_atual_L -= PASSO_ACELERACAO;
      if (vel_atual_L < vel_alvo_L) vel_atual_L = vel_alvo_L;
    }

    // Rampa Direita
    if (vel_atual_R < vel_alvo_R) {
      vel_atual_R += PASSO_ACELERACAO;
      if (vel_atual_R > vel_alvo_R) vel_atual_R = vel_alvo_R;
    } else if (vel_atual_R > vel_alvo_R) {
      vel_atual_R -= PASSO_ACELERACAO;
      if (vel_atual_R < vel_alvo_R) vel_atual_R = vel_alvo_R;
    }

    // Aplica Potência Esquerda
    if (vel_atual_L > 0) {
      analogWrite(IN3, (int)vel_atual_L); analogWrite(IN4, 0);
    } else if (vel_atual_L < 0) {
      analogWrite(IN3, 0); analogWrite(IN4, (int)-vel_atual_L);
    } else {
      analogWrite(IN3, 0); analogWrite(IN4, 0);
    }

    // Aplica Potência Direita
    if (vel_atual_R > 0) {
      analogWrite(IN1, (int)vel_atual_R); analogWrite(IN2, 0);
    } else if (vel_atual_R < 0) {
      analogWrite(IN1, 0); analogWrite(IN2, (int)-vel_atual_R);
    } else {
      analogWrite(IN1, 0); analogWrite(IN2, 0);
    }
  }
}

// =========================================================================
// MATRIZ E CÃO DE GUARDA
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

void desenharIconeErro() {
  for(int i=0; i<32; i++) buffer_recebido[i] = 0;
  for(int i=0; i<16; i++) { setPixelBuffer(i, i, true); setPixelBuffer(i, 15 - i, true); }
  for(int i=0; i<16; i++) { setPixelBuffer(i, 0, true); setPixelBuffer(i, 15, true); setPixelBuffer(0, i, true); setPixelBuffer(15, i, true); }
}

void atualizarMatriz() {
  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::OFF); 
  for(int c = 0; c < 8; c++) {
    int col_fisica = 7 - c; // Desdobra a imagem espelhada
    mx.setColumn(1, col_fisica, buffer_recebido[c]);      
    mx.setColumn(3, col_fisica, buffer_recebido[c + 8]);  
    mx.setColumn(0, col_fisica, buffer_recebido[c + 16]); 
    mx.setColumn(2, col_fisica, buffer_recebido[c + 24]); 
  }
  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::ON); 
}

// =========================================================================
// LOOP PRINCIPAL
// =========================================================================
void loop() {
  processarMotores(); // Sempre roda para não travar

  if (Serial.available() >= 36) {
    Serial.readBytes(buffer_recebido, 36);
    tempo_ultima_msg = millis(); 
    modo_erro = false;
    
    int dir_L = buffer_recebido[32]; int vel_L = buffer_recebido[33];
    int dir_R = buffer_recebido[34]; int vel_R = buffer_recebido[35];

    if (dir_L == 1) vel_alvo_L = vel_L;
    else if (dir_L == 0) vel_alvo_L = -vel_L;
    else vel_alvo_L = 0;

    if (dir_R == 1) vel_alvo_R = vel_R;
    else if (dir_R == 0) vel_alvo_R = -vel_R;
    else vel_alvo_R = 0;

    atualizarMatriz();
  }

  if (!modo_erro && (millis() - tempo_ultima_msg > 2000)) {
    modo_erro = true;
    vel_alvo_L = 0; vel_alvo_R = 0; // Trava o robô
    desenharIconeErro();
    atualizarMatriz();
  }
}