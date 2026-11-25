# -*- coding: utf-8 -*-
"""
MOTOR DE INFERENCIA - Python puro (sin importar ninguna librería)

El motor es independiente del dominio: no conoce nada de ejercicio. Recibe una
base de conocimiento (reglas, atributos calculados, preguntas) y trabaja sobre
una memoria de trabajo con los hechos del caso actual.

Contenido
  - MemoriaTrabajo      : hechos del caso actual
  - MotorInferencia     : encadenamiento hacia adelante, hacia atrás,
                          resolución de conflictos y verificación de la base
"""

# Operadores disponibles en las condiciones de las reglas.
OPERADORES = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "en": lambda a, b: a in b,           # el valor del hecho está dentro de una tupla
    "contiene": lambda a, b: b in a,     # la lista/tupla del hecho contiene el valor
    "no_vacio": lambda a, b: len(a) > 0, # la lista/tupla del hecho no está vacía
}

SIMBOLOS = {"==": "=", "!=": "!=", "<": "<", "<=": "<=", ">": ">", ">=": ">=",
            "en": "en", "contiene": "contiene"}


# ---------------------------------------------------------------------------
# Utilidades de texto (para mostrar el "por qué" de una pregunta)
# ---------------------------------------------------------------------------

def texto_valor(valor):
    """Convierte un valor a texto legible (las tuplas vacías son 'ninguna')."""
    if isinstance(valor, (tuple, list)):
        return ", ".join(str(v) for v in valor) if valor else "ninguna"
    return str(valor)


def texto_condicion(condicion):
    atributo, operador, valor = condicion
    if operador == "no_vacio":
        return "%s no está vacío" % atributo
    return "%s %s %s" % (atributo, SIMBOLOS[operador], texto_valor(valor))


def texto_regla(regla):
    """Devuelve la regla como 'SI ... Y ... ENTONCES ...'."""
    if regla["si"]:
        si = " Y ".join(texto_condicion(c) for c in regla["si"])
    else:
        si = "(siempre; regla por defecto)"
    entonces = " Y ".join("%s = %s" % (a, texto_valor(v)) for a, v in regla["entonces"])
    return "SI %s ENTONCES %s" % (si, entonces)


# ---------------------------------------------------------------------------
# Memoria de trabajo
# ---------------------------------------------------------------------------

class MemoriaTrabajo:
    """Hechos del caso actual."""

    def __init__(self, multivaluados=()):
        self.multivaluados = tuple(multivaluados)
        self.hechos = {}          # atributo -> valor (o lista de valores si es multivaluado)
        self.disparadas = []      # identificadores de las reglas disparadas, en orden
        # Estado del encadenamiento hacia atrás
        self.resueltos = set()
        self.en_proceso = set()
        self.pila = []
        self.preguntas_hechas = []

    def conoce(self, atributo):
        return atributo in self.hechos

    def valor(self, atributo, defecto=None):
        return self.hechos.get(atributo, defecto)

    def tiene(self, atributo, valor):
        """True si el hecho (atributo, valor) está en la memoria."""
        if atributo not in self.hechos:
            return False
        if atributo in self.multivaluados:
            return valor in self.hechos[atributo]
        return self.hechos[atributo] == valor

    def afirmar(self, atributo, valor):
        """Agrega un hecho. Devuelve True solo si aportó información nueva."""
        if atributo in self.multivaluados:
            lista = self.hechos.setdefault(atributo, [])
            if valor in lista:
                return False
            lista.append(valor)
        else:
            if atributo in self.hechos:
                return False
            self.hechos[atributo] = valor
        return True
# ---------------------------------------------------------------------------
# Motor de inferencia
# ---------------------------------------------------------------------------

