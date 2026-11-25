# -*- coding: utf-8 -*-
"""
SISTEMA EXPERTO DE RUTINAS DE EJERCICIO - interfaz de consola (prototipo)

Ejecutar:   python main.py        (Python 3.6 o superior, sin instalar nada)

Arquitectura
  base_conocimiento.py  -> hechos, reglas SI-ENTONCES y catálogo (el "conocimiento")
  motor_inferencia.py   -> razonamiento: adelante, atrás y resolución de conflictos
  generador_rutina.py   -> arma la rutina semanal con lo que concluyó el motor
  casos_demo.py         -> personas ficticias para demostrar el sistema
  main.py               -> interfaz de usuario (este archivo)
"""

from base_conocimiento import (REGLAS, CALCULADOS, MULTIVALUADOS, PREGUNTAS,
                               ETIQUETAS, NOMBRES_ATRIBUTOS, MENSAJES)
from motor_inferencia import MotorInferencia
from generador_rutina import armar_rutina
from casos_demo import CASOS_DEMO

ANCHO = 74
AVISO = ("Prototipo académico: las recomendaciones son orientativas y no sustituyen la valoración "
         "de un médico o de un entrenador certificado.")

# Preguntas puntuales para el modo "hacia atrás": (texto, atributo, valor a demostrar o None)
METAS = [
    ("¿Cuál es mi nivel de condición física?", "nivel", None),
    ("¿Con qué intensidad debo entrenar?", "intensidad", None),
    ("¿Qué estructura semanal me conviene?", "estructura", None),
    ("¿Debo evitar los ejercicios de impacto?", "restriccion", "sin_impacto"),
    ("¿Necesito autorización médica antes de empezar?", "advertencia", "autorizacion_medica"),
    ("¿Debo evitar las cargas máximas (barra pesada)?", "restriccion", "sin_cargas_maximas"),
]


# ---------------------------------------------------------------------------
# Utilidades de presentación
# ---------------------------------------------------------------------------

def etiqueta(valor):
    """Texto amigable de un valor (código interno -> texto para el usuario)."""
    if isinstance(valor, (tuple, list)):
        return ", ".join(etiqueta(v) for v in valor) if valor else "Ninguna"
    if isinstance(valor, str):
        return ETIQUETAS.get(valor, valor.replace("_", " "))
    return str(valor)


def titulo(texto):
    print()
    print("=" * ANCHO)
    print(texto.upper())
    print("=" * ANCHO)


def subtitulo(texto):
    print()
    print(texto)
    print("-" * len(texto))


def campo(nombre, valor):
    print("  %-30s %s" % (nombre + ":", valor))


# ---------------------------------------------------------------------------
# Entrada de datos
# ---------------------------------------------------------------------------

def convertir(definicion, texto):
    """Convierte y valida una respuesta. Lanza ValueError con un mensaje claro."""
    tipo = definicion["tipo"]
    if tipo in ("entero", "decimal"):
        try:
            numero = int(texto) if tipo == "entero" else float(texto.replace(",", "."))
        except ValueError:
            raise ValueError("Escribe un número válido.")
        if not definicion["min"] <= numero <= definicion["max"]:
            raise ValueError("El valor debe estar entre %s y %s." % (definicion["min"], definicion["max"]))
        return numero
    opciones = definicion["opciones"]
    if tipo == "opcion":
        if texto.isdigit() and 1 <= int(texto) <= len(opciones):
            return opciones[int(texto) - 1]
        if texto.lower() in opciones:
            return texto.lower()
        raise ValueError("Elige un número de la lista (1-%d)." % len(opciones))
    # tipo == "lista": varias opciones separadas por coma; vacío = ninguna
    if texto == "" or texto.lower() in ("0", "no", "ninguna", "ninguno"):
        return ()
    elegidas = []
    for parte in texto.replace(" ", "").split(","):
        if parte.isdigit() and 1 <= int(parte) <= len(opciones):
            valor = opciones[int(parte) - 1]
        elif parte.lower() in opciones:
            valor = parte.lower()
        else:
            raise ValueError("Usa números de la lista separados por coma (ej. 1,3) o Enter si no aplica.")
        if valor not in elegidas:
            elegidas.append(valor)
    return tuple(elegidas)


