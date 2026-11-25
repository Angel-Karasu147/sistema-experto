# -*- coding: utf-8 -*-
"""
BASE DE CONOCIMIENTO - Sistema Experto de Rutinas de Ejercicio (prototipo)

Aquí vive TODO el conocimiento del dominio. El motor de inferencia no sabe nada
de ejercicio: solo lee las estructuras de este archivo. Para ajustar el sistema
(o cambiar de dominio) basta con editar este archivo.

Representación (Python puro: tuplas, listas y diccionarios)
  - Hecho:      (atributo, valor)                 ("nivel", "principiante")
  - Condición:  (atributo, operador, valor)       ("imc", ">=", 30)
  - Regla:      diccionario creado con regla():
                  id, fase, prioridad,
                  si        -> lista de condiciones unidas por Y,
                  entonces  -> lista de hechos que se concluyen,
                  fuente, justificacion

Operadores: ==  !=  <  <=  >  >=
            en        (el valor del atributo está dentro de una tupla)
            contiene  (la lista/tupla del atributo contiene el valor)
            no_vacio  (la lista/tupla del atributo no está vacía)

NOTA: las reglas de este prototipo se basan en criterios generales (OMS,
clasificación del IMC) y en criterios de diseño del prototipo. Deben
contrastarse con las reglas R1..Rn del documento del primer avance
(entrevista al entrenador E1) antes de la versión final.
"""

# ---------------------------------------------------------------------------
# 1. ESTRUCTURA GENERAL
# ---------------------------------------------------------------------------

# Atributos que acumulan varios valores (los demás guardan un solo valor).
MULTIVALUADOS = ("restriccion", "advertencia")

NIVELES = ("principiante", "intermedio", "avanzado")
EQUIPOS = ("ninguno", "basico", "completo")

# Las reglas se ejecutan por fases (estratos), como los "agenda groups" de Drools:
#   1 clasificación de los datos · 2 perfil (nivel, límite de intensidad, restricciones)
#   3 diseño del plan · 4 estructura semanal · 5 evaluación final

# ---------------------------------------------------------------------------
# 2. HECHOS QUE SE PREGUNTAN AL USUARIO (encuesta)
#    El orden del diccionario es el orden de las preguntas.
# ---------------------------------------------------------------------------

PREGUNTAS = {
    "edad": {"texto": "¿Cuántos años tienes?", "tipo": "entero", "min": 10, "max": 99},
    "sexo": {"texto": "Sexo (ajusta los umbrales de las pruebas físicas)",
             "tipo": "opcion", "opciones": ("hombre", "mujer")},
    "peso_kg": {"texto": "Peso en kilogramos (ej. 68.5)", "tipo": "decimal", "min": 30, "max": 250},
    "estatura_m": {"texto": "Estatura en metros (ej. 1.70)", "tipo": "decimal", "min": 1.20, "max": 2.30},
    "objetivo": {"texto": "¿Cuál es tu objetivo principal?", "tipo": "opcion",
                 "opciones": ("perder_grasa", "ganar_musculo", "resistencia", "salud_general")},
    "lugar": {"texto": "¿Dónde vas a entrenar?", "tipo": "opcion", "opciones": ("casa", "gym")},
    "equipo": {"texto": "¿Con qué equipo cuentas en casa?", "tipo": "opcion",
               "opciones": ("ninguno", "basico"), "solo_si": ("lugar", "==", "casa")},
    "tiempo_sesion": {"texto": "¿Cuántos minutos puedes dedicar a cada sesión?",
                      "tipo": "entero", "min": 10, "max": 180},
    "dias_disponibles": {"texto": "¿Cuántos días por semana puedes entrenar?",
                         "tipo": "entero", "min": 1, "max": 7},
    # Encuesta de acondicionamiento físico (pedida por la profesora)
    "sentadillas": {"texto": "PRUEBA 1 - Sentadillas seguidas con buena técnica (estima; si algo duele, no lo hagas)",
                    "tipo": "entero", "min": 0, "max": 200},
    "lagartijas": {"texto": "PRUEBA 2 - Lagartijas seguidas con buena técnica",
                   "tipo": "entero", "min": 0, "max": 200},
    "abdominales": {"texto": "PRUEBA 3 - Abdominales seguidos con buena técnica",
                    "tipo": "entero", "min": 0, "max": 200},
    # Salud (pedida por la profesora): lesiones y enfermedades
    "lesion": {"texto": "¿Tienes alguna lesión actual o reciente?", "tipo": "lista",
               "opciones": ("rodilla", "hombro", "espalda_baja", "otra")},
    "enfermedad": {"texto": "¿Padeces alguna enfermedad o condición de salud?", "tipo": "lista",
                   "opciones": ("cardiovascular", "asma", "diabetes", "otra")},
}

