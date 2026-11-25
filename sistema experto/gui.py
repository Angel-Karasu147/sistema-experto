# -*- coding: utf-8 -*-
"""
SISTEMA EXPERTO DE RUTINAS DE EJERCICIO - interfaz gráfica (tkinter)

Ejecutar:   python gui.py        (tkinter viene incluido con Python; no se instala nada)

Solo cambia la presentación: el razonamiento sigue en motor_inferencia.py,
las reglas en base_conocimiento.py y la rutina en generador_rutina.py.
La versión de consola sigue disponible en main.py.
"""

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from base_conocimiento import PREGUNTAS, NOMBRES_ATRIBUTOS, MENSAJES
from generador_rutina import armar_rutina
from casos_demo import CASOS_DEMO
from main import etiqueta, convertir, crear_motor, METAS, AVISO

# ---------------------------------------------------------------------------
# Paleta (modo oscuro)
# ---------------------------------------------------------------------------
BG = "#0f172a"
CARD = "#1e293b"
CARD2 = "#273449"
CARD_HOVER = "#2a3a54"
SEL_BG = "#173a55"
BORDE = "#334155"
TEXTO = "#e2e8f0"
SUAVE = "#94a3b8"
ACENTO = "#38bdf8"
ACENTO_HOVER = "#7dd3fc"
MORADO = "#a78bfa"
VERDE = "#4ade80"
AMARILLO = "#fbbf24"
ROJO = "#f87171"
OSCURO = "#0b1220"

FUENTE = "TkDefaultFont"     # se elige al abrir la ventana
ESCALA = 1.0                 # factor de pantalla (DPI)


def px(n):
    return int(round(n * ESCALA))


def fuente(tam, negrita=False, cursiva=False):
    estilo = " ".join(e for e, activo in (("bold", negrita), ("italic", cursiva)) if activo)
    return (FUENTE, tam, estilo) if estilo else (FUENTE, tam)


def elegir_fuente():
    disponibles = set(tkfont.families())
    for nombre in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "Ubuntu", "DejaVu Sans", "Arial"):
        if nombre in disponibles:
            return nombre
    return "TkDefaultFont"


class Cancelado(Exception):
    """El usuario salió de una consulta a la mitad."""


# ---------------------------------------------------------------------------
# Piezas visuales reutilizables
# ---------------------------------------------------------------------------

def rect_redondeado(canvas, x1, y1, x2, y2, r, **opciones):
    puntos = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
              x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(puntos, smooth=True, **opciones)


def txt(master, texto, tam=11, negrita=False, color=None, bg=None, ajustar=True,
        cursiva=False, justify="left", anchor="w"):
    """Etiqueta de texto; si 'ajustar', el texto se parte en líneas según el ancho disponible."""
    etiqueta_tk = tk.Label(master, text=texto, font=fuente(tam, negrita, cursiva),
                           fg=color or TEXTO, bg=bg or str(master.cget("bg")),
                           justify=justify, anchor=anchor)
    if ajustar:
        ancho_actual = [0]               # (no se usa cget: en Windows devuelve un objeto Tcl)

        def al_cambiar_tamano(evento, lb=etiqueta_tk):
            if evento.width > 20 and ancho_actual[0] != evento.width:
                ancho_actual[0] = evento.width
                lb.configure(wraplength=evento.width)
        etiqueta_tk.bind("<Configure>", al_cambiar_tamano)
    return etiqueta_tk


def descendientes(widget):
    for hijo in widget.winfo_children():
        yield hijo
        for nieto in descendientes(hijo):
            yield nieto


def activar_clic(raiz, comando, normal=CARD, hover=CARD_HOVER):
    """Hace clicable una tarjeta completa (con efecto al pasar el mouse)."""
    widgets = [raiz] + list(descendientes(raiz))

    def pintar(desde, hasta):
        for w in widgets:
            try:
                if str(w.cget("bg")) == desde:
                    w.configure(bg=hasta)
            except tk.TclError:
                pass

    def entrar(_):
        pintar(normal, hover)
        raiz.configure(highlightbackground=ACENTO)

    def salir(_):
        x, y = raiz.winfo_pointerxy()
        bajo = raiz.winfo_containing(x, y)
        if bajo is not None and (bajo is raiz or str(bajo).startswith(str(raiz) + ".")):
            return
        pintar(hover, normal)
        raiz.configure(highlightbackground=BORDE)

    for w in widgets:
        w.bind("<Button-1>", lambda e: comando())
        w.bind("<Enter>", entrar)
        w.bind("<Leave>", salir)
        try:
            w.configure(cursor="hand2")
        except tk.TclError:
            pass


def tarjeta(master, franja=None, bg=CARD):
    """Tarjeta con borde fino y franja de color opcional a la izquierda.
    Devuelve (marco_exterior, interior): se empaqueta el exterior y se llena el interior."""
    exterior = tk.Frame(master, bg=bg, highlightthickness=1, highlightbackground=BORDE)
    if franja:
        tk.Frame(exterior, bg=franja, width=px(5)).pack(side="left", fill="y")
    interior = tk.Frame(exterior, bg=bg)
    interior.pack(side="left", fill="both", expand=True, padx=18, pady=14)
    return exterior, interior


