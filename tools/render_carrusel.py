#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Renderizador de carruseles PJF — formato foto a sangre, 1080x1350.
Fondo generado (óleo) a sangre + velo degradado + bloque de texto anclado abajo.
Marca: filete dorado arriba, numeral fantasma, barra de progreso, pie.
"""
import os, sys, argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1350
NAVY = (10, 26, 46)
CREAM = (243, 240, 233)
GOLD = (198, 162, 76)
MARGIN = 96

FONTDIR = os.environ.get("PJF_FONTS", "/usr/share/fonts/truetype/google-fonts")
LORA = os.path.join(FONTDIR, "Lora-Variable.ttf")
POP = os.path.join(FONTDIR, "Poppins-{}.ttf")
MONO = os.environ.get("PJF_MONO", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")


def lora(size, weight="Bold"):
    f = ImageFont.truetype(LORA, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def pop(size, w="Regular"):
    return ImageFont.truetype(POP.format(w), size)


def mono(size):
    return ImageFont.truetype(MONO, size)


STYLES = {
    "eyebrow":    dict(font=lambda: mono(30),            fill=GOLD,  ls=9,  lh=1.0,  gap_after=30, rule=True),
    "title":      dict(font=lambda: lora(70, "Bold"),    fill=CREAM, ls=0,  lh=1.18, gap_after=22),
    "gold_title": dict(font=lambda: lora(70, "Bold"),    fill=GOLD,  ls=0,  lh=1.18, gap_after=22),
    "text":       dict(font=lambda: pop(39),             fill=CREAM, ls=0,  lh=1.44, gap_after=20),
    "bullet":     dict(font=lambda: pop(38),             fill=CREAM, ls=0,  lh=1.40, gap_after=18, bullet=True),
    "sub":        dict(font=lambda: mono(26),            fill=(168, 178, 188), ls=1, lh=1.34, gap_after=16),
    "gap":        dict(font=None, gap_after=30),
}


def wrap(draw, text, font, maxw, ls=0):
    def wd(s):
        if not ls:
            return draw.textlength(s, font=font)
        return sum(draw.textlength(c, font=font) for c in s) + ls * max(0, len(s) - 1)
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if wd(trial) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def draw_ls(d, xy, s, f, fill, ls=0):
    x, y = xy
    if not ls:
        d.text((x, y), s, font=f, fill=fill)
        return
    for c in s:
        d.text((x, y), c, font=f, fill=fill)
        x += d.textlength(c, font=f) + ls


def fit_eyebrow(d, txt, maxw):
    """El epígrafe va en UNA sola línea: se achica hasta entrar."""
    for size, ls in ((30, 9), (28, 8), (26, 7), (24, 6), (22, 5), (20, 4), (18, 3)):
        f = mono(size)
        w = sum(d.textlength(c, font=f) for c in txt) + ls * max(0, len(txt) - 1)
        if w <= maxw:
            return f, ls
    return mono(18), 2


def measure_block(d, items, maxw):
    """Returns (total_height, per-item layout info)."""
    total, info = 0, []
    for kind, txt in items:
        st = STYLES[kind]
        if kind == "gap":
            info.append((kind, None, [], 0, 0))
            total += st["gap_after"]
            continue
        ls = st.get("ls", 0)
        if kind == "eyebrow":
            f, ls = fit_eyebrow(d, txt, maxw)
            lines = [txt]
        else:
            f = st["font"]()
            indent = 44 if st.get("bullet") else 0
            lines = wrap(d, txt, f, maxw - indent, ls)
        asc, desc = f.getmetrics()
        lineh = int((asc + desc) * st["lh"])
        hh = lineh * len(lines)
        if st.get("rule"):
            hh += 22
        info.append((kind, f, lines, lineh, ls))
        total += hh + st["gap_after"]
    return total, info


def render_plate(bg_path, items, index, total_plates, out_path):
    bg = Image.open(bg_path).convert("RGB").resize((W, H), Image.LANCZOS)

    # global darkening so text always reads
    bg = Image.blend(bg, Image.new("RGB", (W, H), NAVY), 0.30)

    maxw = W - 2 * MARGIN

    # measure the block first: the veil has to start above it, whatever its height
    probe = ImageDraw.Draw(Image.new("RGB", (W, H)))
    BOTTOM = H - 178
    th, info = measure_block(probe, items, maxw)
    block_top = max(BOTTOM - th, 150)

    fade_start = max(0.10, (block_top - 150) / H)   # fully clear well above the text
    fade_end = min(0.98, (block_top + 90) / H)
    veil = Image.new("L", (1, H))
    for y in range(H):
        t = y / H
        if t <= fade_start:
            v = 0
        elif t >= fade_end:
            v = 243
        else:
            k = (t - fade_start) / (fade_end - fade_start)
            v = int(243 * (k ** 1.25))
        veil.putpixel((0, y), v)
    veil = veil.resize((W, H)).filter(ImageFilter.GaussianBlur(3))
    bg = Image.composite(Image.new("RGB", (W, H), NAVY), bg, veil)

    im = bg.convert("RGBA")
    d = ImageDraw.Draw(im)

    # ghost numeral (behind the text)
    gf = ImageFont.truetype(LORA, 470)
    try:
        gf.set_variation_by_name("Bold")
    except Exception:
        pass
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    s = str(index)
    tw = gd.textlength(s, font=gf)
    gd.text((W - MARGIN - tw + 18, H - 560), s, font=gf, fill=GOLD + (34,))
    im.alpha_composite(gl)
    d = ImageDraw.Draw(im)

    # ---- text block, bottom anchored ----
    y = block_top

    for (kind, f, lines, lineh, ls), (k2, txt) in zip(info, items):
        st = STYLES[kind]
        if kind == "gap":
            y += st["gap_after"]
            continue
        indent = 44 if st.get("bullet") else 0
        for i, ln in enumerate(lines):
            if st.get("bullet") and i == 0:
                d.text((MARGIN, y), "—", font=f, fill=GOLD)
            draw_ls(d, (MARGIN + indent, y), ln, f, st["fill"], ls)
            y += lineh
        if st.get("rule"):
            wdt = sum(d.textlength(c, font=f) for c in txt) + ls * max(0, len(txt) - 1)
            d.line([(MARGIN, y + 8), (MARGIN + wdt, y + 8)], fill=GOLD, width=3)
            y += 22
        y += st["gap_after"]

    # ---- brand furniture ----
    d.rectangle([0, 0, W, 8], fill=GOLD)                      # filete dorado
    pb_y = H - 104
    d.line([(MARGIN, pb_y), (W - MARGIN, pb_y)], fill=(120, 132, 148), width=3)
    seg = (W - 2 * MARGIN) * index / total_plates
    d.line([(MARGIN, pb_y), (MARGIN + seg, pb_y)], fill=GOLD, width=5)

    fm = mono(26)
    d.text((MARGIN, H - 66), "@estudiopjf", font=fm, fill=(186, 194, 203))
    rt = "www.estudiopjf.com"
    d.text((W - MARGIN - d.textlength(rt, font=fm), H - 66), rt, font=fm, fill=(186, 194, 203))

    im.convert("RGB").save(out_path, quality=95)
    return out_path


def contact_sheet(paths, out_path, cols=5, tile_w=420, title=None):
    rows = (len(paths) + cols - 1) // cols
    tile_h = int(tile_w * H / W)
    pad, top = 14, (76 if title else 14)
    sheet = Image.new("RGB", (cols * tile_w + pad * (cols + 1),
                              rows * tile_h + pad * (rows + 1) + top - 14), (16, 20, 26))
    if title:
        dd = ImageDraw.Draw(sheet)
        dd.text((pad + 6, 24), title, font=pop(30, "Medium"), fill=(228, 226, 220))
    for i, p in enumerate(paths):
        im = Image.open(p).resize((tile_w, tile_h), Image.LANCZOS)
        x = pad + (i % cols) * (tile_w + pad)
        y = top + (i // cols) * (tile_h + pad)
        sheet.paste(im, (x, y))
    sheet.save(out_path, quality=88)
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bgdir", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from carruseles_spec import CARRUSELES

    os.makedirs(a.outdir, exist_ok=True)
    for car in CARRUSELES:
        if a.only and car["slug"] != a.only:
            continue
        paths = []
        for i, placa in enumerate(car["placas"], start=1):
            bgp = os.path.join(a.bgdir, f"{car['slug']}_{i:02d}.png")
            outp = os.path.join(a.outdir, f"{car['slug']}_p{i:02d}.jpg")
            render_plate(bgp, placa["items"], i, 10, outp)
            paths.append(outp)
            print("plate", outp, flush=True)
        cs = os.path.join(a.outdir, f"contacto_{car['slug']}.jpg")
        contact_sheet(paths, cs, title=car["titulo"])
        print("sheet", cs, os.path.getsize(cs), flush=True)