def leer_respuesta(definicion, porque=None):
    """Hace una pregunta y repite hasta recibir una respuesta válida.
    Si se pasa 'porque', el usuario puede escribir ? para saber por qué se pregunta."""
    print()
    print(definicion["texto"])
    if definicion["tipo"] in ("opcion", "lista"):
        for i, opcion in enumerate(definicion["opciones"], 1):
            print("   %d) %s" % (i, etiqueta(opcion)))
        if definicion["tipo"] == "lista":
            print("   (varias separadas por coma; Enter = ninguna)")
    if porque:
        print("   (escribe ? para saber por qué te lo pregunto)")
    while True:
        texto = input("> ").strip()
        if texto == "?" and porque:
            print("   --- ¿Por qué te pregunto esto? ---")
            for linea in porque:
                print("   " + linea)
            continue
        try:
            return convertir(definicion, texto)
        except ValueError as error:
            print("   " + str(error))


def cuestionario(motor):
    """Encuesta completa (modo hacia adelante). Devuelve la memoria con los datos."""
    memoria = motor.nueva_memoria()
    for atributo, definicion in PREGUNTAS.items():
        condicion = definicion.get("solo_si")
        if condicion and not motor.cumple(memoria, condicion):
            continue                       # p. ej. no se pregunta el equipo si entrena en gimnasio
        memoria.afirmar(atributo, leer_respuesta(definicion))
    return memoria

# ---------------------------------------------------------------------------
# Salida de resultados
# ---------------------------------------------------------------------------

def mostrar_resultado(memoria):
    h = memoria.hechos
    titulo("Resultado del sistema experto")

    subtitulo("1. Perfil del usuario")
    if "imc" in h:
        campo("IMC", "%s (%s)" % (h["imc"], etiqueta(h.get("categoria_imc", "?"))))
    campo("Grupo de edad", etiqueta(h.get("grupo_edad", "?")))
    for atributo, prueba in (("sentadillas", "f_sentadillas"), ("lagartijas", "f_lagartijas"),
                             ("abdominales", "f_abdominales")):
        if atributo in h:
            campo("Prueba de " + atributo, "%s -> %s" % (h[atributo], h.get(prueba, "medio")))
    campo("Nivel de condición física", etiqueta(h.get("nivel", "?")))
    campo("Lesiones declaradas", etiqueta(h.get("lesion", ())))
    campo("Enfermedades declaradas", etiqueta(h.get("enfermedad", ())))

    subtitulo("2. Plan recomendado")
    for atributo in ("enfoque", "intensidad", "estructura", "formato", "esquema"):
        if atributo in h:
            campo(NOMBRES_ATRIBUTOS[atributo], etiqueta(h[atributo]))
    if "dias_semana" in h:
        campo("Días por semana", "%d (pediste %d, recomendados %d)" % (
            h["dias_semana"], h.get("dias_disponibles", 0), h.get("dias_recomendados", 0)))
        campo("Minutos por semana", h.get("minutos_semana", "?"))
    if "cardio_min" in h:
        campo("Cardio al final de la sesión", "%d min" % h["cardio_min"])

    restricciones = h.get("restriccion", [])
    advertencias = h.get("advertencia", [])
    if restricciones:
        subtitulo("3. Restricciones aplicadas")
        for codigo in restricciones:
            print("  - " + MENSAJES.get(codigo, codigo))
    if advertencias:
        subtitulo("4. Advertencias")
        for codigo in advertencias:
            print("  ! " + MENSAJES.get(codigo, codigo))

    rutina = armar_rutina(h)
    subtitulo("5. Rutina semanal (calentamiento 5-8 min y estiramiento al final)")
    if rutina is None:
        print("  Faltan datos para armar la rutina.")
        return
    for sesion in rutina["sesiones"]:
        print()
        print("  " + sesion["titulo"])
        for i, nombre in enumerate(sesion["ejercicios"], 1):
            print("     %d. %s" % (i, nombre))
        if sesion["cardio"]:
            print("     + Cardio: %s - %d min" % sesion["cardio"])
    print("\n  Distribuye los días dejando, si puedes, un día de descanso entre sesiones.")
    for grupo in rutina["sin_alternativas"]:
        print("\n  ! No hay ejercicios seguros del grupo '%s' con tu equipo y restricciones: "
              "consulta a un entrenador." % grupo)
    print("\n" + AVISO)


