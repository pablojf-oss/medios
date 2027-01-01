#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Reel "pintura viva" — las imágenes al óleo se mueven por dentro.
Cámara FIJA: no hay zoom ni paneo. Lo que se mueve es el contenido:
  · viento sobre las zonas con textura (follaje, cortinas, telas)
  · la luz de ventanas y lámparas, que late y parpadea
  · polvo suspendido derivando en el haz de luz
  · en el plano del pasillo, la figura y su sombra
1080x1920, 30 fps, 8 s.
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 8.0
NFR = int(FPS * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "reels", "fuentes_enero2027")
FRAMES = os.path.join(HERE, "_frames_vivo")

NAVY = (10, 26, 46); CREAM = (243, 240, 233); GOLD = (198, 162, 76); BRICK = (216, 99, 74)
FONTDIR = os.environ.get("PJF_FONTS", "/usr/share/fonts/truetype/google-fonts")
LORA = os.path.join(FONTDIR, "Lora-Variable.ttf")
POP = os.path.join(FONTDIR, "Poppins-{}.ttf")
MONO = os.environ.get("PJF_MONO", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")


def lora(s, w="Bold"):
    f = ImageFont.truetype(LORA, s)
    try: f.set_variation_by_name(w)
    except Exception: pass
    return f
def pop(s, w="Regular"): return ImageFont.truetype(POP.format(w), s)
def mono(s): return ImageFont.truetype(MONO, s)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out_cubic(t): return 1 - (1 - t) ** 3
def ease_out_back(t, s=1.70158):
    t -= 1; return t * t * ((s + 1) * t + s) + 1


# ---------------------------------------------------------------- remapeo
def bilinear_remap(arr, mx, my):
    """arr: HxWx3 float. mx,my: coordenadas de origen."""
    h, w = arr.shape[:2]
    mx = np.nan_to_num(mx, nan=0.0, posinf=w - 1.0, neginf=0.0)
    my = np.nan_to_num(my, nan=0.0, posinf=h - 1.0, neginf=0.0)
    mx = np.clip(mx, 0, w - 1.001); my = np.clip(my, 0, h - 1.001)
    x0 = mx.astype(np.int32); y0 = my.astype(np.int32)
    x1 = x0 + 1; y1 = y0 + 1
    fx = (mx - x0)[..., None]; fy = (my - y0)[..., None]
    a = arr[y0, x0]; b = arr[y0, x1]; c = arr[y1, x0]; d = arr[y1, x1]
    return (a * (1 - fx) * (1 - fy) + b * fx * (1 - fy)
            + c * (1 - fx) * fy + d * fx * fy)


def blur_np(a, r):
    if r <= 0: return a
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)