# ---------------------------------------------------------------------------
# 3. ATRIBUTOS CALCULADOS (fórmulas; no son reglas SI-ENTONCES)
#    El motor los calcula en cuanto conoce todas sus entradas.
# ---------------------------------------------------------------------------

CALCULADOS = {
    "imc": {
        "entradas": ("peso_kg", "estatura_m"),
        "formula": lambda peso, talla: round(peso / (talla * talla), 1),
        "texto": "IMC = peso_kg / estatura_m^2",
    },
    "dias_semana": {
        "entradas": ("dias_recomendados", "dias_disponibles"),
        "formula": lambda recomendados, disponibles: min(recomendados, disponibles),
        "texto": "dias_semana = min(dias_recomendados, dias_disponibles)",
    },
    "minutos_semana": {
        "entradas": ("dias_semana", "tiempo_sesion"),
        "formula": lambda dias, minutos: dias * minutos,
        "texto": "minutos_semana = dias_semana * tiempo_sesion",
    },
}
# ---------------------------------------------------------------------------
# 4. REGLAS SI-ENTONCES
#    prioridad: mayor número = se dispara primero (y gana si hay conflicto).
#    Una regla con si=[] es una regla "por defecto" (prioridad 1, la última).
# ---------------------------------------------------------------------------

F_IMC = "OMS: clasificación del IMC en adultos"
F_OMS = "OMS (2020): Directrices sobre actividad física y comportamiento sedentario"
F_PRO = "Criterio del prototipo (validar con el experto E1)"


def regla(codigo, fase, prioridad, si, entonces, fuente, justificacion):
    """Crea una regla como diccionario."""
    return {"id": codigo, "fase": fase, "prioridad": prioridad, "si": si,
            "entonces": entonces, "fuente": fuente, "justificacion": justificacion}