def filas(padre, pares, bg=CARD):
    """Pares 'nombre: valor' alineados en dos columnas."""
    rejilla = tk.Frame(padre, bg=bg)
    rejilla.pack(fill="x")
    rejilla.grid_columnconfigure(1, weight=1)
    for i, (nombre, valor) in enumerate(pares):
        txt(rejilla, nombre, 10, color=SUAVE, bg=bg, ajustar=False).grid(
            row=i, column=0, sticky="nw", pady=3, padx=(0, 16))
        txt(rejilla, str(valor), 10, True, bg=bg).grid(row=i, column=1, sticky="ew", pady=3)
    return rejilla


def vinetas(padre, mensajes, color, bg=CARD):
    for mensaje in mensajes:
        fila = tk.Frame(padre, bg=bg)
        fila.pack(fill="x", pady=3)
        tk.Label(fila, text="•", font=fuente(12, True), fg=color, bg=bg).pack(side="left", anchor="n", padx=(0, 8))
        txt(fila, mensaje, 10, bg=bg).pack(side="left", fill="x", expand=True)


class Boton(tk.Canvas):
    """Botón redondeado con efecto al pasar el mouse."""
    ESTILOS = {
        "primario": dict(fondo=ACENTO, hover=ACENTO_HOVER, texto=OSCURO, borde=ACENTO),
        "secundario": dict(fondo=CARD, hover=CARD_HOVER, texto=TEXTO, borde=BORDE),
        "fantasma": dict(fondo=None, hover=CARD, texto=SUAVE, borde=None),
    }

    def __init__(self, master, texto, comando, estilo="primario", ancho=0, alto=44, bg=BG):
        medida = tkfont.Font(font=fuente(11, True))
        self.w = max(px(ancho), medida.measure(texto) + px(44))
        self.h = px(alto)
        super().__init__(master, width=self.w, height=self.h, bg=bg,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.texto, self.comando, self.estilo, self.fondo_pagina = texto, comando, estilo, bg
        self.encima = False
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<ButtonRelease-1>", self._soltar)
        self.dibujar()

    def _hover(self, valor):
        self.encima = valor
        self.dibujar()

    def _soltar(self, evento):
        if 0 <= evento.x <= self.w and 0 <= evento.y <= self.h:
            self.comando()

    def dibujar(self):
        e = self.ESTILOS[self.estilo]
        self.delete("all")
        relleno = e["hover"] if self.encima else (e["fondo"] or self.fondo_pagina)
        rect_redondeado(self, 1, 1, self.w - 1, self.h - 1, px(12), fill=relleno,
                        outline=e["borde"] or relleno, width=1)
        self.create_text(self.w / 2, self.h / 2, text=self.texto, fill=e["texto"], font=fuente(11, True))


class OpcionTarjeta(tk.Frame):
    """Opción seleccionable (círculo si es una sola; casilla si son varias)."""

    def __init__(self, master, texto, codigo, multiple, seleccionada, al_cambiar):
        super().__init__(master, bg=CARD2, highlightthickness=2, highlightbackground=BORDE, cursor="hand2")
        self.codigo, self.multiple, self.sel, self.al_cambiar = codigo, multiple, seleccionada, al_cambiar
        self.indicador = tk.Canvas(self, width=px(24), height=px(24), bg=CARD2,
                                   highlightthickness=0, bd=0, cursor="hand2")
        self.indicador.pack(side="left", padx=(14, 10), pady=14)
        self.texto = txt(self, texto, 12, bg=CARD2)
        self.texto.pack(side="left", fill="x", expand=True, padx=(0, 14))
        self.texto.configure(cursor="hand2")
        for w in (self, self.indicador, self.texto):
            w.bind("<Button-1>", self._clic)
            w.bind("<Enter>", lambda e: self.pintar(True))
            w.bind("<Leave>", lambda e: self.pintar(False))
        self.pintar()

    def _clic(self, _):
        self.sel = (not self.sel) if self.multiple else True
        self.pintar()
        self.al_cambiar(self)

    def pintar(self, encima=False):
        fondo = SEL_BG if self.sel else (CARD_HOVER if encima else CARD2)
        self.configure(bg=fondo, highlightbackground=ACENTO if self.sel else BORDE)
        self.texto.configure(bg=fondo)
        c, s = self.indicador, px(24)
        c.configure(bg=fondo)
        c.delete("all")
        if self.multiple:
            rect_redondeado(c, 2, 2, s - 2, s - 2, px(6), fill=ACENTO if self.sel else fondo,
                            outline=ACENTO if self.sel else SUAVE, width=2)
            if self.sel:
                c.create_line(px(6), px(12), px(10), px(17), px(18), px(7), fill=OSCURO,
                              width=px(3), capstyle="round", joinstyle="round")
        else:
            c.create_oval(2, 2, s - 2, s - 2, outline=ACENTO if self.sel else SUAVE, width=2)
            if self.sel:
                c.create_oval(px(7), px(7), s - px(7), s - px(7), fill=ACENTO, outline=ACENTO)


class Progreso(tk.Canvas):
    """Barra de progreso redondeada."""

    def __init__(self, master, fraccion=0.0, color=ACENTO, bg=BG):
        super().__init__(master, height=px(10), bg=bg, highlightthickness=0, bd=0)
        self.fraccion, self.color = fraccion, color
        self.bind("<Configure>", lambda e: self.dibujar())

    def dibujar(self):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("all")
        rect_redondeado(self, 0, 0, w, h, h // 2, fill=BORDE, outline=BORDE)
        ancho = max(h, int(w * self.fraccion))
        if self.fraccion > 0:
            rect_redondeado(self, 0, 0, ancho, h, h // 2, fill=self.color, outline=self.color)


class Desplazable(tk.Frame):
    """Zona con barra de desplazamiento vertical (rueda del mouse incluida)."""

    def __init__(self, master, bg=BG):
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=px(20))
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="Oscuro.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.interior = tk.Frame(self.canvas, bg=bg)
        self.ventana = self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.interior.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.ventana, width=e.width))


