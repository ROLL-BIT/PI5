#include "Encoders.h"

#define ENCODER1_GPIO 34
#define ENCODER2_GPIO 35
#define CM_POR_PULSO (15.0 / 180.0)

static void configurarPCNT(pcnt_unit_t unidade, int gpio) {

  // 🔹 Garante que o pino está configurado corretamente
  pinMode(gpio, INPUT);

  pcnt_config_t config = {};
  config.pulse_gpio_num = gpio;
  config.ctrl_gpio_num = PCNT_PIN_NOT_USED;
  config.channel = PCNT_CHANNEL_0;
  config.unit = unidade;

  // Conta apenas borda de subida
  config.pos_mode = PCNT_COUNT_INC;
  config.neg_mode = PCNT_COUNT_DIS;

  config.lctrl_mode = PCNT_MODE_KEEP;
  config.hctrl_mode = PCNT_MODE_KEEP;

  config.counter_h_lim = 32767;
  config.counter_l_lim = -32768;

  pcnt_unit_config(&config);

  // 🔥 ATIVA FILTRO ANTI-RUIDO (ESSENCIAL COM MOTOR)
  // Ignora pulsos muito rápidos (ruído elétrico)
  pcnt_set_filter_value(unidade, 500);  
  pcnt_filter_enable(unidade);

  // Inicializa contador corretamente
  pcnt_counter_pause(unidade);
  pcnt_counter_clear(unidade);
  pcnt_counter_resume(unidade);
}

void iniciarEncoders() {
  configurarPCNT(PCNT_UNIT_0, ENCODER1_GPIO);
  configurarPCNT(PCNT_UNIT_1, ENCODER2_GPIO);
}

void zerarEncoders() {
  pcnt_counter_pause(PCNT_UNIT_0);
  pcnt_counter_pause(PCNT_UNIT_1);

  pcnt_counter_clear(PCNT_UNIT_0);
  pcnt_counter_clear(PCNT_UNIT_1);

  pcnt_counter_resume(PCNT_UNIT_0);
  pcnt_counter_resume(PCNT_UNIT_1);
}

float getDistanciaEsq() {
  int16_t pulsos;
  pcnt_get_counter_value(PCNT_UNIT_0, &pulsos);
  return pulsos * CM_POR_PULSO;
}

float getDistanciaDir() {
  int16_t pulsos;
  pcnt_get_counter_value(PCNT_UNIT_1, &pulsos);
  return pulsos * CM_POR_PULSO;
}

float getDistanciaMedia() {
  return (getDistanciaEsq() + getDistanciaDir()) / 2.0;
}