REGLAS = [
    # ---- FASE 1: clasificación de los datos ------------------------------
    regla("R01", 1, 10, [("imc", "<", 18.5)], [("categoria_imc", "bajo_peso")],
          F_IMC, "Un IMC menor a 18.5 se clasifica como bajo peso."),
    regla("R02", 1, 10, [("imc", ">=", 18.5), ("imc", "<", 25)], [("categoria_imc", "normal")],
          F_IMC, "Un IMC entre 18.5 y 24.9 se clasifica como peso normal."),
    regla("R03", 1, 10, [("imc", ">=", 25), ("imc", "<", 30)], [("categoria_imc", "sobrepeso")],
          F_IMC, "Un IMC entre 25 y 29.9 se clasifica como sobrepeso."),
    regla("R04", 1, 10, [("imc", ">=", 30)], [("categoria_imc", "obesidad")],
          F_IMC, "Un IMC de 30 o más se clasifica como obesidad."),

    regla("R05", 1, 10, [("edad", "<", 14)], [("grupo_edad", "menor_de_14")],
          F_PRO, "El sistema está pensado para adolescentes y adultos jóvenes."),
    regla("R06", 1, 10, [("edad", ">=", 14), ("edad", "<=", 17)], [("grupo_edad", "adolescente")],
          F_PRO, "De 14 a 17 años se considera adolescente."),
    regla("R07", 1, 10, [("edad", ">=", 18), ("edad", "<=", 30)], [("grupo_edad", "adulto_joven")],
          F_PRO, "De 18 a 30 años se considera adulto joven (público objetivo)."),
    regla("R08", 1, 10, [("edad", ">", 30)], [("grupo_edad", "mayor_de_30")],
          F_PRO, "Los mayores de 30 años quedan fuera del público objetivo."),

    regla("R09", 1, 10, [("lugar", "==", "gym")], [("equipo", "completo")],
          F_PRO, "En el gimnasio se dispone de equipo completo."),

    # Pruebas de acondicionamiento (solo se marcan los extremos: bajo / alto)
    regla("R10", 1, 10, [("sentadillas", "<", 15)], [("f_sentadillas", "bajo")],
          F_PRO, "Menos de 15 sentadillas seguidas indica fuerza de pierna baja."),
    regla("R11", 1, 10, [("sentadillas", ">=", 30)], [("f_sentadillas", "alto")],
          F_PRO, "30 o más sentadillas seguidas indica fuerza de pierna alta."),
    regla("R12", 1, 10, [("abdominales", "<", 15)], [("f_abdominales", "bajo")],
          F_PRO, "Menos de 15 abdominales seguidos indica resistencia de core baja."),
    regla("R13", 1, 10, [("abdominales", ">=", 30)], [("f_abdominales", "alto")],
          F_PRO, "30 o más abdominales seguidos indica resistencia de core alta."),
    regla("R14", 1, 10, [("sexo", "==", "hombre"), ("lagartijas", "<", 10)], [("f_lagartijas", "bajo")],
          F_PRO, "Hombres: menos de 10 lagartijas indica fuerza de empuje baja."),
    regla("R15", 1, 10, [("sexo", "==", "hombre"), ("lagartijas", ">=", 25)], [("f_lagartijas", "alto")],
          F_PRO, "Hombres: 25 o más lagartijas indica fuerza de empuje alta."),
    regla("R16", 1, 10, [("sexo", "==", "mujer"), ("lagartijas", "<", 5)], [("f_lagartijas", "bajo")],
          F_PRO, "Mujeres: menos de 5 lagartijas indica fuerza de empuje baja."),
    regla("R17", 1, 10, [("sexo", "==", "mujer"), ("lagartijas", ">=", 15)], [("f_lagartijas", "alto")],
          F_PRO, "Mujeres: 15 o más lagartijas indica fuerza de empuje alta."),

    # ---- FASE 2: perfil (nivel, límite de intensidad, restricciones) ------
    regla("R18", 2, 30, [("f_sentadillas", "==", "bajo")], [("nivel", "principiante")],
          F_PRO, "Criterio conservador: si una prueba es baja, el nivel es principiante."),
    regla("R19", 2, 30, [("f_lagartijas", "==", "bajo")], [("nivel", "principiante")],
          F_PRO, "Criterio conservador: si una prueba es baja, el nivel es principiante."),
    regla("R20", 2, 30, [("f_abdominales", "==", "bajo")], [("nivel", "principiante")],
          F_PRO, "Criterio conservador: si una prueba es baja, el nivel es principiante."),
    regla("R21", 2, 20, [("f_sentadillas", "==", "alto"), ("f_lagartijas", "==", "alto"),
                         ("f_abdominales", "==", "alto")], [("nivel", "avanzado")],
          F_PRO, "Con las tres pruebas en nivel alto, el usuario es avanzado."),
    regla("R22", 2, 1, [], [("nivel", "intermedio")],
          F_PRO, "Por defecto: sin pruebas bajas y sin las tres altas, el nivel es intermedio."),

    regla("R23", 2, 30, [("enfermedad", "contiene", "cardiovascular")],
          [("limite_intensidad", "baja"), ("restriccion", "sin_impacto"), ("restriccion", "sin_cargas_maximas")],
          F_PRO, "Con una condición cardiovascular la intensidad máxima es baja y se evitan el impacto "
                 "y las cargas máximas."),
    regla("R24", 2, 20, [("enfermedad", "contiene", "asma")], [("limite_intensidad", "moderada")],
          F_PRO, "Con asma la intensidad máxima es moderada."),
    regla("R25", 2, 20, [("grupo_edad", "==", "adolescente")], [("limite_intensidad", "moderada")],
          F_OMS, "En adolescentes se limita la intensidad máxima a moderada."),
    regla("R26", 2, 20, [("categoria_imc", "==", "obesidad")], [("limite_intensidad", "moderada")],
          F_PRO, "Con obesidad se inicia con una intensidad máxima moderada."),
    regla("R27", 2, 1, [], [("limite_intensidad", "alta")],
          F_PRO, "Por defecto: sin factores de riesgo no hay límite de intensidad."),

    regla("R28", 2, 10, [("lesion", "contiene", "rodilla")],
          [("restriccion", "evitar_rodilla"), ("restriccion", "sin_impacto")],
          F_PRO, "Con lesión de rodilla se evitan ejercicios de alta carga en rodilla y de impacto."),
    regla("R29", 2, 10, [("lesion", "contiene", "hombro")], [("restriccion", "evitar_hombro")],
          F_PRO, "Con lesión de hombro se evitan ejercicios que lo cargan."),
    regla("R30", 2, 10, [("lesion", "contiene", "espalda_baja")],
          [("restriccion", "evitar_espalda"), ("restriccion", "sin_impacto")],
          F_PRO, "Con lesión de espalda baja se evitan ejercicios que la cargan y los de impacto."),
    regla("R31", 2, 10, [("lesion", "no_vacio", None)], [("advertencia", "consulta_lesion")],
          F_PRO, "Toda lesión declarada requiere valoración de un profesional."),
    regla("R32", 2, 10, [("enfermedad", "no_vacio", None)], [("advertencia", "autorizacion_medica")],
          F_PRO, "Toda enfermedad declarada requiere autorización médica."),
    regla("R33", 2, 10, [("enfermedad", "contiene", "asma")], [("advertencia", "asma")],
          F_PRO, "Con asma se recomienda calentamiento largo e inhalador a la mano."),
    regla("R34", 2, 10, [("categoria_imc", "==", "obesidad")], [("restriccion", "sin_impacto")],
          F_PRO, "Con obesidad se evita el impacto para proteger las articulaciones."),
    regla("R35", 2, 10, [("categoria_imc", "==", "bajo_peso")], [("advertencia", "imc_bajo")],
          F_IMC, "Bajo peso: se sugiere valoración profesional (la nutrición queda fuera del alcance)."),
    regla("R36", 2, 10, [("grupo_edad", "==", "adolescente")],
          [("restriccion", "sin_cargas_maximas"), ("advertencia", "adolescente_tecnica"),
           ("advertencia", "oms_adolescente")],
          F_OMS, "En adolescentes se prioriza la técnica y se evitan las cargas máximas."),
    regla("R37", 2, 10, [("grupo_edad", "en", ("menor_de_14", "mayor_de_30"))],
          [("advertencia", "fuera_de_alcance")],
          F_PRO, "Fuera del público objetivo (14 a 30 años) el resultado es solo orientativo."),

    # ---- FASE 3: diseño del plan -------------------------------------------
    regla("R38", 3, 30, [("limite_intensidad", "==", "baja")], [("intensidad", "baja")],
          F_PRO, "El límite de intensidad baja manda sobre el nivel."),
    regla("R39", 3, 25, [("limite_intensidad", "==", "moderada"), ("nivel", "en", ("intermedio", "avanzado"))],
          [("intensidad", "moderada")],
          F_PRO, "Un límite moderado recorta la intensidad de usuarios intermedios y avanzados."),
    regla("R40", 3, 20, [("nivel", "==", "principiante")], [("intensidad", "baja")],
          F_PRO, "Los principiantes inician con intensidad baja (fase de adaptación)."),
    regla("R41", 3, 15, [("nivel", "==", "intermedio")], [("intensidad", "moderada")],
          F_PRO, "Los intermedios entrenan con intensidad moderada."),
    regla("R42", 3, 10, [("nivel", "==", "avanzado")], [("intensidad", "alta")],
          F_PRO, "Los avanzados pueden entrenar con intensidad alta."),

    regla("R43", 3, 10, [("nivel", "==", "principiante")], [("dias_recomendados", 3)],
          F_OMS, "Principiantes: 3 días por semana (descanso entre sesiones)."),
    regla("R44", 3, 10, [("nivel", "==", "intermedio")], [("dias_recomendados", 4)],
          F_PRO, "Intermedios: 4 días por semana."),
    regla("R45", 3, 10, [("nivel", "==", "avanzado")], [("dias_recomendados", 5)],
          F_PRO, "Avanzados: 5 días por semana."),

    regla("R46", 3, 10, [("tiempo_sesion", "<", 30)], [("formato", "circuito_corto")],
          F_PRO, "Con menos de 30 minutos se usa un circuito corto."),
    regla("R47", 3, 10, [("tiempo_sesion", ">=", 30), ("tiempo_sesion", "<", 60)], [("formato", "estandar")],
          F_PRO, "Con 30 a 59 minutos se usa una sesión estándar."),
    regla("R48", 3, 10, [("tiempo_sesion", ">=", 60)], [("formato", "extendido")],
          F_PRO, "Con 60 minutos o más se usa una sesión extendida."),

    regla("R49", 3, 10, [("objetivo", "==", "perder_grasa")],
          [("enfoque", "fuerza_y_cardio"), ("cardio_min", 20)],
          F_PRO, "Perder grasa: fuerza combinada con 20 min de cardio por sesión."),
    regla("R50", 3, 10, [("objetivo", "==", "ganar_musculo")],
          [("enfoque", "hipertrofia"), ("cardio_min", 10)],
          F_PRO, "Ganar músculo: enfoque en fuerza con solo 10 min de cardio."),
    regla("R51", 3, 10, [("objetivo", "==", "resistencia")],
          [("enfoque", "resistencia_cardiovascular"), ("cardio_min", 25)],
          F_PRO, "Mejorar resistencia: mayor tiempo de cardio por sesión."),
    regla("R52", 3, 10, [("objetivo", "==", "salud_general")],
          [("enfoque", "mixto_salud"), ("cardio_min", 15)],
          F_OMS, "Salud general: mezcla equilibrada de fuerza y actividad aeróbica."),

    regla("R53", 3, 10, [("intensidad", "==", "baja")],
          [("esquema", "2-3 series x 12-15 repeticiones, descanso 60-90 s")],
          F_PRO, "Intensidad baja: volumen moderado, repeticiones altas y descansos amplios."),
    regla("R54", 3, 10, [("intensidad", "en", ("moderada", "alta")), ("objetivo", "==", "ganar_musculo")],
          [("esquema", "3-4 series x 8-12 repeticiones, descanso 60-90 s")],
          F_PRO, "Ganar músculo: rango de 8 a 12 repeticiones."),
    regla("R55", 3, 10, [("intensidad", "en", ("moderada", "alta")),
                         ("objetivo", "en", ("perder_grasa", "resistencia", "salud_general"))],
          [("esquema", "3 series x 12-15 repeticiones en circuito, descanso 30-45 s")],
          F_PRO, "Otros objetivos: circuito con descansos cortos."),

    # ---- FASE 4: estructura semanal ----------------------------------------
    regla("R56", 4, 10, [("dias_semana", "<=", 3)], [("estructura", "full_body")],
          F_PRO, "Con 3 días o menos se entrena cuerpo completo en cada sesión."),
    regla("R57", 4, 10, [("dias_semana", "==", 4)], [("estructura", "torso_pierna")],
          F_PRO, "Con 4 días se alterna torso y pierna."),
    regla("R58", 4, 10, [("dias_semana", ">=", 5)], [("estructura", "push_pull_legs")],
          F_PRO, "Con 5 días o más se divide en empuje, tracción y pierna."),

    # ---- FASE 5: evaluación final --------------------------------------------
    regla("R59", 5, 10, [("grupo_edad", "en", ("adulto_joven", "mayor_de_30")), ("minutos_semana", "<", 150)],
          [("advertencia", "complementar_oms")],
          F_OMS, "Los adultos deben acumular al menos 150 min semanales de actividad física."),
    regla("R60", 5, 10, [("dias_semana", "<", 2)], [("advertencia", "pocos_dias")],
          F_OMS, "La OMS recomienda al menos 2 días de fortalecimiento muscular."),
]

