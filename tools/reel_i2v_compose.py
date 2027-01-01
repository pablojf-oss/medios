#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Toma los clips animados (uno por plano), los encadena a 1080x1920 / 30 fps y
sobreimprime el texto con la tipografía de las placas.
Uso: python reel_i2v_compose.py --clips DIR --out reels/Reel_Particion_v2.mp4
"""
import os, sys, math, argparse, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
NAVY = (10, 26, 46); CREAM = (243, 240, 233); GOLD = (198, 162, 76); BRICK = (176, 70, 52)
FONTDIR = os.environ.get("PJF_FONTS", "/usr/share/fonts/truetype/google-fonts")
LORA = os.path.join(FONTDIR, "Lora-Variable.ttf")
POP = os.path.join(FONTDIR, "Poppins-{}.ttf")
MONO = os.environ.get("PJF_MONO", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel_i2v_spec import SHOTS, OVERLAY, CREDIT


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
    t -= 1; return t*t*((s+1)*t + s) + 1

def text_w(d, s, f, ls=0):
    if not ls: return d.textlength(s, font=f)
    return sum(d.textlength(c, font=f) for c in s) + ls * max(0, len(s)-1)

def draw_mid(d, cx, y, s, f, fill, ls=0):
    x = cx - text_w(d, s, f, ls) / 2
    if not ls:
        d.text((x, y), s, font=f, fill=fill); return
    for c in s:
        d.text((x, y), c, font=f, fill=fill); x += d.textlength(c, font=f) + ls


def base_video(clipdir, tmp):
    """Encadena los clips al largo pedido por cada plano, 1080x1920, 30 fps."""
    parts = []
    for sh in SHOTS:
        src = os.path.join(clipdir, sh["id"] + ".mp4")
        if not os.path.exists(src):
            raise SystemExit("falta el clip: " + src)
        out = os.path.join(tmp, sh["id"] + "_norm.mp4")
        # escala cubriendo 1080x1920, recorta al centro, ajusta a la duración
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},fps={FPS}")
        subprocess.run(["ffmpeg","-y","-i",src,"-vf",vf,"-t",str(sh["dur"]),
                        "-an","-c:v","libx264","-crf","16","-preset","fast",out],
                       check=True, capture_output=True)
        parts.append(out)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        for p in parts: fh.write("file '%s'\n" % p)
    cat = os.path.join(tmp, "base.mp4")
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,
                    "-c:v","libx264","-crf","16","-preset","fast","-an",cat],
                   check=True, capture_output=True)
    return cat


def explode(video, framedir):
    os.makedirs(framedir, exist_ok=True)
    subprocess.run(["ffmpeg","-y","-i",video,os.path.join(framedir,"f%04d.png")],
                   check=True, capture_output=True)
    return sorted(os.listdir(framedir))


def veil_for(block_top):
    """Velo inferior, igual criterio que las placas: arranca arriba del texto."""
    fs = max(0.10, (block_top - 200) / H); fe = min(0.99, (block_top + 120) / H)
    v = Image.new("L", (1, H))
    for y in range(H):
        t = y / H
        if t <= fs: a = 0
        elif t >= fe: a = 214
        else: a = int(214 * (((t - fs) / (fe - fs)) ** 1.25))
        v.putpixel((0, y), a)
    return v.resize((W, H)).filter(ImageFilter.GaussianBlur(4))


VEIL_CACHE = {}
def get_veil(bt):
    if bt not in VEIL_CACHE: VEIL_CACHE[bt] = veil_for(bt)
    return VEIL_CACHE[bt]


def seal(base, cx, cy, label, color, prog):
    if prog <= 0: return
    e = ease_out_back(clamp(prog)); sc = 0.55 + 0.45 * e
    a = int(255 * clamp(prog * 2)); r = int(92 * sc)
    lay = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=color + (a,), width=max(3, int(5*sc)))
    f = lora(int(112 * sc), "Bold"); asc, desc = f.getmetrics()
    draw_mid(d, cx, cy - (asc+desc)//2, label, f, color + (a,))
    base.alpha_composite(lay)


def draw_overlay(im, t):
    d0 = ImageDraw.Draw(im)
    # filete dorado superior, siempre
    d0.rectangle([0, 0, W, 8], fill=GOLD + (255,))

    for blk in OVERLAY:
        if not (blk["at"] - 0.05 <= t <= blk["until"] + 0.25):
            continue
        fin = clamp((t - blk["at"]) / 0.55)
        fout = 1.0 - clamp((t - blk["until"]) / 0.25)
        alpha = clamp(min(fin, fout))
        if alpha <= 0: continue

        kinds = [k for k, _ in blk["lines"]]
        has_seal = any(k.startswith("seal") for k in kinds)
        block_top = 1180 if has_seal else 1080
        im.alpha_composite(Image.composite(
            Image.new("RGBA", (W, H), NAVY + (255,)),
            Image.new("RGBA", (W, H), (0,0,0,0)),
            get_veil(block_top).point(lambda v: int(v * alpha))))

        lay = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(lay)
        y = block_top
        for kind, txt in blk["lines"]:
            if kind == "title":
                f = lora(84, "SemiBold"); col = CREAM
            elif kind == "gold":
                f = lora(84, "Bold"); col = GOLD
            elif kind == "gold_big":
                f = lora(104, "Bold"); col = GOLD
            elif kind == "text":
                f = pop(50, "Medium"); col = CREAM
            elif kind == "brand":
                f = mono(30); col = CREAM
            else:
                continue
            asc, desc = f.getmetrics()
            rise = int(46 * (1 - ease_out_cubic(fin)))
            ls = 7 if kind == "brand" else 0
            if kind == "brand": y += 34
            draw_mid(d, W//2, y + rise, txt, f, col + (int(255*alpha),), ls)
            y += int((asc + desc) * 1.14)
        lay.putalpha(lay.split()[3].point(lambda v: int(v * alpha)))
        im.alpha_composite(lay)

        for kind, txt in blk["lines"]:
            if kind == "seal_si":
                seal(im, W//2, block_top + 214, txt, GOLD, (t - blk["at"] - 0.45)/0.5 if fout > 0.9 else fout)
            elif kind == "seal_no":
                seal(im, W//2, block_top + 214, txt, BRICK, (t - blk["at"] - 0.45)/0.5 if fout > 0.9 else fout)

        if blk is OVERLAY[-1]:
            f = mono(25)
            draw_mid(d0, W//2, block_top + 330, "MARTÍNEZ · SAN ISIDRO", f,
                     GOLD + (int(230*alpha),), 6)

    # crédito de norma durante los planos 2 y 3
    if 2.6 <= t <= 6.5:
        a = int(170 * clamp(min((t-2.6)/0.4, (6.5-t)/0.4, 1.0)))
        draw_mid(d0, W//2, 1742, CREDIT, mono(27), CREAM + (a,), 5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tmp", default="/tmp/reelv2")
    a = ap.parse_args()
    shutil.rmtree(a.tmp, ignore_errors=True); os.makedirs(a.tmp)
    base = base_video(a.clips, a.tmp)
    fd = os.path.join(a.tmp, "frames"); names = explode(base, fd)
    od = os.path.join(a.tmp, "out"); os.makedirs(od, exist_ok=True)
    for i, n in enumerate(names):
        t = i / FPS
        im = Image.open(os.path.join(fd, n)).convert("RGBA")
        draw_overlay(im, t)
        im.convert("RGB").save(os.path.join(od, "f%04d.png" % i), compress_level=1)
        if i % 50 == 0: print("frame", i, "/", len(names), flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",os.path.join(od,"f%04d.png"),
                    "-f","lavfi","-t",str(len(names)/FPS),"-i",
                    "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-c:v","libx264","-profile:v","high","-pix_fmt","yuv420p",
                    "-crf","18","-preset","medium","-movflags","+faststart",
                    "-c:a","aac","-b:a","96k","-shortest", a.out], check=True, capture_output=True)
    print("wrote", a.out, os.path.getsize(a.out), "bytes")


if __name__ == "__main__":
    main()
