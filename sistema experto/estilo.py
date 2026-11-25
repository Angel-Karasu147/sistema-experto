# -*- coding: utf-8 -*-
"""
ESTILO - colores y recuadros para la consola (solo biblioteca estándar).

Usa códigos ANSI. En Windows 10/11 funcionan con Terminal, PowerShell y cmd.
Si la salida no es una terminal (por ejemplo, redirigida a un archivo) o existe
la variable NO_COLOR, el texto sale sin colores pero con el mismo orden.
"""

import os
import re
import sys
import textwrap

ANCHO = 76

# ---------------------------------------------------------------------------
# Activación de colores
# ---------------------------------------------------------------------------

try:                                   # que los símbolos se vean bien en Windows
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:                      # (también si no hay consola, p. ej. pythonw)
    pass

if os.name == "nt":                    # truco estándar: activa ANSI en la consola de Windows
    os.system("")

USAR_COLOR = (sys.stdout is not None
              and (sys.stdout.isatty() or "FORCE_COLOR" in os.environ)
              and "NO_COLOR" not in os.environ)

# Paleta (colores de 256 tonos)
ACENTO = 81      # celeste
MORADO = 141
VERDE = 114
AMARILLO = 214
ROJO = 203
BLANCO = 255
GRIS = 245

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def col(texto, color=None, negrita=False, tenue=False):
    """Devuelve el texto con color/estilo (o tal cual si no hay colores)."""
    if not USAR_COLOR:
        return str(texto)
    codigos = []
    if negrita:
        codigos.append("1")
    if tenue:
        codigos.append("2")
    if color is not None:
        codigos.append("38;5;%d" % color)
    if not codigos:
        return str(texto)
    return "\x1b[%sm%s\x1b[0m" % (";".join(codigos), texto)


def largo(texto):
    """Largo visible de un texto (sin contar los códigos de color)."""
    return len(_ANSI.sub("", texto))


def _relleno(texto, ancho):
    return texto + " " * max(0, ancho - largo(texto))


# ---------------------------------------------------------------------------
# Recuadros y títulos
# ---------------------------------------------------------------------------

def caja(lineas, color=ACENTO, titulo=None, ancho=ANCHO):
    """Dibuja un recuadro simple con un título opcional en el borde superior."""
    interior = ancho - 4
    if titulo:
        rotulo = " " + titulo + " "
        arriba = col("┌─", color) + col(rotulo, color, negrita=True) + col("─" * (ancho - 3 - len(rotulo)) + "┐", color)
    else:
        arriba = col("┌" + "─" * (ancho - 2) + "┐", color)
    print(arriba)
    for linea in lineas:
        print(col("│ ", color) + _relleno(linea, interior) + col(" │", color))
    print(col("└" + "─" * (ancho - 2) + "┘", color))


def banner(texto, subtitulo=None):
    """Cabecera grande de doble línea (para la portada)."""
    interior = ANCHO - 2
    print()
    print(col("╔" + "═" * interior + "╗", ACENTO))
    for linea, estilo in ((texto, dict(color=BLANCO, negrita=True)),
                          (subtitulo, dict(color=GRIS))):
        if linea is None:
            continue
        izq = (interior - len(linea)) // 2
        der = interior - len(linea) - izq
        print(col("║", ACENTO) + " " * izq + col(linea, **estilo) + " " * der + col("║", ACENTO))
    print(col("╚" + "═" * interior + "╝", ACENTO))


def titulo(texto):
    """Barra de título de pantalla."""
    print()
    print(col("═" * ANCHO, ACENTO))
    print(col(" " + texto.upper(), BLANCO, negrita=True))
    print(col("═" * ANCHO, ACENTO))


def subtitulo(texto):
    """Encabezado de sección."""
    print()
    print(col("▌ ", MORADO) + col(texto, MORADO, negrita=True))
    print(col("  " + "─" * (ANCHO - 2), GRIS, tenue=True))


def campo(nombre, valor, color=BLANCO):
    print("  " + col("%-30s" % (nombre + ":"), GRIS) + col(valor, color, negrita=True))


def punto(texto, simbolo="•", color=AMARILLO, sangria=4):
    """Elemento de lista con ajuste de línea."""
    prefijo = "  " + col(simbolo, color, negrita=True) + " "
    for i, parte in enumerate(textwrap.wrap(texto, ANCHO - sangria) or [""]):
        print((prefijo if i == 0 else " " * sangria) + parte)


def parrafo(texto, color=None, tenue=False, sangria=0):
    for parte in textwrap.wrap(texto, ANCHO - sangria) or [""]:
        print(" " * sangria + col(parte, color, tenue=tenue))


def ayuda(texto):
    """Texto de ayuda en gris, sangrado."""
    print("   " + col(texto, GRIS))


def opcion(numero, texto):
    print("   " + col("%d)" % numero, ACENTO, negrita=True) + " " + texto)


def pedir(simbolo="►"):
    """Muestra el indicador de entrada y lee una línea."""
    print(col(simbolo + " ", VERDE, negrita=True), end="", flush=True)
    return input()


def error(texto):
    print("   " + col("! " + texto, ROJO))

