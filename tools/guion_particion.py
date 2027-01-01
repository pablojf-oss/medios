# -*- coding: utf-8 -*-
"""
Guión del reel narrado "La partición" — formato decidido por Pablo el 1/1/2027:
película de los hechos + voz en off + placa de cierre con la resolución.

Reglas aplicadas: ninguna persona física nombrada; ningún plazo de duración de
procesos; nunca se dice que algo sea rápido; el alcance jurisdiccional se dice
también en la voz.
"""

# --- 1. LA PELÍCULA -------------------------------------------------------
# Los cinco planos, con la semilla que los reproduce. 121 cuadros a 24 fps
# = 5,04 s cada uno. Acá se usan enteros.
PLANOS = [
    dict(id="p1_camina",  seed=2025, dur=5.04),
    dict(id="p2_puerta",  seed=777,  dur=5.04),
    dict(id="p3_mesa",    seed=777,  dur=5.04),
    dict(id="p4_sentarse",seed=777,  dur=5.04),
    dict(id="p5_papeles", seed=777,  dur=5.04),
]
PLACA_DUR = 6.2
VIDEO_DUR = sum(p["dur"] for p in PLANOS)          # 25,2 s
TOTAL = VIDEO_DUR + PLACA_DUR                       # 31,4 s

# --- 2. LA VOZ ------------------------------------------------------------
# Se genera una frase por línea y se colocan en el tiempo indicado.
# "at" es el segundo en que arranca cada frase.
NARRACION = [
    (0.80,  "Heredaron la casa de los padres. La sucesión se hizo. La partición, nunca."),
    (6.10,  "Hoy uno de los hermanos necesita el dinero y quiere vender su parte."),
    (11.00, "Desde el primero de diciembre, el Registro bonaerense anota la declaratoria "
            "sin el porcentaje de cada heredero."),
    (16.60, "Venderla entera, entre todos, se puede."),
    (19.30, "Vender tu parte sola, no. Primero hay que partir."),
    (22.40, "Es la Provincia de Buenos Aires. En Capital, el criterio es otro."),
    (26.60, "¿Estás pasando por esto? Contanos el caso."),
]

# --- 3. LA PLACA DE CIERRE ------------------------------------------------
# Arranca cuando termina el último plano.
PLACA = dict(
    at=VIDEO_DUR,
    items=[
        ("eyebrow",    "LA RESOLUCIÓN"),
        ("gold_quote", "“Se requerirá la previa o simultánea partición del bien”"),
        ("sub",        "DTR 4/2026, art. 3 · Registro de la Propiedad de la Provincia de Buenos Aires"),
        ("gap",        ""),
        ("text",       "¿Estás pasando por esto?"),
        ("gold",       "Contanos el caso."),
        ("brand",      "ESTUDIO JURÍDICO PJF"),
    ],
)

# --- Texto sobreimpreso durante la película -------------------------------
# Poco y grande: la voz lleva el relato, el texto sólo marca los dos extremos.
OVERLAY = [
    dict(at=16.70, until=18.90, top=1210, lines=[("gold", "Entera: sí")]),
    dict(at=19.40, until=22.00, top=1210, lines=[("gold_no", "Tu parte sola: no")]),
]

CREDITO = "DTR 4/2026  ·  ART. 3"