# ---------------------------------------------------------------------------
# Aplicación
# ---------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        global FUENTE, ESCALA
        super().__init__()
        ESCALA = max(1.0, self.winfo_fpixels("1i") / 96.0)
        FUENTE = elegir_fuente()
        self.title("Sistema experto de rutinas de ejercicio")
        self.configure(bg=BG)
        ancho_pantalla, alto_pantalla = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(px(1060), ancho_pantalla - 80), min(px(800), alto_pantalla - 100)
        self.geometry("%dx%d+%d+%d" % (w, h, (ancho_pantalla - w) // 2, max(0, (alto_pantalla - h) // 3)))
        self.minsize(min(px(880), w), min(px(620), h))

        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("Oscuro.Vertical.TScrollbar", background=CARD2, troughcolor=BG, bordercolor=BG,
                         lightcolor=CARD2, darkcolor=CARD2, arrowcolor=SUAVE, relief="flat")
        estilo.map("Oscuro.Vertical.TScrollbar", background=[("active", BORDE)])

        self.motor = crear_motor()
        self.respuestas = {}
        self.desplazable = None
        self._al_enter = None
        self._espera = None          # variable de Tk mientras una consulta espera una respuesta
        self._cancelado = False

        self._cabecera()
        self.cuerpo = tk.Frame(self, bg=BG)
        self.cuerpo.pack(fill="both", expand=True)

        self.bind("<Return>", lambda e: self._al_enter and self._al_enter())
        for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(evento, self._rueda)
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.menu()

    # ----- estructura general ------------------------------------------------

    def _cabecera(self):
        barra = tk.Frame(self, bg=CARD, highlightthickness=1, highlightbackground=BORDE)
        barra.pack(fill="x")
        interior = tk.Frame(barra, bg=CARD)
        interior.pack(fill="x", padx=px(28), pady=10)
        logo = tk.Canvas(interior, width=px(48), height=px(32), bg=CARD, highlightthickness=0)
        logo.pack(side="left")
        for x1, y1, x2, y2 in ((10, 14, 38, 18), (6, 6, 12, 26), (36, 6, 42, 26), (1, 10, 6, 22), (42, 10, 47, 22)):
            rect_redondeado(logo, px(x1), px(y1), px(x2), px(y2), px(2), fill=ACENTO, outline=ACENTO)
        textos = tk.Frame(interior, bg=CARD)
        textos.pack(side="left", padx=14)
        txt(textos, "Sistema Experto", 15, True, bg=CARD, ajustar=False).pack(anchor="w")
        txt(textos, "Rutinas de ejercicio para adolescentes y adultos jóvenes", 9, color=SUAVE,
            bg=CARD, ajustar=False).pack(anchor="w")
        self.btn_inicio = Boton(interior, "Inicio", self.ir_inicio, "fantasma", alto=38, bg=CARD)

    def mostrar_inicio(self, visible):
        if visible:
            self.btn_inicio.pack(side="right")
        else:
            self.btn_inicio.pack_forget()

    def limpiar(self):
        for hijo in self.cuerpo.winfo_children():
            hijo.destroy()
        self.desplazable = None
        self._al_enter = None

    def pagina(self, ancho_horizontal=56, arriba=28):
        marco = tk.Frame(self.cuerpo, bg=BG)
        marco.pack(fill="both", expand=True, padx=px(ancho_horizontal), pady=px(arriba))
        return marco

    def _rueda(self, evento):
        d = self.desplazable
        if d is None or d.canvas.yview() == (0.0, 1.0):
            return
        if evento.num == 4:
            paso = -3
        elif evento.num == 5:
            paso = 3
        else:
            paso = -3 if evento.delta > 0 else 3
        d.canvas.yview_scroll(paso, "units")

    def ir_inicio(self):
        self._cancelar_espera()
        self.menu()

    def cerrar(self):
        self._cancelar_espera()
        self.destroy()

    def _cancelar_espera(self):
        if self._espera is not None:
            self._cancelado = True
            self._espera.set("cancelado")

    # ----- menú --------------------------------------------------------------

    def menu(self):
        self.limpiar()
        self.mostrar_inicio(False)
        marco = self.pagina(56, 34)
        txt(marco, "Tu rutina de ejercicio,", 30, True).pack(fill="x")
        txt(marco, "a tu medida.", 30, True, color=ACENTO).pack(fill="x")
        txt(marco, "Responde unas preguntas y el sistema experto razona con sus reglas para recomendarte "
                   "un plan semanal seguro, según tu nivel, tus lesiones y tu tiempo.",
            12, color=SUAVE).pack(fill="x", pady=(10, 26))

        rejilla = tk.Frame(marco, bg=BG)
        rejilla.pack(fill="x")
        opciones = (
            ("1", "Recomendar una rutina",
             "Responde una encuesta corta y recibe tu plan semanal completo.",
             "Encadenamiento hacia adelante", ACENTO, self.iniciar_encuesta),
            ("2", "Consulta puntual",
             "Elige una duda concreta; el sistema solo te pregunta lo que necesita.",
             "Encadenamiento hacia atrás", MORADO, self.elegir_consulta),
            ("3", "Casos de demostración",
             "Prueba el sistema con personas ficticias que ya tienen sus datos cargados.",
             "%d casos listos" % len(CASOS_DEMO), VERDE, self.elegir_demo),
        )
        for columna, (num, titulo, descripcion, etiqueta_tarjeta, color, comando) in enumerate(opciones):
            rejilla.grid_columnconfigure(columna, weight=1, uniform="menu")
            ext = tk.Frame(rejilla, bg=CARD, highlightthickness=2, highlightbackground=BORDE)
            ext.grid(row=0, column=columna, sticky="nsew", padx=8)
            interior = tk.Frame(ext, bg=CARD)
            interior.pack(fill="both", expand=True, padx=20, pady=20)
            insignia = tk.Canvas(interior, width=px(44), height=px(44), bg=CARD, highlightthickness=0)
            insignia.pack(anchor="w")
            insignia.create_oval(2, 2, px(44) - 2, px(44) - 2, fill=color, outline=color)
            insignia.create_text(px(22), px(22), text=num, fill=OSCURO, font=fuente(15, True))
            txt(interior, titulo, 15, True).pack(fill="x", pady=(14, 6))
            txt(interior, descripcion, 10, color=SUAVE).pack(fill="x")
            tk.Label(interior, text=" " + etiqueta_tarjeta + " ", font=fuente(9, True), fg=color, bg=BG,
                     padx=6, pady=3).pack(anchor="w", pady=(16, 10))
            txt(interior, "Empezar  →", 11, True, color=color, ajustar=False).pack(anchor="w")
            activar_clic(ext, comando)

        txt(marco, AVISO, 9, color=SUAVE, cursiva=True).pack(side="bottom", fill="x", pady=(10, 0))

    # ----- listas (consulta puntual / demos) ------------------------------------

    def pantalla_lista(self, titulo, subtitulo, items, al_elegir, color):
        self.limpiar()
        self.mostrar_inicio(True)
        marco = self.pagina(120, 28)
        txt(marco, titulo, 24, True).pack(fill="x")
        txt(marco, subtitulo, 11, color=SUAVE).pack(fill="x", pady=(4, 20))
        for i, (principal, detalle) in enumerate(items):
            ext = tk.Frame(marco, bg=CARD, highlightthickness=2, highlightbackground=BORDE)
            ext.pack(fill="x", pady=5)
            interior = tk.Frame(ext, bg=CARD)
            interior.pack(fill="x", padx=18, pady=14)
            insignia = tk.Canvas(interior, width=px(36), height=px(36), bg=CARD, highlightthickness=0)
            insignia.pack(side="left")
            insignia.create_oval(2, 2, px(36) - 2, px(36) - 2, fill=color, outline=color)
            insignia.create_text(px(18), px(18), text=str(i + 1), fill=OSCURO, font=fuente(12, True))
            textos = tk.Frame(interior, bg=CARD)
            textos.pack(side="left", fill="x", expand=True, padx=16)
            txt(textos, principal, 12, True).pack(fill="x")
            if detalle:
                txt(textos, detalle, 10, color=SUAVE).pack(fill="x")
            txt(interior, "→", 16, True, color=color, ajustar=False).pack(side="right")
            activar_clic(ext, lambda i=i: al_elegir(i))

    def elegir_consulta(self):
        self.pantalla_lista("Consulta puntual",
                            "Elige tu duda. El sistema parte de la meta y solo te pregunta los datos que necesita.",
                            [(texto, "") for texto, _, _ in METAS], self.consulta_atras, MORADO)

    def elegir_demo(self):
        nombres = list(CASOS_DEMO)
        items = []
        for nombre in nombres:
            principal, _, resto = nombre.partition(" (")
            items.append((principal, resto.rstrip(")")))
        self.pantalla_lista("Casos de demostración",
                            "Personas ficticias con sus respuestas ya cargadas. Elige una para ver el resultado.",
                            items, lambda i: self.ver_demo(nombres[i]), VERDE)

    # ----- pantalla de pregunta ------------------------------------------------

    def pantalla_pregunta(self, definicion, numero, total, inicial, al_siguiente,
                          al_atras=None, porque=None, ultimo=False, insignia=None):
        self.limpiar()
        self.mostrar_inicio(True)
        marco = self.pagina(110, 26)

        if total:
            barra = Progreso(marco, (numero - 1) / float(total))
            barra.pack(fill="x", pady=(0, 14))
            leyenda = "PREGUNTA %d DE %d" % (numero, total)
        else:
            leyenda = "PREGUNTA %d" % numero
        encabezado = tk.Frame(marco, bg=BG)
        encabezado.pack(fill="x", pady=(0, 10))
        txt(encabezado, leyenda, 9, True, color=ACENTO, ajustar=False).pack(side="left")
        if insignia:
            txt(encabezado, insignia, 9, color=SUAVE, ajustar=False).pack(side="right")

        ext, card = tarjeta(marco, franja=ACENTO)
        ext.pack(fill="x")
        texto = definicion["texto"]
        if texto.startswith("PRUEBA") and " - " in texto:
            etiqueta_prueba, texto = texto.split(" - ", 1)
            txt(card, etiqueta_prueba, 9, True, color=MORADO).pack(fill="x", pady=(0, 4))
        txt(card, texto, 18, True).pack(fill="x")

        tipo = definicion["tipo"]
        zona = tk.Frame(card, bg=CARD)
        zona.pack(fill="x", pady=(18, 4))
        mensaje = txt(card, "", 10, color=ROJO)

        if tipo in ("entero", "decimal"):
            txt(zona, "Valor entre %s y %s" % (definicion["min"], definicion["max"]), 10, color=SUAVE).pack(
                fill="x", pady=(0, 8))
            borde = tk.Frame(zona, bg=BORDE)
            borde.pack(anchor="w")
            entrada = tk.Entry(borde, font=fuente(20), bg=CARD2, fg=TEXTO, insertbackground=ACENTO, relief="flat",
                               bd=0, highlightthickness=0, width=10, selectbackground=ACENTO,
                               selectforeground=OSCURO)
            entrada.pack(padx=2, pady=2, ipadx=14, ipady=10)
            entrada.bind("<FocusIn>", lambda e: borde.configure(bg=ACENTO))
            entrada.bind("<FocusOut>", lambda e: borde.configure(bg=BORDE))
            if inicial is not None:
                entrada.insert(0, str(inicial))
            entrada.focus_set()
            entrada.select_range(0, "end")
            leer = lambda: entrada.get().strip()
        else:
            multiple = tipo == "lista"
            elegidos = set(inicial) if multiple and inicial else ({inicial} if inicial else set())
            if multiple:
                txt(zona, "Puedes marcar varias. Si no aplica ninguna, déjalo sin marcar.", 10, color=SUAVE).pack(
                    fill="x", pady=(0, 10))
            rejilla = tk.Frame(zona, bg=CARD)
            rejilla.pack(fill="x")
            tarjetas = []

            def cambio(tocada):
                if not multiple:
                    for t in tarjetas:
                        if t is not tocada and t.sel:
                            t.sel = False
                            t.pintar()

            for i, codigo in enumerate(definicion["opciones"]):
                rejilla.grid_columnconfigure(i % 2, weight=1, uniform="op")
                t = OpcionTarjeta(rejilla, etiqueta(codigo), codigo, multiple, codigo in elegidos, cambio)
                t.grid(row=i // 2, column=i % 2, sticky="nsew", padx=5, pady=5)
                tarjetas.append(t)

            def leer():
                marcadas = [t.codigo for t in tarjetas if t.sel]
                if not multiple and not marcadas:
                    raise ValueError("Elige una opción para continuar.")
                return ",".join(marcadas)

        mensaje.pack(fill="x", pady=(8, 0))

        panel = {"visible": False, "marco": None}

        def alternar_porque():
            if panel["visible"]:
                panel["marco"].destroy()
                panel["visible"] = False
                return
            ext_p, interior_p = tarjeta(marco, franja=AMARILLO, bg=CARD2)
            ext_p.pack(fill="x", pady=(12, 0), before=botones)
            txt(interior_p, "¿Por qué te pregunto esto?", 11, True, color=AMARILLO, bg=CARD2).pack(fill="x", pady=(0, 6))
            for linea in porque:
                txt(interior_p, linea, 9, color=TEXTO, bg=CARD2).pack(fill="x", pady=1)
            panel["marco"], panel["visible"] = ext_p, True

        def enviar():
            try:
                valor = convertir(definicion, leer())
            except ValueError as problema:
                mensaje.configure(text="⚠  " + str(problema))
                return
            al_siguiente(valor)

        botones = tk.Frame(marco, bg=BG)
        botones.pack(fill="x", pady=(18, 0))
        if al_atras:
            Boton(botones, "←  Atrás", al_atras, "secundario").pack(side="left")
        if porque:
            Boton(botones, "¿Por qué me preguntan esto?", alternar_porque, "fantasma").pack(side="left", padx=(8, 0))
        Boton(botones, "Ver resultado  →" if ultimo else "Siguiente  →", enviar, "primario", ancho=170).pack(side="right")
        self._al_enter = enviar

    # ----- modo 1: encuesta (hacia adelante) --------------------------------------

    def aplica(self, clave):
        condicion = PREGUNTAS[clave].get("solo_si")
        if not condicion:
            return True
        memoria = self.motor.nueva_memoria()
        if condicion[0] not in self.respuestas:
            return True
        memoria.afirmar(condicion[0], self.respuestas[condicion[0]])
        return self.motor.cumple(memoria, condicion)

    def iniciar_encuesta(self):
        self.respuestas = {}
        self.encuesta(0)

    def encuesta(self, i):
        claves = list(PREGUNTAS)
        while i < len(claves) and not self.aplica(claves[i]):
            i += 1
        if i >= len(claves):
            return self.terminar_encuesta()
        clave = claves[i]
        numero = sum(1 for k in claves[:i] if self.aplica(k)) + 1
        total = sum(1 for k in claves if self.aplica(k))

        def siguiente(valor):
            self.respuestas[clave] = valor
            self.encuesta(i + 1)

        def atras():
            j = i - 1
            while j >= 0 and not self.aplica(claves[j]):
                j -= 1
            self.menu() if j < 0 else self.encuesta(j)

        ultimo = not any(self.aplica(k) for k in claves[i + 1:])
        self.pantalla_pregunta(PREGUNTAS[clave], numero, total, self.respuestas.get(clave),
                               siguiente, atras, ultimo=ultimo)

    def terminar_encuesta(self):
        memoria = self.motor.nueva_memoria()
        for clave in PREGUNTAS:
            if clave in self.respuestas and self.aplica(clave):
                memoria.afirmar(clave, self.respuestas[clave])
        self.motor.encadenamiento_adelante(memoria)
        self.pantalla_resultado(memoria, "Tu plan personalizado",
                                "Calculado con las reglas del sistema experto a partir de tus respuestas.",
                                otra=("Hacer otra encuesta", self.iniciar_encuesta))

    # ----- modo 2: consulta puntual (hacia atrás) ---------------------------------

    def consulta_atras(self, indice):
        texto, atributo, valor = METAS[indice]
        memoria = self.motor.nueva_memoria()
        contador = [0]
        self._cancelado = False

        def preguntar(a, definicion, porque):
            contador[0] += 1
            var = tk.StringVar(self)
            resultado = {}

            def listo(v):
                resultado["valor"] = v
                var.set("ok")

            self.pantalla_pregunta(definicion, contador[0], None, None, listo, None, porque=porque,
                                   insignia="Solo te pregunto lo necesario")
            self._espera = var
            try:
                self.wait_variable(var)
            except tk.TclError:
                raise Cancelado()
            finally:
                self._espera = None
            if self._cancelado:
                raise Cancelado()
            return resultado["valor"]

        try:
            if valor is None:
                self.motor.obtener(memoria, atributo, preguntar)
                resultado = memoria.valor(atributo)
            else:
                resultado = self.motor.demostrar(memoria, atributo, valor, preguntar)
        except (Cancelado, tk.TclError):
            return
        self.pantalla_respuesta(texto, atributo, valor, resultado, memoria)

    def pantalla_respuesta(self, pregunta, atributo, valor, resultado, memoria):
        self.limpiar()
        self.mostrar_inicio(True)
        marco = self.pagina(110, 28)
        txt(marco, "RESPUESTA", 9, True, color=MORADO, ajustar=False).pack(anchor="w", pady=(0, 8))
        franja_color = VERDE if (resultado and valor is not None) or (valor is None and resultado is not None) else ROJO
        ext, card = tarjeta(marco, franja=franja_color)
        ext.pack(fill="x")
        txt(card, pregunta, 13, color=SUAVE).pack(fill="x")
        if valor is None:
            nombre = NOMBRES_ATRIBUTOS.get(atributo, atributo)
            principal = etiqueta(resultado) if resultado is not None else "No se pudo determinar"
            txt(card, nombre, 10, color=SUAVE).pack(fill="x", pady=(14, 0))
            txt(card, principal, 30, True, color=VERDE if resultado is not None else AMARILLO).pack(fill="x")
        else:
            txt(card, "SÍ" if resultado else "NO", 40, True, color=VERDE if resultado else ROJO).pack(
                fill="x", pady=(10, 0))
            if resultado and valor in MENSAJES:
                txt(card, MENSAJES[valor], 11).pack(fill="x", pady=(4, 0))

        hechas = memoria.preguntas_hechas
        ext2, card2 = tarjeta(marco, franja=ACENTO)
        ext2.pack(fill="x", pady=(14, 0))
        txt(card2, "Datos que hizo falta preguntar: %d de %d" % (len(hechas), len(PREGUNTAS)), 12, True).pack(fill="x")
        Progreso(card2, len(hechas) / float(len(PREGUNTAS)), MORADO, bg=CARD).pack(fill="x", pady=10)
        txt(card2, ", ".join(NOMBRES_ATRIBUTOS.get(h, h) for h in hechas) if hechas else
            "Ninguno: el sistema lo dedujo con lo que ya sabía.", 10, color=SUAVE).pack(fill="x")

        botones = tk.Frame(marco, bg=BG)
        botones.pack(fill="x", pady=(22, 0))
        Boton(botones, "Volver al menú", self.menu, "secundario").pack(side="left")
        Boton(botones, "Otra consulta", self.elegir_consulta, "primario").pack(side="right")

    # ----- modo 3: casos de demostración -------------------------------------------

    def ver_demo(self, nombre):
        datos = CASOS_DEMO[nombre]
        memoria = self.motor.nueva_memoria()
        for atributo in PREGUNTAS:
            if atributo in datos:
                memoria.afirmar(atributo, datos[atributo])
        self.motor.encadenamiento_adelante(memoria)
        principal, _, resto = nombre.partition(" (")
        self.pantalla_resultado(memoria, principal, resto.rstrip(")"), datos=datos,
                                otra=("Ver otro caso", self.elegir_demo))

    # ----- resultado completo -----------------------------------------------------------

    def pantalla_resultado(self, memoria, titulo, subtitulo, datos=None, otra=None):
        h = memoria.hechos
        self.limpiar()
        self.mostrar_inicio(True)
        self.desplazable = Desplazable(self.cuerpo)
        self.desplazable.pack(fill="both", expand=True)
        marco = tk.Frame(self.desplazable.interior, bg=BG)
        marco.pack(fill="x", padx=px(48), pady=px(24))

        txt(marco, titulo, 26, True).pack(fill="x")
        txt(marco, subtitulo, 11, color=SUAVE).pack(fill="x", pady=(2, 18))

        # --- resumen en cuatro números
        fila = tk.Frame(marco, bg=BG)
        fila.pack(fill="x")
        resumen = (("NIVEL", etiqueta(h.get("nivel", "—")), VERDE),
                   ("INTENSIDAD", etiqueta(h.get("intensidad", "—")).capitalize(), ACENTO),
                   ("DÍAS POR SEMANA", str(h.get("dias_semana", "—")), MORADO),
                   ("MINUTOS POR SEMANA", str(h.get("minutos_semana", "—")), AMARILLO))
        for c, (nombre, valor, color) in enumerate(resumen):
            fila.grid_columnconfigure(c, weight=1, uniform="resumen")
            ext, interior = tarjeta(fila)
            ext.grid(row=0, column=c, sticky="nsew", padx=5)
            txt(interior, nombre, 8, True, color=SUAVE).pack(fill="x")
            txt(interior, valor, 20, True, color=color).pack(fill="x", pady=(4, 0))

        # --- datos de la encuesta (solo en los casos de demostración)
        if datos:
            ext, interior = tarjeta(marco, franja=MORADO)
            ext.pack(fill="x", pady=(14, 0))
            txt(interior, "Respuestas de la encuesta", 12, True, color=MORADO).pack(fill="x", pady=(0, 8))
            rejilla = tk.Frame(interior, bg=CARD)
            rejilla.pack(fill="x")
            pares = [(NOMBRES_ATRIBUTOS[a], etiqueta(datos[a])) for a in PREGUNTAS if a in datos]
            for i, (nombre, valor) in enumerate(pares):
                rejilla.grid_columnconfigure(i % 3, weight=1, uniform="datos")
                celda = tk.Frame(rejilla, bg=CARD)
                celda.grid(row=i // 3, column=i % 3, sticky="nw", pady=4, padx=(0, 10))
                txt(celda, nombre, 9, color=SUAVE).pack(fill="x")
                txt(celda, valor, 10, True).pack(fill="x")

        # --- perfil y plan, lado a lado
        dos = tk.Frame(marco, bg=BG)
        dos.pack(fill="x", pady=(14, 0))
        dos.grid_columnconfigure(0, weight=1, uniform="dos")
        dos.grid_columnconfigure(1, weight=1, uniform="dos")

        perfil = []
        if "imc" in h:
            perfil.append(("IMC", "%s (%s)" % (h["imc"], etiqueta(h.get("categoria_imc", "?")))))
        perfil.append(("Grupo de edad", etiqueta(h.get("grupo_edad", "?"))))
        for atributo, prueba in (("sentadillas", "f_sentadillas"), ("lagartijas", "f_lagartijas"),
                                 ("abdominales", "f_abdominales")):
            if atributo in h:
                perfil.append(("Prueba de " + atributo, "%s  →  %s" % (h[atributo], h.get(prueba, "medio"))))
        perfil.append(("Nivel de condición", etiqueta(h.get("nivel", "?"))))
        perfil.append(("Lesiones", etiqueta(h.get("lesion", ()))))
        perfil.append(("Enfermedades", etiqueta(h.get("enfermedad", ()))))
        ext, interior = tarjeta(dos, franja=ACENTO)
        ext.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        txt(interior, "Perfil del usuario", 13, True, color=ACENTO).pack(fill="x", pady=(0, 8))
        filas(interior, perfil)

        plan = [(NOMBRES_ATRIBUTOS[a], etiqueta(h[a])) for a in
                ("enfoque", "intensidad", "estructura", "formato", "esquema") if a in h]
        if "dias_semana" in h:
            plan.append(("Días por semana", "%d (pediste %d, recomendados %d)" % (
                h["dias_semana"], h.get("dias_disponibles", 0), h.get("dias_recomendados", 0))))
            plan.append(("Minutos por semana", h.get("minutos_semana", "?")))
        if "cardio_min" in h:
            plan.append(("Cardio al final", "%d min" % h["cardio_min"]))
        ext, interior = tarjeta(dos, franja=MORADO)
        ext.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        txt(interior, "Plan recomendado", 13, True, color=MORADO).pack(fill="x", pady=(0, 8))
        filas(interior, plan)

        # --- restricciones y advertencias
        restricciones = h.get("restriccion", [])
        advertencias = h.get("advertencia", [])
        if restricciones:
            ext, interior = tarjeta(marco, franja=AMARILLO)
            ext.pack(fill="x", pady=(14, 0))
            txt(interior, "Restricciones aplicadas", 13, True, color=AMARILLO).pack(fill="x", pady=(0, 6))
            vinetas(interior, [MENSAJES.get(c, c) for c in restricciones], AMARILLO)
        if advertencias:
            ext, interior = tarjeta(marco, franja=ROJO)
            ext.pack(fill="x", pady=(14, 0))
            txt(interior, "Advertencias", 13, True, color=ROJO).pack(fill="x", pady=(0, 6))
            vinetas(interior, [MENSAJES.get(c, c) for c in advertencias], ROJO)

        # --- rutina semanal
        rutina = armar_rutina(h)
        txt(marco, "Rutina semanal", 20, True).pack(fill="x", pady=(26, 0))
        txt(marco, "Calentamiento de 5 a 8 minutos al inicio y estiramiento al final. "
                   "Si puedes, deja un día de descanso entre sesiones.", 10, color=SUAVE).pack(fill="x", pady=(2, 12))
        if rutina is None:
            txt(marco, "Faltan datos para armar la rutina.", 11, color=AMARILLO).pack(fill="x")
        else:
            dias = tk.Frame(marco, bg=BG)
            dias.pack(fill="x")
            for i, sesion in enumerate(rutina["sesiones"]):
                dias.grid_columnconfigure(i % 2, weight=1, uniform="dia")
                ext, interior = tarjeta(dias, franja=ACENTO if i % 2 == 0 else MORADO)
                ext.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
                txt(interior, sesion["titulo"], 12, True).pack(fill="x", pady=(0, 8))
                for n, nombre in enumerate(sesion["ejercicios"], 1):
                    linea = tk.Frame(interior, bg=CARD)
                    linea.pack(fill="x", pady=3)
                    numero = tk.Canvas(linea, width=px(24), height=px(24), bg=CARD, highlightthickness=0)
                    numero.pack(side="left", anchor="n")
                    numero.create_oval(1, 1, px(24) - 1, px(24) - 1, fill=CARD2, outline=BORDE)
                    numero.create_text(px(12), px(12), text=str(n), fill=ACENTO, font=fuente(9, True))
                    txt(linea, nombre, 10).pack(side="left", fill="x", expand=True, padx=(10, 0))
                if sesion["cardio"]:
                    tk.Label(interior, text="  Cardio: %s · %d min  " % sesion["cardio"], font=fuente(9, True),
                             fg=VERDE, bg="#14352b", pady=5).pack(anchor="w", pady=(10, 0))
            for grupo in rutina["sin_alternativas"]:
                ext, interior = tarjeta(marco, franja=ROJO)
                ext.pack(fill="x", pady=(10, 0))
                txt(interior, "No hay ejercicios seguros del grupo '%s' con tu equipo y restricciones: "
                              "consulta a un entrenador." % grupo, 10).pack(fill="x")

        # --- razonamiento y aviso
        if memoria.disparadas:
            txt(marco, "Reglas disparadas por el motor: " + ", ".join(memoria.disparadas), 9, color=SUAVE).pack(
                fill="x", pady=(22, 0))
        txt(marco, AVISO, 9, color=SUAVE, cursiva=True).pack(fill="x", pady=(8, 0))

        botones = tk.Frame(marco, bg=BG)
        botones.pack(fill="x", pady=(20, 10))
        Boton(botones, "Volver al menú", self.menu, "secundario").pack(side="left")
        if otra:
            Boton(botones, otra[0], otra[1], "primario").pack(side="right")


if __name__ == "__main__":
    if sys.platform.startswith("win"):
        try:                                   # texto nítido en pantallas de alta resolución
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    App().mainloop()