# ---------------------------------------------------------------------------
# 5. CATÁLOGO DE EJERCICIOS (conocimiento declarativo)
#    (nombre, grupo, equipo_minimo, nivel_minimo, impacto, zonas_a_evitar)
#    zonas: "rodilla", "hombro", "espalda", "carga_maxima"
# ---------------------------------------------------------------------------

CATALOGO = (
    # pierna
    ("Puente de glúteo", "pierna", "ninguno", "principiante", False, ()),
    ("Elevación de talones", "pierna", "ninguno", "principiante", False, ()),
    ("Sentadilla con peso corporal", "pierna", "ninguno", "principiante", False, ("rodilla",)),
    ("Sentadilla goblet con mancuerna", "pierna", "basico", "principiante", False, ("rodilla",)),
    ("Prensa de pierna", "pierna", "completo", "principiante", False, ("rodilla",)),
    ("Curl femoral en máquina", "pierna", "completo", "principiante", False, ()),
    ("Zancadas alternas", "pierna", "ninguno", "intermedio", False, ("rodilla",)),
    ("Hip thrust con mancuerna", "pierna", "basico", "intermedio", False, ()),
    ("Peso muerto rumano con mancuernas", "pierna", "basico", "intermedio", False, ("espalda",)),
    ("Sentadilla con salto", "pierna", "ninguno", "intermedio", True, ("rodilla",)),
    ("Sentadilla con barra", "pierna", "completo", "intermedio", False, ("rodilla", "espalda", "carga_maxima")),
    ("Sentadilla búlgara", "pierna", "basico", "avanzado", False, ("rodilla",)),
    ("Peso muerto convencional", "pierna", "completo", "avanzado", False, ("espalda", "carga_maxima")),
    # empuje (pecho, hombro, tríceps)
    ("Lagartijas inclinadas (manos en una silla)", "empuje", "ninguno", "principiante", False, ("hombro",)),
    ("Lagartijas con rodillas apoyadas", "empuje", "ninguno", "principiante", False, ("hombro",)),
    ("Press de hombros con botellas de agua", "empuje", "ninguno", "principiante", False, ("hombro",)),
    ("Extensión de tríceps con banda", "empuje", "basico", "principiante", False, ()),
    ("Press de pecho con mancuernas", "empuje", "basico", "principiante", False, ("hombro",)),
    ("Press de pecho en máquina", "empuje", "completo", "principiante", False, ("hombro",)),
    ("Lagartijas", "empuje", "ninguno", "intermedio", False, ("hombro",)),
    ("Fondos de tríceps en silla", "empuje", "ninguno", "intermedio", False, ("hombro",)),
    ("Press militar con mancuernas", "empuje", "basico", "intermedio", False, ("hombro",)),
    ("Press de banca con barra", "empuje", "completo", "intermedio", False, ("hombro", "carga_maxima")),
    ("Lagartijas pike", "empuje", "ninguno", "avanzado", False, ("hombro",)),
    # tracción (espalda, bíceps)
    ("Remo con banda elástica", "traccion", "basico", "principiante", False, ()),
    ("Remo con mochila cargada (inclinado)", "traccion", "ninguno", "principiante", False, ("espalda",)),
    ("Superman (extensión de espalda en el suelo)", "traccion", "ninguno", "principiante", False, ("espalda",)),
    ("Curl de bíceps con mochila", "traccion", "ninguno", "principiante", False, ()),
    ("Jalón al pecho en polea", "traccion", "completo", "principiante", False, ()),
    ("Remo en polea baja", "traccion", "completo", "principiante", False, ()),
    ("Curl de bíceps con mancuernas", "traccion", "basico", "principiante", False, ()),
    ("Face pull con banda", "traccion", "basico", "principiante", False, ()),
    ("Remo con mancuerna a una mano", "traccion", "basico", "intermedio", False, ()),
    ("Remo con barra", "traccion", "completo", "intermedio", False, ("espalda", "carga_maxima")),
    ("Dominadas", "traccion", "completo", "avanzado", False, ("hombro",)),
    # core
    ("Plancha", "core", "ninguno", "principiante", False, ()),
    ("Bird-dog", "core", "ninguno", "principiante", False, ()),
    ("Dead bug", "core", "ninguno", "principiante", False, ()),
    ("Abdominales crunch", "core", "ninguno", "principiante", False, ("espalda",)),
    ("Plancha lateral", "core", "ninguno", "intermedio", False, ("hombro",)),
    ("Elevación de piernas tumbado", "core", "ninguno", "intermedio", False, ("espalda",)),
    ("Rueda abdominal", "core", "basico", "avanzado", False, ("espalda", "hombro")),
    # cardio
    ("Caminata rápida", "cardio", "ninguno", "principiante", False, ()),
    ("Marcha en el lugar", "cardio", "ninguno", "principiante", False, ()),
    ("Bicicleta estática", "cardio", "completo", "principiante", False, ()),
    ("Elíptica", "cardio", "completo", "principiante", False, ()),
    ("Jumping jacks", "cardio", "ninguno", "principiante", True, ("rodilla",)),
    ("Trote suave", "cardio", "ninguno", "intermedio", True, ("rodilla",)),
    ("Cuerda para saltar", "cardio", "basico", "intermedio", True, ("rodilla",)),
    ("Máquina de remo", "cardio", "completo", "intermedio", False, ("espalda",)),
)

