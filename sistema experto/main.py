


from base_conocimiento import (REGLAS, CALCULADOS, MULTIVALUADOS, PREGUNTAS,
                               ETIQUETAS, NOMBRES_ATRIBUTOS, MENSAJES)
import re
import textwrap

from motor_inferencia import MotorInferencia
from generador_rutina import armar_rutina
from casos_demo import CASOS_DEMO
import estilo
from estilo import (col, caja, banner, titulo, subtitulo, campo, punto, parrafo, ayuda,
                    opcion, pedir, error, ACENTO, MORADO, VERDE, AMARILLO, ROJO, BLANCO, GRIS)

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

# Utilidades de presentación (el diseño vive en estilo.py)


def etiqueta(valor):
    """Texto amigable de un valor (código interno -> texto para el usuario)."""
    if isinstance(valor, (tuple, list)):
        return ", ".join(etiqueta(v) for v in valor) if valor else "Ninguna"
    if isinstance(valor, str):
        return ETIQUETAS.get(valor, valor.replace("_", " "))
    return str(valor)



# Entrada de datos


def minutos_de(texto):
    """Convierte una duración escrita a minutos: 90, 45 min, 1h, 1h 30, 1:30, 1.5 h, 2 horas 15 minutos."""
    t = texto.lower().strip().replace(",", ".")
    ayuda_formato = "Escribe minutos (ej. 45) u horas (ej. 1h 30, 1:30 o 1.5 h)."
    m = re.fullmatch(r"(\d+):(\d{1,2})", t)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hora|horas)(?:\s*(?:y\s*)?(\d+)\s*(?:m|min|mins|minuto|minutos)?)?", t)
    if m:
        return int(round(float(m.group(1)) * 60)) + int(m.group(2) or 0)
    m = re.fullmatch(r"(\d+)\s*(?:m|min|mins|minuto|minutos)?", t)
    if m:
        return int(m.group(1))
    raise ValueError(ayuda_formato)


