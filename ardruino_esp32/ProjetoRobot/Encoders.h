#pragma once

#include <Arduino.h>
#include "driver/pcnt.h"

void iniciarEncoders();
void zerarEncoders();
float getDistanciaEsq();
float getDistanciaDir();
float getDistanciaMedia();