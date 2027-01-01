#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Placa de cierre del reel PJF — versión con la cita normativa legible.
Uso: python3 tools/placa_cierre.py <fondo.png> <salida.png> [ancho] [alto]
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONTDIR = os.environ.get("PJF_FONTS", "/usr/share/fonts/truetype/google-fonts")
LORA = os.path.join(FONTDIR, "Lora-Variable.ttf")
POP  = os.path.join(FONTDIR, "Poppins-{}.ttf")
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

CREAM = (243, 240, 233)
GOLD  = (198, 162, 76)

def lora(s, w="Bold"):
    f = ImageFont.truetype(LORA, s)
    try: f.set_variation_by_name(w)
    except Exception: pass
    return f
def pop(s, w="Regular"): return ImageFont.truetype(POP.format(w), s)
def mono(s): return ImageFont.truetype(MONO, s)

def wd(d, s, f, ls):
    if not ls: return d.textlength(s, font=f)
    return sum(d.textlength(c, font=f) for c in s) + ls * max(0, len(s) - 1)

def draw_ls(d, xy, s, f, fill, ls):
    x, y = xy
    if not ls:
        d.text((x, y), s, font=f, fill=fill); return
    for c in s:
        d.text((x, y), c, font=f, fill=fill)
        x += d.textlength(c, font=f) + ls

def wrap(d, text, f, maxw, ls=0):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if wd(d, t, f, ls) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def build(bg_path, out_path, W=720, H=1280):
    k = W / 720.0
    bg = Image.open(bg_path).convert("RGB").resize((W, H), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(int(26 * k)))
    # velo azulado parejo, un poco mas oscuro que antes para que el texto respire
    veil = Image.new("RGB", (W, H), (10, 26, 46))
    bg = Image.blend(bg, veil, 0.72)
    img = bg
    d = ImageDraw.Draw(img)

    M = int(64 * k)
    maxw = W - 2 * M

    # --- bloque ---
    blocks = []

    f = mono(int(27 * k)); ls = int(9 * k)
    blocks.append(("ls", "LA RESOLUCIÓN", f, GOLD, ls, int(27 * k * 1.0), int(18 * k), True))

    f = lora(int(54 * k), "Bold")
    for ln in wrap(d, "“Se requerirá la previa o simultánea partición del bien”", f, maxw):
        blocks.append(("c", ln, f, CREAM, 0, int(54 * k * 1.20), 0, False))
    blocks.append(("gap", "", None, None, 0, 0, int(34 * k), False))

    # --- cita normativa: AHORA LEGIBLE ---
    f = mono(int(31 * k)); ls = int(3 * k)
    blocks.append(("ls", "DTR 4/2026 · ART. 3", f, (226, 233, 241), ls, int(31 * k * 1.25), int(6 * k), False))
    f = pop(int(22 * k), "Medium")
    for ln in wrap(d, "Registro de la Propiedad · Provincia de Buenos Aires", f, maxw):
        blocks.append(("c", ln, f, (186, 197, 208), 0, int(22 * k * 1.34), 0, False))
    blocks.append(("gap", "", None, None, 0, 0, int(42 * k), False))

    f = pop(int(34 * k), "Regular")
    blocks.append(("c", "¿Estás pasando por esto?", f, CREAM, 0, int(34 * k * 1.3), int(18 * k), False))
    f = lora(int(50 * k), "Bold")
    blocks.append(("c", "Contanos el caso.", f, GOLD, 0, int(50 * k * 1.2), 0, False))

    total = sum(b[5] + b[6] for b in blocks)
    y = (H - total) // 2 - int(40 * k)

    for kind, txt, f, fill, ls, lh, gap, rule in blocks:
        if kind == "gap":
            y += gap; continue
        w = wd(d, txt, f, ls)
        x = (W - w) / 2
        if kind == "ls": draw_ls(d, (x, y), txt, f, fill, ls)
        else: d.text((x, y), txt, font=f, fill=fill)
        if rule:
            ry = y + lh + int(8 * k)
            d.line([(x, ry), (x + w, ry)], fill=GOLD, width=max(1, int(2 * k)))
        y += lh + gap

    # filete dorado superior
    d.rectangle([0, 0, W, int(6 * k)], fill=GOLD)

    # pie
    f = mono(int(24 * k)); ls = int(7 * k)
    t = "ESTUDIO JURÍDICO PJF"
    w = wd(d, t, f, ls); draw_ls(d, ((W - w) / 2, H - int(150 * k)), t, f, CREAM, ls)
    f = mono(int(19 * k)); ls = int(6 * k)
    t = "MARTÍNEZ · SAN ISIDRO"
    w = wd(d, t, f, ls); draw_ls(d, ((W - w) / 2, H - int(116 * k)), t, f, GOLD, ls)

    img.save(out_path, quality=96)
    print("ok", out_path, img.size)

if __name__ == "__main__":
    bg, out = sys.argv[1], sys.argv[2]
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 720
    H = int(sys.argv[4]) if len(sys.argv) > 4 else 1280
    build(bg, out, W, H)