# ---------------------------------------------------------------------------
# Modos del programa
# ---------------------------------------------------------------------------

def crear_motor():
    return MotorInferencia(REGLAS, CALCULADOS, MULTIVALUADOS, PREGUNTAS)


def modo_adelante(motor):
    titulo("Recomendar una rutina (encadenamiento hacia adelante)")
    print("Responde la encuesta. El sistema parte de tus datos y aplica reglas hasta")
    print("concluir tu perfil y tu plan.")
    memoria = cuestionario(motor)
    motor.encadenamiento_adelante(memoria)
    mostrar_resultado(memoria)


def modo_atras(motor):
    titulo("Consulta puntual (encadenamiento hacia atrás)")
    print("Elige una pregunta. El sistema parte de la meta y solo te pregunta los datos")
    print("que necesita para demostrarla.\n")
    for i, (texto, _, _) in enumerate(METAS, 1):
        print("  %d) %s" % (i, texto))
    eleccion = input("\nOpción > ").strip()
    if not (eleccion.isdigit() and 1 <= int(eleccion) <= len(METAS)):
        print("Opción no válida.")
        return
    texto, atributo, valor = METAS[int(eleccion) - 1]
    memoria = motor.nueva_memoria()
    preguntar = lambda a, definicion, porque: leer_respuesta(definicion, porque)

    if valor is None:
        motor.obtener(memoria, atributo, preguntar)
        conclusion = memoria.valor(atributo)
        titulo("Respuesta")
        print("%s\n  -> %s = %s" % (texto, atributo, etiqueta(conclusion) if conclusion is not None else "no se pudo determinar"))
    else:
        demostrada = motor.demostrar(memoria, atributo, valor, preguntar)
        titulo("Respuesta")
        print("%s\n  -> %s" % (texto, "SÍ (%s = %s)" % (atributo, valor) if demostrada else "NO"))
        if demostrada and valor in MENSAJES:
            print("  " + MENSAJES[valor])

    hechas = memoria.preguntas_hechas
    print("\nDatos que hizo falta preguntar: %d de %d (%s)" % (
        len(hechas), len(PREGUNTAS), ", ".join(hechas) if hechas else "ninguno"))


def modo_demo(motor):
    titulo("Casos de demostración")
    nombres = list(CASOS_DEMO)
    for i, nombre in enumerate(nombres, 1):
        print("  %d) %s" % (i, nombre))
    eleccion = input("\nOpción > ").strip()
    if not (eleccion.isdigit() and 1 <= int(eleccion) <= len(nombres)):
        print("Opción no válida.")
        return
    nombre = nombres[int(eleccion) - 1]
    datos = CASOS_DEMO[nombre]
    subtitulo("Respuestas de la encuesta de " + nombre)
    memoria = motor.nueva_memoria()
    for atributo, definicion in PREGUNTAS.items():
        if atributo in datos:
            memoria.afirmar(atributo, datos[atributo])
            campo(NOMBRES_ATRIBUTOS[atributo], etiqueta(datos[atributo]))
    motor.encadenamiento_adelante(memoria)
    mostrar_resultado(memoria)


def menu():
    motor = crear_motor()
    titulo("Sistema experto de rutinas de ejercicio (prototipo)")
    print(AVISO)
    while True:
        print("\n  1) Recomendar una rutina (encuesta + encadenamiento hacia adelante)")
        print("  2) Consulta puntual (encadenamiento hacia atrás)")
        print("  3) Casos de demostración")
        print("  4) Salir")
        opcion = input("\nOpción > ").strip()
        if opcion == "1":
            modo_adelante(motor)
        elif opcion == "2":
            modo_atras(motor)
        elif opcion == "3":
            modo_demo(motor)
        elif opcion == "4":
            print("Hasta pronto.")
            return
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\nHasta pronto.")