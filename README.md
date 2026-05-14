# Classificador de Conforto Térmico — TFLite Micro no ESP32-S3

Atividade extra da disciplina **IA Embarcada e Modelos Compactos** (Aula 4 — UniSENAI).
Implementa um classificador de conforto térmico com TensorFlow Lite Micro no ESP32-S3,
lendo dois sensores analógicos simulados por potenciômetros no Wokwi via ESP-IDF.

## O que faz

A cada 500 ms, dois potenciômetros fornecem temperatura e umidade relativa. O modelo
classifica o ambiente em uma das quatro classes de conforto com base no **Índice de
Temperatura Aparente (AT)** de Steadman/AMCA:

```
Temp: 12.5 C  Umid:  35%  ->  FRIO
Temp: 22.0 C  Umid:  60%  ->  CONFORTAVEL
Temp: 30.0 C  Umid:  45%  ->  QUENTE
Temp: 35.0 C  Umid:  85%  ->  ABAFADO
```

| Classe | AT (°C) |
|---|---|
| FRIO | < 18 |
| CONFORTAVEL | 18 – 26 |
| QUENTE | 26 – 33 |
| ABAFADO | ≥ 33 |

## Circuito (Wokwi)

| Componente | GPIO | Faixa simulada |
|---|---|---|
| Potenciômetro 1 (`pot_temp`) | GPIO 4 — ADC1_CH3 | Temperatura: 0 – 50 °C |
| Potenciômetro 2 (`pot_hum`) | GPIO 5 — ADC1_CH4 | Umidade relativa: 0 – 100 % |

## Estrutura do projeto

| Arquivo | Papel |
|---|---|
| `main/main.cc` | Entrypoint ESP-IDF — chama `setup()` e `loop()` a cada 500 ms via `vTaskDelay` |
| `main/main_functions.cc` | Pipeline TFLite Micro: leitura ADC, quantização INT8, inferência, argmax |
| `main/output_handler.cc` | Imprime temperatura, umidade e classe via `MicroPrintf` |
| `main/model.cc` | Modelo INT8 como array C (gerado por `train/train_conforto.py`) |
| `train/train_conforto.py` | Gera dataset sintético, treina e exporta `main/model.cc` automaticamente |
| `diagram.json` | Circuito Wokwi: ESP32-S3 + dois potenciômetros |
| `wokwi.toml` | Configuração do simulador |

## Modelo

- **Arquitetura:** `[2] → Dense(16, ReLU) → Dense(8, ReLU) → Dense(4, Softmax)`
- **Formato:** INT8 quantizado pós-treino (PTQ) — 3 416 bytes
- **Acurácia:** > 95% no conjunto de teste
- **Entradas:** `[temperatura / 50.0, umidade / 100.0]` — normalizadas em [0, 1]
- **Dataset:** 4 000 amostras sintéticas (T ∈ [10, 45] °C, UR ∈ [10, 100] %) com ruído gaussiano

Para retreinar o modelo:

```bash
cd train
python train_conforto.py   # gera main/model.cc automaticamente
```

## Desabilitando ESP-NN para o Wokwi

O Wokwi não suporta as instruções vetoriais ESP-NN. Após o primeiro build, edite a linha 135
de `managed_components/espressif__esp-tflite-micro/CMakeLists.txt`:

```cmake
# target_compile_options(${COMPONENT_LIB} PRIVATE -DESP_NN)
```

Deixe a linha comentada e recompile.

## Como rodar

Precisa ter VS Code com as extensões **ESP-IDF** e **Wokwi Simulator** instaladas.

**Windows (PowerShell):**
```powershell
.\iniciar.ps1          # build incremental
.\iniciar.ps1 -Limpar  # limpa e recompila do zero
```

**Linux / WSL:**
```bash
./iniciar.sh           # abre menu interativo
./iniciar.sh limpar    # limpa e recompila
```

Após o build, execute `Wokwi: Start Simulator` no VS Code (`Ctrl+Shift+P`).

## Componente utilizado

`espressif/esp-tflite-micro ^1.3.5` — TensorFlow Lite Micro para ESP-IDF.
Declarado em `main/idf_component.yml` e baixado automaticamente pelo Component Manager.

## Referências

- Aula 4 UniSENAI — IA Embarcada e Modelos Compactos
- [TFLite Micro para microcontroladores](https://www.tensorflow.org/lite/microcontrollers?hl=pt-br)
- [esp-tflite-micro no ESP Component Registry](https://components.espressif.com/components/espressif/esp-tflite-micro)
- Steadman, R.G. (1984). *A universal scale of apparent temperature*. Journal of Climate and Applied Meteorology.

## Licença

MIT — ver arquivo `LICENSE`.