# Qué zona del catálogo excluye cada restricción deducida por el motor.
ZONA_POR_RESTRICCION = {
    "evitar_rodilla": "rodilla",
    "evitar_hombro": "hombro",
    "evitar_espalda": "espalda",
    "sin_cargas_maximas": "carga_maxima",
}

# Grupos musculares de cada sesión según la estructura semanal.
SESIONES = {
    "full_body": (("Cuerpo completo", ("pierna", "empuje", "traccion", "core")),),
    "torso_pierna": (("Torso", ("empuje", "traccion", "empuje", "traccion", "core")),
                     ("Pierna y core", ("pierna", "pierna", "pierna", "core"))),
    "push_pull_legs": (("Empuje", ("empuje", "empuje", "empuje", "core")),
                       ("Tracción", ("traccion", "traccion", "traccion", "core")),
                       ("Pierna", ("pierna", "pierna", "pierna", "core"))),
}

# Cantidad de ejercicios de fuerza según el formato de la sesión.
EJERCICIOS_POR_FORMATO = {"circuito_corto": 4, "estandar": 6, "extendido": 8}

# ---------------------------------------------------------------------------
# 6. TEXTOS PARA MOSTRAR AL USUARIO
# ---------------------------------------------------------------------------

NOMBRES_ATRIBUTOS = {
    "edad": "Edad", "sexo": "Sexo", "peso_kg": "Peso (kg)", "estatura_m": "Estatura (m)",
    "objetivo": "Objetivo", "lugar": "Lugar", "equipo": "Equipo",
    "tiempo_sesion": "Minutos por sesión", "dias_disponibles": "Días disponibles",
    "sentadillas": "Sentadillas", "lagartijas": "Lagartijas", "abdominales": "Abdominales",
    "lesion": "Lesiones", "enfermedad": "Enfermedades",
    "imc": "IMC", "categoria_imc": "Categoría de IMC", "grupo_edad": "Grupo de edad",
    "f_sentadillas": "Prueba de sentadillas", "f_lagartijas": "Prueba de lagartijas",
    "f_abdominales": "Prueba de abdominales", "nivel": "Nivel de condición física",
    "limite_intensidad": "Límite de intensidad", "intensidad": "Intensidad",
    "dias_recomendados": "Días recomendados", "dias_semana": "Días por semana",
    "minutos_semana": "Minutos por semana", "formato": "Formato de sesión",
    "enfoque": "Enfoque", "cardio_min": "Cardio por sesión (min)", "esquema": "Series y repeticiones",
    "estructura": "Estructura semanal", "restriccion": "Restricciones", "advertencia": "Advertencias",
}

