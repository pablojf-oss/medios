# -*- coding: utf-8 -*-
"""
Reel "Heredaste la casa" v2 — imagen al óleo con profundidad, animada.
Movimiento DENTRO de la escena (luz, cortinas, polvo, una figura), cámara quieta.

Personas: siempre de espaldas, a distancia o fuera de foco. Nunca caras de
frente: las caras generadas quedan raras y en una cuenta de estudio se nota.
"""

OIL = ("oil painting on canvas, thick impasto brushstrokes, painterly, "
       "muted teal and warm gold palette, strong depth of field, deep linear "
       "perspective, volumetric light, deep shadows, melancholic, cinematic, "
       "no text, no writing")

NEG_IMG = ("text, letters, words, watermark, signature, logo, frame, border, "
           "face, portrait, looking at camera, deformed hands, extra limbs, "
           "photograph, 3d render, cgi, cartoon, anime, oversaturated, neon, "
           "blurry, lowres, flat, washed out")

# Cada plano: imagen base + prompt de movimiento para el modelo de video.
SHOTS = [
    {
        "id": "s1_casa",
        "dur": 2.2,
        "image": ("a suburban family house at dusk seen from the front garden path, "
                  "one upstairs window lit warm from inside, a sheer curtain visible "
                  "behind the glass, wrought iron gate half open, overgrown shrubs, "
                  "long path receding toward the porch, " + OIL),
        "motion": ("the sheer curtain behind the lit window sways gently, the warm "
                   "window light flickers softly, leaves and shrubs rustle in a light "
                   "breeze, evening clouds drift slowly, the camera does not move, "
                   "static locked-off shot"),
    },
    {
        "id": "s2_tres",
        "dur": 2.2,
        "image": ("interior of an old dining room, three empty wooden chairs around a "
                  "worn table, a tall window on the left with a sheer curtain, a broad "
                  "late afternoon sunbeam falling across the table, dust suspended in "
                  "the light, the room receding into shadow behind, " + OIL),
        "motion": ("dust motes drift slowly through the sunbeam, the sheer curtain "
                   "billows inward and settles, the shaft of light slides very slowly "
                   "across the table surface, the camera does not move, static "
                   "locked-off shot"),
    },
    {
        "id": "s3_puerta",
        "dur": 2.0,
        "image": ("a lone figure seen from behind in silhouette, standing in a dim "
                  "hallway facing a closed heavy wooden door, one hand raised toward "
                  "the handle, single overhead lamp casting a long shadow on the floor, "
                  "deep hallway perspective, back of the head only, no face visible, "
                  + OIL),
        "motion": ("the figure slowly reaches toward the door handle and then lowers "
                   "the hand, the long shadow on the floor shifts, the overhead lamp "
                   "light wavers slightly, seen from behind the whole time, the camera "
                   "does not move, static locked-off shot"),
    },
    {
        "id": "s4_estudio",
        "dur": 1.6,
        "image": ("a lawyer's study at night, a brass desk lamp glowing over stacks of "
                  "documents on a large wooden desk, tall bookshelves receding into "
                  "warm shadow behind, a window reflecting the lamp, " + OIL),
        "motion": ("the desk lamp light pulses warmly, shadows breathe across the "
                   "bookshelves, the topmost paper on the stack lifts slightly and "
                   "settles, the camera does not move, static locked-off shot"),
    },
]

NEG_VID = ("camera pan, camera zoom, camera movement, dolly, tracking shot, shaky, "
           "morphing, warping, distorted faces, extra limbs, text, watermark, "
           "flicker, jitter, low quality")

# Texto sobreimpreso, en la tipografía de las placas.
OVERLAY = [
    {"at": 0.30, "until": 2.20, "lines": [("title", "Heredaste la casa"),
                                          ("gold", "con tus hermanos.")]},
    {"at": 2.55, "until": 4.40, "lines": [("text", "Venderla entera, los tres juntos"),
                                          ("seal_si", "SÍ")]},
    {"at": 4.70, "until": 6.40, "lines": [("text", "Vender tu parte, vos solo"),
                                          ("seal_no", "NO")]},
    {"at": 6.70, "until": 8.00, "lines": [("title", "Primero,"),
                                          ("gold_big", "la partición."),
                                          ("brand", "ESTUDIO JURÍDICO PJF")]},
]

CREDIT = "DTR 4/2026  ·  ART. 3"