def texture_weight(rgb):
    """Dónde hay detalle fino: follaje, cortinas, telas. 0..1"""
    g = rgb.mean(axis=2)
    lo = np.asarray(Image.fromarray(g.astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(5))).astype(np.float32)
    hp = np.abs(g - lo)
    hp = np.asarray(Image.fromarray(np.clip(hp * 3, 0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(26))).astype(np.float32) / 255.0
    p = np.percentile(hp, 97)
    return np.clip(hp / max(p, 1e-5), 0, 1)


def light_weight(rgb):
    """Zonas cálidas y brillantes: ventanas encendidas, lámparas. 0..1"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    warm = np.clip((r - b) / 90.0, 0, 1)
    m = np.clip((lum - 0.52) / 0.48, 0, 1) ** 1.5 * (0.35 + 0.65 * warm)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(9))).astype(np.float32) / 255.0
    return np.clip(m * 1.25, 0, 1)


# ---------------------------------------------------------------- planos
SHOTS = [
    dict(id="s1_casa", start=0.00, end=2.20,
         wind=7.0, wind_y=3.0, speed=1.00, vprof=(0.00, 0.80),
         light_amp=0.30, light_hz=0.55, dust=0, dust_box=None),
    dict(id="s2_tres", start=2.20, end=4.40,
         wind=6.0, wind_y=2.4, speed=0.85, vprof=(0.00, 0.72),
         light_amp=0.22, light_hz=0.42, dust=150, dust_box=(0.06, 0.06, 0.92, 0.70)),
    dict(id="s3_puerta", start=4.40, end=6.40,
         wind=3.0, wind_y=1.6, speed=0.70, vprof=(0.10, 1.00),
         light_amp=0.26, light_hz=0.70, dust=60, dust_box=(0.30, 0.10, 0.72, 0.78)),
    dict(id="s4_estudio", start=6.40, end=8.00,
         wind=3.4, wind_y=1.4, speed=0.75, vprof=(0.00, 1.00),
         light_amp=0.34, light_hz=0.85, dust=110, dust_box=(0.30, 0.02, 1.00, 0.62)),
]

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def prepare(shot):
    img = Image.open(os.path.join(SRC, shot["id"] + ".jpg")).convert("RGB").resize((W, H), Image.LANCZOS)
    rgb = np.asarray(img).astype(np.float32)
    tw = texture_weight(rgb)
    # perfil vertical: dónde se permite que sople el viento
    a, b = shot["vprof"]
    prof = np.clip((YY / H - a) / max(b - a, 1e-3), 0, 1)
    prof = np.clip(np.sin(np.clip(prof, 0, 1) * math.pi), 0.0, 1.0) ** 0.6  # 0 en bordes, 1 al medio
    shot["_rgb"] = rgb
    shot["_sway"] = (tw * prof).astype(np.float32)
    shot["_light"] = light_weight(rgb)
    rnd = np.random.default_rng(abs(hash(shot["id"])) % 2**31)
    n = shot["dust"]
    if n:
        x0, y0, x1, y1 = shot["dust_box"]
        shot["_dust"] = dict(
            x=rnd.uniform(x0, x1, n) * W, y=rnd.uniform(y0, y1, n) * H,
            r=rnd.uniform(1.4, 4.2, n), sp=rnd.uniform(5, 26, n),
            ph=rnd.uniform(0, 2 * math.pi, n), am=rnd.uniform(6, 30, n),
            al=rnd.uniform(0.12, 0.42, n))
    return shot


def render_shot_frame(shot, u):
    """u: 0..1 dentro del plano."""
    rgb = shot["_rgb"]; sway = shot["_sway"]
    t = u * (shot["end"] - shot["start"]) * shot["speed"]

    # --- viento: campo de desplazamiento suave y coherente ---
    k1, k2 = 2 * math.pi / 560.0, 2 * math.pi / 330.0
    ph = t * 2.0
    dx = (np.sin(XX * k1 * 0.6 + YY * k1 + ph) * 0.62
          + np.sin(XX * k2 + YY * k2 * 0.4 - ph * 1.37) * 0.38)
    dy = (np.cos(XX * k2 * 0.5 - YY * k1 * 0.8 + ph * 0.9) * 0.55
          + np.sin(XX * k1 - YY * k2 * 0.7 + ph * 1.6) * 0.45)
    gust = 0.72 + 0.28 * math.sin(t * 1.1 + 0.6)
    dx = dx * sway * shot["wind"] * gust
    dy = dy * sway * shot["wind_y"] * gust
    out = bilinear_remap(rgb, XX + dx, YY + dy)

    # --- la luz late ---
    lw = shot["_light"]
    pulse = (math.sin(2 * math.pi * shot["light_hz"] * t)
             + 0.35 * math.sin(2 * math.pi * shot["light_hz"] * 2.7 * t + 1.1))
    k = 1.0 + shot["light_amp"] * pulse * 0.5
    warm = np.stack([lw * 26.0, lw * 17.0, lw * 5.0], axis=2)
    out = out * (1.0 + (k - 1.0) * lw[..., None]) + warm * (k - 1.0)

    # --- polvo suspendido ---
    d = shot.get("_dust")
    if d is not None:
        lay = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(lay)
        for i in range(len(d["x"])):
            x = d["x"][i] + math.sin(t * 0.7 + d["ph"][i]) * d["am"][i]
            y = d["y"][i] - t * d["sp"][i]
            y = y % H
            r = d["r"][i]
            dr.ellipse([x - r, y - r, x + r, y + r], fill=int(255 * d["al"][i]))
        m = np.asarray(lay.filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) / 255.0
        m = m * np.clip(lw * 1.8 + 0.18, 0, 1)      # sólo se ve donde hay luz
        out = out + m[..., None] * np.array([210.0, 196.0, 150.0])

    return np.clip(out, 0, 255)


# ---------------------------------------------------------------- texto
def text_w(d, s, f, ls=0):
    if not ls: return d.textlength(s, font=f)
    return sum(d.textlength(c, font=f) for c in s) + ls * max(0, len(s) - 1)

def draw_mid(d, cx, y, s, f, fill, ls=0):
    x = cx - text_w(d, s, f, ls) / 2
    if not ls:
        d.text((x, y), s, font=f, fill=fill); return
    for c in s:
        d.text((x, y), c, font=f, fill=fill); x += d.textlength(c, font=f) + ls

OVERLAY = [
    dict(at=0.30, until=2.15, top=1140,
         lines=[("title", "Heredaste la casa"), ("gold", "con tus hermanos.")]),
    dict(at=2.50, until=4.32, top=1180, seal=("SÍ", GOLD),
         lines=[("text", "Venderla entera, los tres juntos")]),
    dict(at=4.66, until=6.32, top=1180, seal=("NO", BRICK),
         lines=[("text", "Vender tu parte, vos solo")]),
    dict(at=6.62, until=8.00, top=1020,
         lines=[("title", "Primero,"), ("gold_big", "la partición."), ("brand", "ESTUDIO JURÍDICO PJF")]),
]

VEILS = {}
def veil(top):
    if top in VEILS: return VEILS[top]
    fs = max(0.08, (top - 150) / H); fe = min(0.99, (top + 150) / H)
    v = np.zeros((H, 1), np.float32)
    ys = np.arange(H) / H
    k = np.clip((ys - fs) / max(fe - fs, 1e-3), 0, 1) ** 1.5
    v[:, 0] = 0.70 * k
    m = np.repeat(v, W, axis=1)
    m = blur_np(m * 255, 4) / 255.0
    VEILS[top] = m
    return m


def seal_on(im, cx, cy, label, color, prog):
    if prog <= 0: return
    e = ease_out_back(clamp(prog)); sc = 0.55 + 0.45 * e
    a = int(255 * clamp(prog * 2)); r = int(88 * sc)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (a,), width=max(3, int(5 * sc)))
    f = lora(int(104 * sc), "Bold"); asc, desc = f.getmetrics()
    draw_mid(d, cx, cy - (asc + desc) // 2, label, f, color + (a,))
    im.alpha_composite(lay)


def apply_overlay(arr, t):
    """arr float HxWx3 -> PIL RGBA con texto."""
    for blk in OVERLAY:
        if not (blk["at"] - 0.05 <= t <= blk["until"] + 0.30): continue
        al = clamp(min(clamp((t - blk["at"]) / 0.55), 1 - clamp((t - blk["until"]) / 0.30)))
        if al <= 0: continue
        m = veil(blk["top"]) * al
        arr = arr * (1 - m[..., None]) + np.array(NAVY, np.float32) * m[..., None]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d0 = ImageDraw.Draw(im)
    d0.rectangle([0, 0, W, 8], fill=GOLD + (255,))

    for blk in OVERLAY:
        if not (blk["at"] - 0.05 <= t <= blk["until"] + 0.30): continue
        fin = clamp((t - blk["at"]) / 0.55)
        al = clamp(min(fin, 1 - clamp((t - blk["until"]) / 0.30)))
        if al <= 0: continue
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        y = blk["top"]
        for kind, txt in blk["lines"]:
            if kind == "title": f, col, ls = lora(84, "SemiBold"), CREAM, 0
            elif kind == "gold": f, col, ls = lora(84, "Bold"), GOLD, 0
            elif kind == "gold_big": f, col, ls = lora(102, "Bold"), GOLD, 0
            elif kind == "text": f, col, ls = pop(50, "Medium"), CREAM, 0
            elif kind == "brand": f, col, ls = mono(30), CREAM, 7; y += 62
            else: continue
            asc, desc = f.getmetrics()
            rise = int(44 * (1 - ease_out_cubic(fin)))
            draw_mid(d, W // 2, y + rise, txt, f, col + (int(255 * al),), ls)
            y += int((asc + desc) * 1.14) + (14 if kind == "brand" else 0)
        if blk["lines"][-1][0] == "brand":
            draw_mid(d, W // 2, y + 12, "MARTÍNEZ · SAN ISIDRO", mono(25), GOLD + (int(235 * al),), 6)
        im.alpha_composite(lay)
        if "seal" in blk:
            lbl, col = blk["seal"]
            seal_on(im, W // 2, blk["top"] + 206, lbl, col, min(clamp((t - blk["at"] - 0.40) / 0.5), al * 2))

    if 2.55 <= t <= 6.40:
        a = int(170 * clamp(min((t - 2.55) / 0.4, (6.40 - t) / 0.4, 1.0)))
        draw_mid(ImageDraw.Draw(im), W // 2, 1744, "DTR 4/2026  ·  ART. 3", mono(27), CREAM + (a,), 5)
    return im


def main():
    os.makedirs(FRAMES, exist_ok=True)
    for s in SHOTS: prepare(s)
    for i in range(NFR):
        t = i / FPS
        sh = SHOTS[-1]
        for s in SHOTS:
            if s["start"] <= t < s["end"]: sh = s; break
        u = clamp((t - sh["start"]) / max(sh["end"] - sh["start"], 1e-6))
        arr = render_shot_frame(sh, u)
        # corte suave entre planos
        for s in SHOTS[1:]:
            if abs(t - s["start"]) < 0.10:
                k = 1 - abs(t - s["start"]) / 0.10
                arr = arr * (1 - 0.72 * k) + np.array(NAVY, np.float32) * (0.72 * k)
        im = apply_overlay(arr, t)
        im.convert("RGB").save(os.path.join(FRAMES, "f%04d.png" % i), compress_level=1)
        if i % 30 == 0: print("frame", i, "/", NFR, flush=True)

    out = os.path.normpath(os.path.join(HERE, "..", "reels", "Reel_Particion_Vivo_8s.mp4"))
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(FRAMES, "f%04d.png"),
                    "-f", "lavfi", "-t", str(DUR), "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
                    "-crf", "18", "-preset", "medium", "-movflags", "+faststart",
                    "-c:a", "aac", "-b:a", "96k", "-shortest", out], check=True, capture_output=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