class MotorInferencia:

    def __init__(self, reglas, calculados=None, multivaluados=(), preguntas=None):
        self.reglas = list(reglas)
        self.calculados = calculados or {}
        self.multivaluados = tuple(multivaluados)
        self.preguntas = preguntas or {}
        self._orden = {r["id"]: i for i, r in enumerate(self.reglas)}

    def nueva_memoria(self):
        return MemoriaTrabajo(self.multivaluados)

    # ----- evaluación de condiciones --------------------------------------

    def cumple(self, memoria, condicion):
        """Una condición sobre un atributo desconocido se considera NO cumplida."""
        atributo, operador, valor = condicion
        if not memoria.conoce(atributo):
            return False
        return OPERADORES[operador](memoria.valor(atributo), valor)

    def _clave_conflicto(self, regla):
        """Criterio de resolución de conflictos (menor clave = se dispara antes):
        1) mayor prioridad, 2) mayor especificidad (más condiciones),
        3) orden de aparición en la base de conocimiento."""
        return (-regla["prioridad"], -len(regla["si"]), self._orden[regla["id"]])

    def _nuevos(self, regla, memoria):
        """Conclusiones de la regla que aportan información nueva. Una conclusión sobre
        un atributo de un solo valor que ya tiene otro valor queda bloqueada (no se agrega)."""
        nuevos = []
        for atributo, valor in regla["entonces"]:
            if atributo in self.multivaluados:
                if valor not in memoria.valor(atributo, []):
                    nuevos.append((atributo, valor))
            elif not memoria.conoce(atributo):
                nuevos.append((atributo, valor))
        return nuevos

    def _disparar(self, regla, memoria):
        nuevos = self._nuevos(regla, memoria)
        for atributo, valor in nuevos:
            memoria.afirmar(atributo, valor)
        if nuevos:
            memoria.disparadas.append(regla["id"])

    # ----- atributos calculados ------------------------------------------

    def _calcular(self, memoria, nombre):
        definicion = self.calculados[nombre]
        valores = [memoria.valor(e) for e in definicion["entradas"]]
        memoria.afirmar(nombre, definicion["formula"](*valores))

    def _aplicar_calculados(self, memoria):
        cambio = True
        while cambio:
            cambio = False
            for nombre, definicion in self.calculados.items():
                if memoria.conoce(nombre):
                    continue
                if all(memoria.conoce(e) for e in definicion["entradas"]):
                    self._calcular(memoria, nombre)
                    cambio = True

    # ======================================================================
    # ENCADENAMIENTO HACIA ADELANTE (dirigido por datos)
    # ======================================================================

    def encadenamiento_adelante(self, memoria):
        """Ciclo emparejar -> resolver conflictos -> disparar, por fases.
        Los hechos deducidos quedan en la memoria."""
        disparadas = set()
        for fase in sorted({r["fase"] for r in self.reglas}):
            reglas_fase = [r for r in self.reglas if r["fase"] == fase]
            while True:
                self._aplicar_calculados(memoria)
                conflicto = []                      # conjunto de conflicto
                for regla in reglas_fase:
                    if regla["id"] in disparadas:
                        continue
                    if not all(self.cumple(memoria, c) for c in regla["si"]):
                        continue                    # 1) EMPAREJAR
                    if self._nuevos(regla, memoria):
                        conflicto.append(regla)
                    else:                           # no aporta nada: se descarta
                        disparadas.add(regla["id"])
                if not conflicto:
                    break
                conflicto.sort(key=self._clave_conflicto)   # 2) RESOLVER CONFLICTOS
                elegida = conflicto[0]
                disparadas.add(elegida["id"])
                self._disparar(elegida, memoria)            # 3) DISPARAR

    # ======================================================================
    # ENCADENAMIENTO HACIA ATRÁS (dirigido por objetivos)
    # ======================================================================

    def demostrar(self, memoria, atributo, valor, preguntar=None):
        """Intenta demostrar la meta (atributo = valor). Pregunta al usuario
        solo los datos que necesita. Devuelve True/False."""
        meta = valor if atributo in self.multivaluados else None
        self.obtener(memoria, atributo, preguntar, meta)
        return memoria.tiene(atributo, valor)

    def obtener(self, memoria, atributo, preguntar=None, valor_meta=None):
        """Procura que 'atributo' tenga valor en la memoria: lo calcula, lo
        deduce con reglas (recursivamente) o, como último recurso, lo pregunta."""
        clave = (atributo, valor_meta)
        if clave in memoria.resueltos or clave in memoria.en_proceso:
            return
        if (atributo, None) in memoria.resueltos:
            return
        if atributo in self.multivaluados:
            if valor_meta is not None and memoria.tiene(atributo, valor_meta):
                memoria.resueltos.add(clave)
                return
        elif memoria.conoce(atributo):
            memoria.resueltos.add(clave)
            return

        memoria.en_proceso.add(clave)
        memoria.pila.append(("meta", atributo, valor_meta))
        try:
            if atributo in self.calculados:
                for entrada in self.calculados[atributo]["entradas"]:
                    self.obtener(memoria, entrada, preguntar)
                if all(memoria.conoce(e) for e in self.calculados[atributo]["entradas"]):
                    self._calcular(memoria, atributo)
            else:
                self._obtener_por_reglas(memoria, atributo, valor_meta, preguntar)
                if not memoria.conoce(atributo) and atributo in self.preguntas:
                    self._preguntar(memoria, atributo, preguntar)
        finally:
            memoria.pila.pop()
            memoria.en_proceso.discard(clave)
            memoria.resueltos.add(clave)

    def _concluye(self, regla, atributo, valor_meta):
        return any(a == atributo and (valor_meta is None or v == valor_meta)
                   for a, v in regla["entonces"])

    def _obtener_por_reglas(self, memoria, atributo, valor_meta, preguntar):
        candidatas = [r for r in self.reglas if self._concluye(r, atributo, valor_meta)]
        candidatas.sort(key=self._clave_conflicto)
        for regla in candidatas:
            if atributo not in self.multivaluados and memoria.conoce(atributo):
                break                               # un solo valor: gana la 1.ª regla que se cumple
            if self._probar_regla(memoria, regla, preguntar):
                self._disparar(regla, memoria)
                if valor_meta is not None and memoria.tiene(atributo, valor_meta):
                    break

    def _probar_regla(self, memoria, regla, preguntar):
        """Prueba las condiciones en orden; se detiene en la primera que falla
        (así no se hacen preguntas innecesarias)."""
        memoria.pila.append(("regla", regla))
        try:
            for atributo, operador, valor in regla["si"]:
                meta = valor if (operador == "contiene" and atributo in self.multivaluados) else None
                self.obtener(memoria, atributo, preguntar, meta)
                if not self.cumple(memoria, (atributo, operador, valor)):
                    return False
            return True
        finally:
            memoria.pila.pop()

    def _preguntar(self, memoria, atributo, preguntar):
        if preguntar is None:
            return
        definicion = self.preguntas[atributo]
        condicion = definicion.get("solo_si")
        if condicion:
            self.obtener(memoria, condicion[0], preguntar)
            if not self.cumple(memoria, condicion):
                return
        valor = preguntar(atributo, definicion, self.porque(memoria))
        if valor is None:
            return
        memoria.preguntas_hechas.append(atributo)
        memoria.afirmar(atributo, valor)

    def porque(self, memoria):
        """Cadena de metas y reglas activas: responde '¿por qué me preguntas esto?'."""
        lineas = []
        for entrada in memoria.pila:
            if entrada[0] == "meta":
                _, atributo, valor_meta = entrada
                extra = "" if valor_meta is None else " = %s" % texto_valor(valor_meta)
                lineas.append("Necesito determinar: %s%s" % (atributo, extra))
            else:
                regla = entrada[1]
                lineas.append("Para ello pruebo %s: %s" % (regla["id"], texto_regla(regla)))
        return lineas

    # ======================================================================
    # VERIFICACIÓN DE LA BASE DE CONOCIMIENTO
    # ======================================================================

    def verificar_base(self):
        """Revisa la base de conocimiento y devuelve una lista de avisos."""
        avisos = []
        # 1) identificadores duplicados
        vistos = set()
        for r in self.reglas:
            if r["id"] in vistos:
                avisos.append("%s: identificador duplicado" % r["id"])
            vistos.add(r["id"])
        # 2) atributos usados pero que nadie produce ni pregunta
        produce = {}
        for r in self.reglas:
            for a, _ in r["entonces"]:
                produce.setdefault(a, set()).add(r["fase"])
        for r in self.reglas:
            for a, _, _ in r["si"]:
                if a not in produce and a not in self.preguntas and a not in self.calculados:
                    avisos.append("%s: el atributo '%s' no se pregunta, ni se calcula, ni se deduce" % (r["id"], a))
                elif a in produce and max(produce[a]) > r["fase"]:
                    avisos.append("%s: usa '%s', que se deduce en una fase posterior" % (r["id"], a))
        # 3) reglas con las mismas condiciones
        por_condiciones = {}
        for r in self.reglas:
            por_condiciones.setdefault((r["fase"], tuple(r["si"])), []).append(r)
        for grupo in por_condiciones.values():
            for i in range(len(grupo)):
                for j in range(i + 1, len(grupo)):
                    a, b = grupo[i], grupo[j]
                    if a["entonces"] == b["entonces"]:
                        avisos.append("%s y %s: reglas redundantes (mismas condiciones y conclusión)" % (a["id"], b["id"]))
                    elif a["prioridad"] == b["prioridad"]:
                        for atributo, valor in a["entonces"]:
                            if atributo in self.multivaluados:
                                continue
                            for atributo2, valor2 in b["entonces"]:
                                if atributo == atributo2 and valor != valor2:
                                    avisos.append("%s y %s: mismas condiciones y misma prioridad con "
                                                  "conclusiones contradictorias en '%s'" % (a["id"], b["id"], atributo))
        return avisos