def convertir(definicion, texto):
    """Convierte y valida una respuesta. Lanza ValueError con un mensaje claro."""
    tipo = definicion["tipo"]
    if tipo in ("entero", "decimal"):
        if definicion.get("duracion"):
            numero = minutos_de(texto)
            if not definicion["min"] <= numero <= definicion["max"]:
                raise ValueError("La duración debe estar entre %d min y %d min (%s h)." % (
                    definicion["min"], definicion["max"], definicion["max"] // 60))
            return numero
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
    if "ninguna" in elegidas:
        if len(elegidas) > 1:
            raise ValueError("«Ninguna» no se combina con otras opciones.")
        return ()
    return tuple(elegidas)


def leer_respuesta(definicion, porque=None, numero=None):
    """Hace una pregunta y repite hasta recibir una respuesta válida.
    Si se pasa 'porque', el usuario puede escribir ? para saber por qué se pregunta."""
    print()
    cabecera = col("Pregunta %d  " % numero, MORADO, negrita=True) if numero else ""
    print(cabecera + col(definicion["texto"], BLANCO, negrita=True))
    if definicion["tipo"] in ("opcion", "lista"):
        for i, valor in enumerate(definicion["opciones"], 1):
            opcion(i, etiqueta(valor))
        if definicion["tipo"] == "lista":
            ayuda("(varias separadas por coma; Enter = ninguna)")
    if porque:
        ayuda("(escribe ? para saber por qué te lo pregunto)")
    while True:
        texto = pedir().strip()
        if texto == "?" and porque:
            print()
            lineas = []
            for linea in porque:
                lineas.extend(textwrap.wrap(linea, estilo.ANCHO - 6, initial_indent=" ",
                                            subsequent_indent="   ") or [""])
            caja(lineas, color=AMARILLO, titulo="¿Por qué te pregunto esto?")
            continue
        try:
            return convertir(definicion, texto)
        except ValueError as problema:
            error(str(problema))


def cuestionario(motor):
    """Encuesta completa (modo hacia adelante). Devuelve la memoria con los datos."""
    memoria = motor.nueva_memoria()
    numero = 0
    for atributo, definicion in PREGUNTAS.items():
        condicion = definicion.get("solo_si")
        if condicion and not motor.cumple(memoria, condicion):
            continue                       # p. ej. no se pregunta el equipo si entrena en gimnasio
        numero += 1
        memoria.afirmar(atributo, leer_respuesta(definicion, numero=numero))
    return memoria


# Salida de resultados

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
    campo("Nivel de condición física", etiqueta(h.get("nivel", "?")), color=VERDE)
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
            punto(MENSAJES.get(codigo, codigo), "•", AMARILLO)
    if advertencias:
        subtitulo("4. Advertencias")
        for codigo in advertencias:
            punto(MENSAJES.get(codigo, codigo), "!", ROJO)

    rutina = armar_rutina(h)
    subtitulo("5. Rutina semanal (calentamiento 5-8 min y estiramiento al final)")
    if rutina is None:
        print("  " + col("Faltan datos para armar la rutina.", AMARILLO))
        return
    for sesion in rutina["sesiones"]:
        print()
        lineas = ["%s %s" % (col("%d." % i, ACENTO, negrita=True), nombre)
                  for i, nombre in enumerate(sesion["ejercicios"], 1)]
        if sesion["cardio"]:
            lineas.append(col("+ Cardio: %s - %d min" % sesion["cardio"], VERDE, negrita=True))
        caja(lineas, color=ACENTO, titulo=sesion["titulo"])
    print()
    parrafo("Distribuye los días dejando, si puedes, un día de descanso entre sesiones.", GRIS, sangria=2)
    for grupo in rutina["sin_alternativas"]:
        print()
        punto("No hay ejercicios seguros del grupo '%s' con tu equipo y restricciones: "
              "consulta a un entrenador." % grupo, "!", ROJO)
    print()
    caja(textwrap.wrap(AVISO, estilo.ANCHO - 4), color=GRIS, titulo="Aviso")



# Modos del programa


def crear_motor():
    return MotorInferencia(REGLAS, CALCULADOS, MULTIVALUADOS, PREGUNTAS)


def modo_adelante(motor):
    titulo("Recomendar una rutina (encadenamiento hacia adelante)")
    parrafo("Responde la encuesta. El sistema parte de tus datos y aplica reglas hasta "
            "concluir tu perfil y tu plan.", GRIS)
    memoria = cuestionario(motor)
    motor.encadenamiento_adelante(memoria)
    mostrar_resultado(memoria)


def modo_atras(motor):
    titulo("Consulta puntual (encadenamiento hacia atrás)")
    parrafo("Elige una pregunta. El sistema parte de la meta y solo te pregunta los datos "
            "que necesita para demostrarla.", GRIS)
    print()
    for i, (texto, _, _) in enumerate(METAS, 1):
        opcion(i, texto)
    print()
    eleccion = pedir().strip()
    if not (eleccion.isdigit() and 1 <= int(eleccion) <= len(METAS)):
        error("Opción no válida.")
        return
    texto, atributo, valor = METAS[int(eleccion) - 1]
    memoria = motor.nueva_memoria()
    contador = [0]

    def preguntar(a, definicion, porque):
        contador[0] += 1
        return leer_respuesta(definicion, porque, contador[0])

    if valor is None:
        motor.obtener(memoria, atributo, preguntar)
        conclusion = memoria.valor(atributo)
        titulo("Respuesta")
        print(col(texto, GRIS))
        print("  " + col("► " + atributo + " = ", ACENTO, negrita=True)
              + col(etiqueta(conclusion) if conclusion is not None else "no se pudo determinar",
                    VERDE, negrita=True))
    else:
        demostrada = motor.demostrar(memoria, atributo, valor, preguntar)
        titulo("Respuesta")
        print(col(texto, GRIS))
        if demostrada:
            print("  " + col("► SÍ (%s = %s)" % (atributo, valor), VERDE, negrita=True))
        else:
            print("  " + col("► NO", ROJO, negrita=True))
        if demostrada and valor in MENSAJES:
            punto(MENSAJES[valor], "•", AMARILLO)

    hechas = memoria.preguntas_hechas
    print()
    print(col("Datos que hizo falta preguntar: ", GRIS) + col("%d de %d" % (len(hechas), len(PREGUNTAS)), BLANCO, negrita=True)
          + col(" (%s)" % (", ".join(hechas) if hechas else "ninguno"), GRIS))


def modo_demo(motor):
    titulo("Casos de demostración")
    nombres = list(CASOS_DEMO)
    for i, nombre in enumerate(nombres, 1):
        opcion(i, nombre)
    print()
    eleccion = pedir().strip()
    if not (eleccion.isdigit() and 1 <= int(eleccion) <= len(nombres)):
        error("Opción no válida.")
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
    banner("SISTEMA EXPERTO DE RUTINAS DE EJERCICIO", "Prototipo académico")
    print()
    parrafo(AVISO, GRIS, tenue=True)
    while True:
        print()
        caja(["%s  Recomendar una rutina %s" % (col("1)", ACENTO, negrita=True), col("(encuesta + encadenamiento hacia adelante)", GRIS)),
              "%s  Consulta puntual %s" % (col("2)", ACENTO, negrita=True), col("(encadenamiento hacia atrás)", GRIS)),
              "%s  Casos de demostración" % col("3)", ACENTO, negrita=True),
              "%s  Salir" % col("4)", ROJO, negrita=True)],
             color=MORADO, titulo="Menú principal")
        print()
        opcion_menu = pedir().strip()
        if opcion_menu == "1":
            modo_adelante(motor)
        elif opcion_menu == "2":
            modo_atras(motor)
        elif opcion_menu == "3":
            modo_demo(motor)
        elif opcion_menu == "4":
            print(col("Hasta pronto.", ACENTO, negrita=True))
            return
        else:
            error("Opción no válida.")


if __name__ == "__main__":
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\n" + col("Hasta pronto.", ACENTO, negrita=True))