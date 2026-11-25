# -*- coding: utf-8 -*-
"""
CASOS DE DEMOSTRACIÓN (personas ficticias) para la presentación y las pruebas.
Cada caso es un diccionario con las respuestas de la encuesta.
"""

CASOS_DEMO = {
    "Ana (22, mujer, principiante en casa)": {
        "edad": 22, "sexo": "mujer", "peso_kg": 68.0, "estatura_m": 1.64,
        "objetivo": "perder_grasa", "lugar": "casa", "equipo": "ninguno",
        "tiempo_sesion": 40, "dias_disponibles": 3,
        "sentadillas": 12, "lagartijas": 3, "abdominales": 18,
        "lesion": (), "enfermedad": (),
    },
    "Luis (17, hombre, adolescente en gimnasio)": {
        "edad": 17, "sexo": "hombre", "peso_kg": 74.0, "estatura_m": 1.78,
        "objetivo": "ganar_musculo", "lugar": "gym",
        "tiempo_sesion": 60, "dias_disponibles": 4,
        "sentadillas": 35, "lagartijas": 28, "abdominales": 32,
        "lesion": (), "enfermedad": (),
    },
    "Carlos (29, hombre, obesidad, rodilla y asma)": {
        "edad": 29, "sexo": "hombre", "peso_kg": 96.0, "estatura_m": 1.72,
        "objetivo": "salud_general", "lugar": "casa", "equipo": "basico",
        "tiempo_sesion": 30, "dias_disponibles": 5,
        "sentadillas": 10, "lagartijas": 6, "abdominales": 14,
        "lesion": ("rodilla",), "enfermedad": ("asma",),
    },
    "Marina (25, mujer, condición cardiovascular)": {
        "edad": 25, "sexo": "mujer", "peso_kg": 58.0, "estatura_m": 1.65,
        "objetivo": "resistencia", "lugar": "gym",
        "tiempo_sesion": 45, "dias_disponibles": 4,
        "sentadillas": 20, "lagartijas": 8, "abdominales": 22,
        "lesion": (), "enfermedad": ("cardiovascular",),
    },
}
