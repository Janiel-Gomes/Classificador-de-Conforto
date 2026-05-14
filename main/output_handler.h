#ifndef CONFORTO_TERMICO_OUTPUT_HANDLER_H_
#define CONFORTO_TERMICO_OUTPUT_HANDLER_H_

// Exibe temperatura, umidade e a classe de conforto prevista pelo modelo.
// predicted_class: 0=FRIO  1=CONFORTAVEL  2=QUENTE  3=ABAFADO
void HandleOutput(float temp_c, float humidity_pct, int predicted_class);

#endif  // CONFORTO_TERMICO_OUTPUT_HANDLER_H_
