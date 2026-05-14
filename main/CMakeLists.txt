set(srcs
    "main.cc"
    "main_functions.cc"
    "model.cc"
    "output_handler.cc"
)

idf_component_register(SRCS "${srcs}"
    INCLUDE_DIRS "."
    REQUIRES esp_adc)
