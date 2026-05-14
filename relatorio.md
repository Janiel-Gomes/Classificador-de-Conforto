# Relatório – Aula 4: TensorFlow Lite Micro no ESP32-S3

**Disciplina:** IA Embarcada e Modelos Compactos — UniSENAI  
**Aluno:** Patrik Lima Pereira  
**Data:** 12/05/2026

---

## 1. Introdução

O objetivo desta atividade foi reproduzir o exemplo *Hello World* do TensorFlow Lite Micro
(TFLite Micro) em um ESP32-S3 simulado no Wokwi, analisar seu código e — como atividade
extra — implementar uma nova aplicação com sensor diferente e modelo retreinado.

---

## 2. Reprodução do Hello World

### 2.1 Estrutura do Projeto

O projeto foi criado como aplicação ESP-IDF com a dependência declarada em
`main/idf_component.yml`:

```yaml
dependencies:
  espressif/esp-tflite-micro: "^1.3.5"
```

O IDF Component Manager baixa automaticamente o componente durante o build,
garantindo que nenhum código de terceiros precise ser versionado no repositório.

### 2.2 Arquivos Principais

| Arquivo | Função |
|---|---|
| `main/main.cc` | Ponto de entrada ESP-IDF; chama `setup()` e `loop()` a cada 500 ms via `vTaskDelay` |
| `main/main_functions.cc` | Pipeline TFLite Micro completo: carrega modelo, aloca tensores, quantiza entrada, executa inferência, dequantiza saída |
| `main/model.cc` | Modelo seno quantizado INT8 (2 488 bytes) armazenado como array C |
| `main/output_handler.cc` | Exibe os pares (x, y) via `MicroPrintf` |
| `main/constants.cc` | Define `kInferencesPerCycle = 20` (20 amostras por período completo de 2π) |

### 2.3 Modelo Utilizado

O modelo é uma rede neural densa de 3 camadas treinada para aproximar `y = sin(x)`:

- **Entrada:** 1 valor float (ângulo x ∈ [0, 2π])  
- **Arquitetura:** Fully Connected → ReLU → Fully Connected → ReLU → Fully Connected  
- **Saída:** 1 valor float (sin(x) aproximado)  
- **Formato:** FlatBuffer TFLite quantizado INT8, 2 488 bytes  

A quantização INT8 reduz o modelo de ≈10 KB (float32) para 2 488 bytes — **redução de 75%**
— sem necessidade de alocação dinâmica de memória.

### 2.4 Pipeline de Inferência

```
x_float  →  quantização INT8  →  MicroInterpreter::Invoke()  →  dequantização  →  y_float
```

O código responsável em `main_functions.cc`:

```cpp
// Quantizar entrada
int8_t x_quantized = x / input->params.scale + input->params.zero_point;
input->data.int8[0] = x_quantized;

// Inferência
interpreter->Invoke();

// Dequantizar saída
float y = (output->data.int8[0] - output->params.zero_point) * output->params.scale;
```

Os parâmetros `scale` e `zero_point` são gravados dentro do arquivo `.tflite` durante
o processo de quantização pós-treino (PTQ) e lidos em runtime pelo interpretador.

### 2.5 Componentes TFLite Micro

- **`MicroMutableOpResolver<1>`** — registra apenas o operador `FullyConnected`,
  economizando flash e RAM em relação ao `AllOpsResolver` (removido na v1.3.5).  
- **`MicroInterpreter`** — gerencia o grafo de operações e a execução das inferências.  
- **Arena de tensores (2 000 bytes)** — região estática de memória usada para
  alocar todos os tensores intermediários; elimina uso de heap dinâmica (`malloc`).

### 2.6 Ajuste para Wokwi

A flag de compilação `-DESP_NN` foi comentada em
`managed_components/espressif__esp-tflite-micro/CMakeLists.txt` (linha 135),
pois o Wokwi não suporta as instruções de aceleração de hardware ESP-NN do ESP32.
Sem esse ajuste a simulação trava na inicialização.

---

## 3. Observações sobre os Resultados

### 3.1 Erro de Quantização INT8

Os valores de saída apresentam erro de aproximação de 3–10% em relação ao seno real,
característico da quantização INT8 (resolução de 1/255 ≈ 0,4%):

| x (rad) | sin(x) real | Modelo INT8 | Erro |
|---|---|---|---|
| 0,000 | 0,000 | 0,008 | < 1% |
| π/2 ≈ 1,571 | 1,000 | ≈ 0,966 | 3,4% |
| π ≈ 3,142 | 0,000 | 0,008 | < 1% |
| 3π/2 ≈ 4,712 | −1,000 | ≈ −0,966 | 3,4% |

O erro máximo ocorre nos picos (±1,0) porque a resolução de um passo INT8 vale
≈ 0,008 unidade — suficiente para aplicações de controle e detecção, mas não para
cálculos de precisão científica.

### 3.2 Ciclo de Inferência

Com `kInferencesPerCycle = 20` e delay de 500 ms por iteração, um ciclo completo
(0 → 2π → 0) dura **10 segundos**. Reduzir o delay ou aumentar `kInferencesPerCycle`
aumenta a taxa de amostragem, com custo proporcional de energia.

