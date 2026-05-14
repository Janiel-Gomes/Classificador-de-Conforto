"""
Classificador de Conforto Térmico — TFLite Micro INT8
======================================================
Entradas : [temperatura_normalizada, umidade_normalizada]  →  ambas em [0, 1]
           Potenciômetro 1 → GPIO4 → representa Temperatura (0–50 °C)
           Potenciômetro 2 → GPIO5 → representa Umidade Relativa (0–100 %)

Saídas   : classe {0=FRIO, 1=CONFORTAVEL, 2=QUENTE, 3=ABAFADO}
           baseado no Índice de Temperatura Aparente (AT) de Steadman/AMCA

Gera automaticamente: ../main/model.cc com g_model[] e g_model_len
"""

import os
import numpy as np
import tensorflow as tf

np.random.seed(42)
tf.random.set_seed(42)

# ── Temperatura Aparente (AT) ──────────────────────────────────────────────────
def apparent_temperature(T_c, RH_pct):
    """Índice AT (Steadman): considera temperatura de bulbo seco e pressão de vapor."""
    e = (RH_pct / 100.0) * 6.105 * np.exp(17.27 * T_c / (237.7 + T_c))
    return T_c + 0.33 * e - 4.0

def classify(T, RH):
    at = apparent_temperature(T, RH)
    if   at < 18:  return 0   # FRIO
    elif at < 26:  return 1   # CONFORTAVEL
    elif at < 33:  return 2   # QUENTE
    else:          return 3   # ABAFADO

# ── Dataset ────────────────────────────────────────────────────────────────────
N = 4000
T_raw  = np.random.uniform(10.0, 45.0, N).astype(np.float32)
RH_raw = np.random.uniform(10.0, 100.0, N).astype(np.float32)

# Normalização idêntica ao firmware: pot cobre 0–50 °C e 0–100 % UR
X = np.stack([T_raw / 50.0, RH_raw / 100.0], axis=1)
y = np.array([classify(T, RH) for T, RH in zip(T_raw, RH_raw)], dtype=np.int32)

# Ruído de sensor (~±1.5 % do fundo de escala)
X = np.clip(X + np.random.normal(0, 0.015, X.shape).astype(np.float32), 0.0, 1.0)

split = int(0.8 * N)
X_train, X_test = X[:split], X[split:]
y_train, y_test = y[:split], y[split:]

print("Distribuição de classes (treino):", np.bincount(y_train))
print("Distribuição de classes (teste) :", np.bincount(y_test))

# ── Modelo ─────────────────────────────────────────────────────────────────────
model = tf.keras.Sequential([
    tf.keras.layers.Input(shape=(2,)),
    tf.keras.layers.Dense(16, activation='relu'),
    tf.keras.layers.Dense(8,  activation='relu'),
    tf.keras.layers.Dense(4,  activation='softmax'),
], name="conforto_termico")

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
    loss='sparse_categorical_crossentropy',
    metrics=['accuracy'],
)

model.fit(
    X_train, y_train,
    epochs=150, batch_size=32,
    validation_data=(X_test, y_test),
    verbose=1,
)

_, acc = model.evaluate(X_test, y_test, verbose=0)
print(f"\nAcurácia no conjunto de teste: {acc:.2%}")
model.summary()

# ── Quantização INT8 ───────────────────────────────────────────────────────────
def representative_dataset():
    for i in range(300):
        yield [X_train[i:i+1].astype(np.float32)]

converter = tf.lite.TFLiteConverter.from_keras_model(model)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
converter.representative_dataset = representative_dataset
converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
converter.inference_input_type  = tf.int8
converter.inference_output_type = tf.int8

tflite_model = converter.convert()
print(f"\nTamanho do modelo INT8: {len(tflite_model)} bytes")

# Salva o .tflite para referência
tflite_path = os.path.join(os.path.dirname(__file__), "conforto_termico.tflite")
with open(tflite_path, "wb") as f:
    f.write(tflite_model)
print(f"Salvo: {tflite_path}")

# ── Gerar main/model.cc ────────────────────────────────────────────────────────
model_cc_path = os.path.join(os.path.dirname(__file__), "..", "main", "model.cc")

header = """\
// Gerado automaticamente por train/train_conforto.py — nao editar manualmente.
// Modelo  : Classificador de Conforto Termico (INT8, TFLite Micro)
// Classes : 0=FRIO  1=CONFORTAVEL  2=QUENTE  3=ABAFADO
// Entradas: [temp/50.0, umidade/100.0]  ambas normalizadas em [0, 1]
// Tamanho : {size} bytes

#include "model.h"

alignas(8) const unsigned char g_model[] = {{
""".format(size=len(tflite_model))

bytes_list = [f"0x{b:02x}" for b in tflite_model]
lines = ["    " + ", ".join(bytes_list[i:i+12]) for i in range(0, len(bytes_list), 12)]
body = ",\n".join(lines)

footer = f"\n}};\n\nconst int g_model_len = {len(tflite_model)};\n"

with open(model_cc_path, "w") as f:
    f.write(header + body + footer)

print(f"Gerado : {os.path.abspath(model_cc_path)}")
print("\nPróximo passo: rebuilde com  idf.py build")
