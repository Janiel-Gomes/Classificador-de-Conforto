/* Classificador de Conforto Termico — TFLite Micro + ESP32-S3
 *
 * Sensores (simulados no Wokwi com potenciometros):
 *   Pot 1 — GPIO4 (ADC1_CH3) — Temperatura   0–50 °C
 *   Pot 2 — GPIO5 (ADC1_CH4) — Umidade Rel.  0–100 %
 *
 * Modelo: 2 entradas [temp/50, umid/100] → 4 classes INT8 softmax
 *   0=FRIO   1=CONFORTAVEL   2=QUENTE   3=ABAFADO
 */

#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/system_setup.h"
#include "tensorflow/lite/schema/schema_generated.h"

#include "esp_adc/adc_oneshot.h"

#include "main_functions.h"
#include "model.h"
#include "output_handler.h"

namespace {

const tflite::Model*      model       = nullptr;
tflite::MicroInterpreter* interpreter = nullptr;
TfLiteTensor*             input       = nullptr;
TfLiteTensor*             output      = nullptr;

constexpr int kTensorArenaSize = 4096;
alignas(16) uint8_t tensor_arena[kTensorArenaSize];

adc_oneshot_unit_handle_t adc1_handle;

constexpr adc_channel_t kTempCh = ADC_CHANNEL_3;  // GPIO4
constexpr adc_channel_t kHumCh  = ADC_CHANNEL_4;  // GPIO5

constexpr float kTempScale = 50.0f;   // pot full-scale = 50 °C
constexpr float kHumScale  = 100.0f;  // pot full-scale = 100 % UR

}  // namespace

void setup() {
  tflite::InitializeTarget();

  // ── ADC ────────────────────────────────────────────────────────────────────
  adc_oneshot_unit_init_cfg_t unit_cfg = {};
  unit_cfg.unit_id = ADC_UNIT_1;
  adc_oneshot_new_unit(&unit_cfg, &adc1_handle);

  adc_oneshot_chan_cfg_t chan_cfg = {};
  chan_cfg.atten    = ADC_ATTEN_DB_12;
  chan_cfg.bitwidth = ADC_BITWIDTH_12;
  adc_oneshot_config_channel(adc1_handle, kTempCh, &chan_cfg);
  adc_oneshot_config_channel(adc1_handle, kHumCh,  &chan_cfg);

  // ── TFLite Micro ───────────────────────────────────────────────────────────
  model = tflite::GetModel(g_model);

  static tflite::MicroMutableOpResolver<2> resolver;
  resolver.AddFullyConnected();
  resolver.AddSoftmax();

  static tflite::MicroInterpreter static_interpreter(
      model, resolver, tensor_arena, kTensorArenaSize);
  interpreter = &static_interpreter;
  interpreter->AllocateTensors();

  input  = interpreter->input(0);
  output = interpreter->output(0);
}

void loop() {
  // Leitura ADC — 12 bits (0–4095)
  int raw_temp = 0, raw_hum = 0;
  adc_oneshot_read(adc1_handle, kTempCh, &raw_temp);
  adc_oneshot_read(adc1_handle, kHumCh,  &raw_hum);

  // Normalização para [0.0, 1.0]
  float temp_norm = static_cast<float>(raw_temp) / 4095.0f;
  float hum_norm  = static_cast<float>(raw_hum)  / 4095.0f;

  // Quantização INT8 (mesmo scale/zero_point para ambas as entradas em [0,1])
  auto quantize = [&](float val) -> int8_t {
    float q = val / input->params.scale + input->params.zero_point;
    if (q >  127.0f) q =  127.0f;
    if (q < -128.0f) q = -128.0f;
    return static_cast<int8_t>(q);
  };
  input->data.int8[0] = quantize(temp_norm);
  input->data.int8[1] = quantize(hum_norm);

  interpreter->Invoke();

  // Argmax sobre as 4 classes
  int8_t max_val   = output->data.int8[0];
  int    predicted = 0;
  for (int i = 1; i < 4; i++) {
    if (output->data.int8[i] > max_val) {
      max_val   = output->data.int8[i];
      predicted = i;
    }
  }

  HandleOutput(temp_norm * kTempScale, hum_norm * kHumScale, predicted);
}