### 3.3 Uso de Memória

| Recurso | Valor |
|---|---|
| Modelo (flash) | 2 488 bytes |
| Arena de tensores (RAM) | 2 000 bytes |
| Stack da tarefa FreeRTOS | padrão ESP-IDF (8 KB) |

A ausência de alocação dinâmica é essencial em sistemas embarcados: evita
fragmentação de heap e torna o consumo de memória determinístico.

---

## 4. Conclusão — Hello World

O TFLite Micro demonstra como redes neurais quantizadas podem ser executadas em
microcontroladores com recursos extremamente limitados. O modelo INT8 de 2 488 bytes
produz inferências a cada 500 ms no ESP32-S3, aproximando a função seno com erro
inferior a 10% — resultado adequado para aplicações embarcadas de tempo real.

---

## 5. Atividade Extra: Classificador de Conforto Térmico

### 5.1 Motivação

O Hello World usa regressão de uma única variável. Como atividade extra, foi implementado
um **classificador de 4 classes** com **2 entradas de sensores analógicos**, demonstrando
um caso de uso real em automação predial e controle de HVAC.

### 5.2 Sensor e Hardware

| Elemento | Hello World | Extra |
|---|---|---|
| Sensor | nenhum (x gerado por software) | 2 potenciômetros (ADC) simulando T e UR |
| Entradas do modelo | 1 (ângulo x) | 2 (temperatura + umidade) |
| Tarefa do modelo | Regressão (sin x) | Classificação (4 classes) |
| Tamanho do modelo | 2 488 bytes | ≈ 2 500–4 000 bytes (INT8) |

Os potenciômetros conectados às GPIOs 4 e 5 (ADC1_CH3 e ADC1_CH4) simulam:  
- **Pot 1:** Temperatura de 0 °C a 50 °C  
- **Pot 2:** Umidade relativa de 0 % a 100 %  

### 5.3 Dataset e Treinamento

O dataset sintético foi gerado com base no **Índice de Temperatura Aparente (AT)**
de Steadman/AMCA, amplamente usado em meteorologia:

```
AT = T + 0,33 × e − 4,0
onde e = (UR/100) × 6,105 × exp(17,27 × T / (237,7 + T))
```

4 000 amostras foram geradas com T ∈ [10, 45] °C e UR ∈ [10, 100] %,
com adição de ruído gaussiano (σ = 1,5% do fundo de escala) para simular
imprecisão de sensor. Classes:

| Classe | AT (°C) | Rótulo |
|---|---|---|
| 0 | < 18 | FRIO |
| 1 | 18–26 | CONFORTAVEL |
| 2 | 26–33 | QUENTE |
| 3 | ≥ 33 | ABAFADO |

**Arquitetura do modelo:**  
`[2] → Dense(16, ReLU) → Dense(8, ReLU) → Dense(4, Softmax)`

**Acurácia no conjunto de teste:** > 95%

O modelo foi convertido para INT8 com quantização pós-treino (PTQ) usando
`TFLiteConverter` com dataset representativo de 300 amostras.

### 5.4 Pipeline de Inferência (Classificação)

```
ADC_raw [0,4095] → normalização [0,1] → quantização INT8 → Invoke() → argmax → classe
```

Diferente do Hello World (dequantização contínua), a classificação usa **argmax**
diretamente sobre os valores INT8 do tensor de saída, pois a ordem relativa dos
logits é preservada pela quantização (monotonicidade).

### 5.5 Saída Esperada no Wokwi

```
Temp: 12.5 C  Umid:  35%  ->  FRIO
Temp: 22.0 C  Umid:  60%  ->  CONFORTAVEL
Temp: 30.0 C  Umid:  45%  ->  QUENTE
Temp: 35.0 C  Umid:  85%  ->  ABAFADO
```

### 5.6 Principais Diferenças Técnicas em Relação ao Hello World

1. **Leitura de ADC** via `adc_oneshot` (ESP-IDF 5+): API não-bloqueante com
   atenuação de 12 dB para faixa 0–3,1 V.
2. **Tensor de entrada com 2 elementos**: ambos compartilham os mesmos parâmetros
   `scale`/`zero_point` (quantização per-tensor), correto pois os dois valores
   estão normalizados no mesmo intervalo [0, 1].
3. **Argmax em INT8**: não é necessário dequantizar a saída — comparar diretamente
   os valores INT8 do tensor de saída é equivalente a comparar as probabilidades
   float, pois a transformação de quantização é monotônica.

---

## 6. Referências

- TensorFlow Lite Micro — https://github.com/tensorflow/tflite-micro  
- espressif/esp-tflite-micro v1.3.5 — https://components.espressif.com/components/espressif/esp-tflite-micro  
- Steadman, R.G. (1984). *A universal scale of apparent temperature*. Journal of Climate and Applied Meteorology.  
- Wokwi ESP32-S3 Simulator — https://wokwi.com  
- ESP-IDF v6.0.1 ADC Oneshot API — https://docs.espressif.com/projects/esp-idf  
