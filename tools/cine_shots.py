# -*- coding: utf-8 -*-
"""
Secuencia cinematográfica "La partición" — pedido de Pablo el 1/1/2027:
el hombre camina, la reja se abre, entramos a la casa, la puerta se abre,
hay gente sentada a la mesa y nos sentamos con ellos. Todo en movimiento,
como una película.

A diferencia del reel anterior, acá la cámara SÍ se mueve: es movimiento
narrativo (entrar a la casa), no un zoom de relleno.
"""

STYLE = ("Oil painting on canvas, soft watercolour feel, visible painterly "
         "brushstrokes, muted teal and warm gold palette, volumetric light, "
         "deep shadows, cinematic, film still. ")

NEG = ("text, letters, watermark, logo, signature, ugly, deformed face, "
       "distorted face, extra limbs, extra fingers, mutated hands, "
       "blurry, lowres, jpeg artifacts, worst quality, frozen still image, "
       "motionless, photograph, 3d render, cgi, cartoon, anime")

# 5 planos. dur = segundos que se usan en el corte final.
SHOTS = [
    dict(
        id="c1_reja",
        dur=2.6,
        prompt=STYLE + (
            "A man in a long dark coat, seen from behind, walks slowly away from the "
            "camera up a garden path toward a suburban family house at dusk. "
            "The wrought iron gate swings open ahead of him. Warm light glows in the "
            "windows of the house. The camera slowly follows him from behind."),
    ),
    dict(
        id="c2_puerta",
        dur=2.6,
        prompt=STYLE + (
            "The front door of an old house swings open from the inside, revealing a "
            "warm lit hallway. The camera moves forward through the doorway and enters "
            "the house, passing into the warm interior light."),
    ),
    dict(
        id="c3_mesa",
        dur=2.8,
        prompt=STYLE + (
            "Interior of a warm dining room. Four people sit around a large wooden "
            "table covered with papers and documents, talking quietly and gesturing. "
            "One empty chair waits in the foreground. The camera moves slowly toward "
            "the table."),
    ),
    dict(
        id="c4_sentarse",
        dur=2.6,
        prompt=STYLE + (
            "First person point of view: the camera lowers as if sitting down into the "
            "empty chair at a dining table. The people around the table turn and look "
            "toward the camera, welcoming. Papers and documents spread on the table."),
    ),
    dict(
        id="c5_papeles",
        dur=2.4,
        prompt=STYLE + (
            "Close view of hands on a wooden table sliding documents and a pen toward "
            "each other, signing papers. Warm lamp light from the side. Shallow depth "
            "of field."),
    ),
]

# Texto sobreimpreso (tipografía de las placas).
OVERLAY = [
    dict(at=0.35, until=2.40, top=1180,
         lines=[("title", "Heredaste la casa"), ("gold", "con tus hermanos.")]),
    dict(at=5.60, until=7.90, top=1180,
         lines=[("text", "Entera pueden venderla."), ("gold", "Tu parte sola, no.")]),
    dict(at=10.60, until=13.00, top=1050,
         lines=[("title", "Primero,"), ("gold_big", "la partición."),
                ("brand", "ESTUDIO JURÍDICO PJF")]),
]

CREDIT = "DTR 4/2026  ·  ART. 3"
