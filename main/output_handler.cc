#include "output_handler.h"
#include "tensorflow/lite/micro/micro_log.h"

static const char* const kLabels[] = {
    "FRIO",
    "CONFORTAVEL",
    "QUENTE",
    "ABAFADO",
};

void HandleOutput(float temp_c, float humidity_pct, int predicted_class) {
  MicroPrintf("Temp: %.1f C  Umid: %.0f%%  ->  %s",
              static_cast<double>(temp_c),
              static_cast<double>(humidity_pct),
              kLabels[predicted_class]);
}