ETIQUETAS = {
    "hombre": "Hombre", "mujer": "Mujer",
    "perder_grasa": "Perder grasa", "ganar_musculo": "Ganar masa muscular",
    "resistencia": "Mejorar resistencia", "salud_general": "Salud general",
    "casa": "Casa", "gym": "Gimnasio",
    "ninguno": "Ninguno", "basico": "Básico (mancuernas, bandas, silla)", "completo": "Completo (gimnasio)",
    "rodilla": "Rodilla", "hombro": "Hombro", "espalda_baja": "Espalda baja", "otra": "Otra",
    "cardiovascular": "Cardiovascular (incluye hipertensión)", "asma": "Asma", "diabetes": "Diabetes",
    "bajo_peso": "Bajo peso", "normal": "Peso normal", "sobrepeso": "Sobrepeso", "obesidad": "Obesidad",
    "menor_de_14": "Menor de 14 años", "adolescente": "Adolescente (14-17)",
    "adulto_joven": "Adulto joven (18-30)", "mayor_de_30": "Mayor de 30 años",
    "bajo": "bajo", "alto": "alto",
    "principiante": "Principiante", "intermedio": "Intermedio", "avanzado": "Avanzado",
    "baja": "Baja", "moderada": "Moderada", "alta": "Alta",
    "circuito_corto": "Circuito corto", "estandar": "Estándar", "extendido": "Extendido",
    "fuerza_y_cardio": "Fuerza + cardio (pérdida de grasa)", "hipertrofia": "Hipertrofia (masa muscular)",
    "resistencia_cardiovascular": "Resistencia cardiovascular", "mixto_salud": "Mixto para salud general",
    "full_body": "Cuerpo completo", "torso_pierna": "Torso / pierna", "push_pull_legs": "Empuje / tracción / pierna",
}

