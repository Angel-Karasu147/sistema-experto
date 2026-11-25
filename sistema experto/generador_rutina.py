# -*- coding: utf-8 -*-
"""
GENERADOR DE RUTINA (Python puro)

Toma los hechos que dedujo el motor de inferencia (nivel, equipo, estructura,
formato, restricciones...) y arma la rutina semanal escogiendo ejercicios del
catálogo. Aquí NO se razona: solo se filtra y se ordena el catálogo con lo que
el motor ya concluyó.
"""

from base_conocimiento import (CATALOGO, NIVELES, EQUIPOS, ZONA_POR_RESTRICCION,
                               SESIONES, EJERCICIOS_POR_FORMATO)

REQUERIDOS = ("nivel", "equipo", "estructura", "formato", "dias_semana", "cardio_min")


def _permitido(ejercicio, nivel, equipo, restricciones):
    """Un ejercicio se permite si el usuario tiene el equipo y el nivel, y no
    choca con ninguna restricción deducida (impacto, rodilla, hombro...)."""
    nombre, grupo, equipo_min, nivel_min, impacto, zonas = ejercicio
    if EQUIPOS.index(equipo_min) > EQUIPOS.index(equipo):
        return False
    if NIVELES.index(nivel_min) > NIVELES.index(nivel):
        return False
    if impacto and "sin_impacto" in restricciones:
        return False
    for restriccion, zona in ZONA_POR_RESTRICCION.items():
        if restriccion in restricciones and zona in zonas:
            return False
    return True


def _candidatos_por_grupo(nivel, equipo, restricciones):
    """Ejercicios permitidos agrupados; primero los de mayor nivel."""
    grupos = {}
    for ejercicio in CATALOGO:
        if _permitido(ejercicio, nivel, equipo, restricciones):
            grupos.setdefault(ejercicio[1], []).append(ejercicio)
    for lista in grupos.values():
        lista.sort(key=lambda e: -NIVELES.index(e[3]))   # orden estable
    return grupos


def _elegir(lista, usados, desplazamiento):
    """Elige el primer ejercicio no usado, rotando la lista para variar los días."""
    if not lista:
        return None
    k = desplazamiento % len(lista)
    for ejercicio in lista[k:] + lista[:k]:
        if ejercicio[0] not in usados:
            return ejercicio
    return None


def armar_rutina(hechos):
    """Devuelve {'sesiones': [...], 'sin_alternativas': [...]} o None si faltan datos."""
    if any(a not in hechos for a in REQUERIDOS):
        return None
    restricciones = hechos.get("restriccion", [])
    candidatos = _candidatos_por_grupo(hechos["nivel"], hechos["equipo"], restricciones)
    cantidad = EJERCICIOS_POR_FORMATO[hechos["formato"]]
    plantillas = SESIONES[hechos["estructura"]]

    sesiones = []
    sin_alternativas = []
    for dia in range(hechos["dias_semana"]):
        titulo, grupos = plantillas[dia % len(plantillas)]
        usados = set()
        ejercicios = []
        for i in range(cantidad):
            grupo = grupos[i % len(grupos)]
            ejercicio = _elegir(candidatos.get(grupo, []), usados, dia)
            if ejercicio is None:
                if grupo not in sin_alternativas and not candidatos.get(grupo):
                    sin_alternativas.append(grupo)
                continue
            usados.add(ejercicio[0])
            ejercicios.append(ejercicio[0])
        cardio = _elegir(candidatos.get("cardio", []), set(), dia)
        sesiones.append({
            "titulo": "Día %d - %s" % (dia + 1, titulo),
            "ejercicios": ejercicios,
            "cardio": (cardio[0], hechos["cardio_min"]) if cardio else None,
        })
    return {"sesiones": sesiones, "sin_alternativas": sin_alternativas}
