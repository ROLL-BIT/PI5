#include "driver/pcnt.h"

#define ENCODER1_GPIO 34
#define ENCODER2_GPIO 35

void configurarPCNT(pcnt_unit_t unidade, int gpio) {

  pcnt_config_t config = {};
  config.pulse_gpio_num = gpio;
  config.ctrl_gpio_num = PCNT_PIN_NOT_USED;
  config.channel = PCNT_CHANNEL_0;
  config.unit = unidade;
  config.pos_mode = PCNT_COUNT_INC;
  config.neg_mode = PCNT_COUNT_DIS;
  config.lctrl_mode = PCNT_MODE_KEEP;
  config.hctrl_mode = PCNT_MODE_KEEP;
  config.counter_h_lim = 32767;
  config.counter_l_lim = -32768;

  pcnt_unit_config(&config);

  pcnt_counter_pause(unidade);
  pcnt_counter_clear(unidade);
  pcnt_counter_resume(unidade);
}

void zerarContadores() {
  pcnt_counter_pause(PCNT_UNIT_0);
  pcnt_counter_pause(PCNT_UNIT_1);

  pcnt_counter_clear(PCNT_UNIT_0);
  pcnt_counter_clear(PCNT_UNIT_1);

  pcnt_counter_resume(PCNT_UNIT_0);
  pcnt_counter_resume(PCNT_UNIT_1);

  Serial.println("Contadores zerados!");
}

void setup() {
  Serial.begin(115200);

  configurarPCNT(PCNT_UNIT_0, ENCODER1_GPIO);
  configurarPCNT(PCNT_UNIT_1, ENCODER2_GPIO);
}

void loop() {

  // 🔹 Verifica comando serial
  if (Serial.available()) {
    char comando = Serial.read();

    if (comando == 'z') {
      zerarContadores();
    }
  }

  int16_t pulsos1 = 0;
  int16_t pulsos2 = 0;

  pcnt_get_counter_value(PCNT_UNIT_0, &pulsos1);
  pcnt_get_counter_value(PCNT_UNIT_1, &pulsos2);

  Serial.print("Encoder 1: ");
  Serial.print(pulsos1);
  Serial.print(" | Encoder 2: ");
  Serial.println(pulsos2);

  delay(200);
}