MENSAJES = {
    "sin_impacto": "Se excluyen ejercicios de impacto (saltos, trote) para proteger las articulaciones.",
    "evitar_rodilla": "Se excluyen ejercicios con alta carga sobre la rodilla.",
    "evitar_hombro": "Se excluyen ejercicios con alta carga sobre el hombro.",
    "evitar_espalda": "Se excluyen ejercicios con alta carga sobre la espalda baja.",
    "sin_cargas_maximas": "Se excluyen ejercicios con barra pesada (cargas máximas).",
    "consulta_lesion": "Tienes una lesión declarada: consulta a un fisioterapeuta o médico antes de empezar y "
                       "detén cualquier ejercicio que cause dolor.",
    "autorizacion_medica": "Por tu condición de salud, obtén autorización médica antes de comenzar o de "
                           "aumentar la intensidad.",
    "asma": "Asma: haz un calentamiento más largo (10 min) y ten tu inhalador a la mano.",
    "imc_bajo": "Tu IMC está por debajo de lo recomendado: consulta a un profesional de la salud "
                "(la nutrición queda fuera del alcance de este sistema).",
    "adolescente_tecnica": "En adolescentes se prioriza la técnica sobre la carga: entrena con supervisión "
                           "de un adulto o entrenador.",
    "oms_adolescente": "La OMS recomienda en promedio 60 min diarios de actividad física moderada a vigorosa "
                       "en adolescentes; esta rutina es solo una parte.",
    "fuera_de_alcance": "Tu edad está fuera del público objetivo del sistema (14 a 30 años): toma el "
                        "resultado solo como orientación.",
    "complementar_oms": "Con estos días y minutos no llegas a los 150 min semanales de actividad física que "
                        "recomienda la OMS para adultos: complementa con caminatas u otra actividad ligera.",
    "pocos_dias": "Con un solo día por semana el estímulo es limitado; la OMS recomienda al menos 2 días "
                  "de fortalecimiento muscular.",
}