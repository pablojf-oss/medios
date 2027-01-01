#!/usr/bin/env python3
"""
Reel PJF — "Heredaste la casa con tus hermanos" (8 s, 1080x1920, 30 fps)
Tema: DTR 4/2026 (Registro de la Propiedad PBA), art. 3.
Animacion 100% procedural: sin fotos, sin personas, sin tipografias ajenas.
"""
import math, os, subprocess, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 8.0
NFR = int(FPS * DUR)
OUT = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(OUT, "_frames_particion")

NAVY = (10, 26, 46)
CREAM = (243, 240, 233)
GOLD = (198, 162, 76)
BRICK = (176, 70, 52)

LORA = "/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-{}.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def lora(size, weight="Bold"):
    f = ImageFont.truetype(LORA, size)
    f.set_variation_by_name(weight)
    return f


def pop(size, w="Regular"):
    return ImageFont.truetype(POP.format(w), size)


def mono(size):
    return ImageFont.truetype(MONO, size)


# ---------- easing ----------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    return 3 * t * t - 2 * t * t * t


def ease_out_back(t, s=1.70158):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def damped_bounce(t):
    """0 -> out -> bounce back to 0, with damping."""
    if t <= 0:
        return 0.0
    return math.exp(-3.2 * t) * math.sin(7.5 * math.pi * t) / (1 + 2.5 * t)


# ---------- background ----------
def build_background():
    """Painterly navy canvas, oversized for the slow zoom."""
    bw, bh = int(W * 1.22), int(H * 1.22)
    bg = Image.new("RGB", (bw, bh), NAVY)
    d = ImageDraw.Draw(bg)
    # vertical gradient navy -> deeper teal
    for y in range(bh):
        t = y / bh
        r = int(10 + 8 * t)
        g = int(26 + 20 * t - 6 * t * t)
        b = int(46 + 22 * t - 8 * t * t)
        d.line([(0, y), (bw, y)], fill=(r, g, b))
    # painterly brush noise, two octaves (broad wash + impasto strokes)
    rnd = random.Random(7)
    for octave, (count, rmin, rmax, blur, tint_rgb, amt) in enumerate([
        (900, 30, 120, 26, (34, 64, 78), 0.60),
        (2200, 8, 38, 9, (52, 84, 92), 0.34),
    ]):
        noise = Image.new("L", (bw // 4, bh // 4), 0)
        nd = ImageDraw.Draw(noise)
        for _ in range(count):
            x = rnd.randrange(noise.width)
            y = rnd.randrange(noise.height)
            rr = rnd.randint(rmin, rmax)
            ang = rnd.choice([0, 0, 0, 1])
            v = rnd.randint(0, 70)
            if ang:
                nd.ellipse([x - rr // 3, y - rr, x + rr // 3, y + rr], fill=v)
            else:
                nd.ellipse([x - rr, y - rr // 3, x + rr, y + rr // 3], fill=v)
        noise = noise.resize((bw, bh), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
        tint = Image.new("RGB", (bw, bh), tint_rgb)
        bg = Image.composite(tint, bg, noise.point(lambda v: int(v * amt)))
    # warm scumble in the lower third, like light off a floor
    warm = Image.new("L", (bw, bh), 0)
    wd = ImageDraw.Draw(warm)
    for i in range(40):
        y = int(bh * (0.62 + i * 0.010))
        wd.ellipse([-bw // 3, y, bw + bw // 3, y + bh // 7], fill=4)
    warm = warm.filter(ImageFilter.GaussianBlur(70))
    bg = Image.composite(Image.new("RGB", (bw, bh), (96, 80, 44)), bg, warm)
    bg = bg.filter(ImageFilter.GaussianBlur(1.0))
    return bg


def gold_glow(size, radius, strength):
    g = Image.new("L", (radius * 2, radius * 2), 0)
    gd = ImageDraw.Draw(g)
    for i in range(radius, 0, -8):
        v = int(strength * (1 - i / radius) ** 2)
        gd.ellipse([radius - i, radius - i, radius + i, radius + i], fill=v)
    return g.filter(ImageFilter.GaussianBlur(radius // 4))


BG = build_background()
GLOW = gold_glow(None, 560, 225)


def frame_background(t):
    """t in 0..1 over the whole reel."""
    zoom = 1.00 + 0.07 * t
    cw, ch = int(W / zoom * 1.22 / 1.22), int(H / zoom * 1.22 / 1.22)
    cw = int(W * (1.22 / (1.22 * zoom)) * 1.22)
    # simpler: crop a window that shrinks as zoom grows
    vw, vh = int(W * 1.18 / zoom), int(H * 1.18 / zoom)
    dx = int((BG.width - vw) * (0.5 + 0.06 * math.sin(t * 2.0)))
    dy = int((BG.height - vh) * (0.5 - 0.05 * t))
    im = BG.crop((dx, dy, dx + vw, dy + vh)).resize((W, H), Image.LANCZOS)
    # drifting gold glow
    gx = int(W * (0.22 + 0.5 * t))
    gy = int(H * (0.30 + 0.18 * math.sin(t * 1.7)))
    layer = Image.new("RGB", (W, H), (120, 96, 40))
    mask = Image.new("L", (W, H), 0)
    mask.paste(GLOW, (gx - GLOW.width // 2, gy - GLOW.height // 2))
    im = Image.composite(layer, im, mask.point(lambda v: int(v * 0.42)))
    return im


# ---------- text helpers ----------
def text_w(d, s, f, ls=0):
    if not ls:
        return d.textlength(s, font=f)
    return sum(d.textlength(c, font=f) for c in s) + ls * (len(s) - 1)


def draw_ls(d, xy, s, f, fill, ls=0, anchor_mid=False):
    x, y = xy
    if anchor_mid:
        x -= text_w(d, s, f, ls) / 2
    if not ls:
        d.text((x, y), s, font=f, fill=fill)
        return
    for c in s:
        d.text((x, y), c, font=f, fill=fill)
        x += d.textlength(c, font=f) + ls


def reveal_line(base, s, f, color, cy, prog, ls=0, rise=58):
    """Line rises from a mask as prog 0->1."""
    if prog <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    e = ease_out_cubic(clamp(prog))
    off = int(rise * (1 - e))
    asc, desc = f.getmetrics()
    y = cy - (asc + desc) // 2 + off
    draw_ls(ld, (W // 2, y), s, f, color + (int(255 * clamp(prog * 1.5)),), ls, anchor_mid=True)
    # clip: nothing shows below the baseline band until it has risen
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle([0, cy - (asc + desc) // 2 - 12, W, cy + (asc + desc) // 2 + 10], fill=255)
    layer.putalpha(Image.composite(layer.split()[3], Image.new("L", (W, H), 0), mask))
    base.alpha_composite(layer)


# ---------- house geometry ----------
HX0, HX1 = 318, 762
HY_TOP, HY_EAVE, HY_BOT = 686, 852, 1168
APEX = ((HX0 + HX1) // 2, HY_TOP)
PATH = [
    (HX0 + 22, HY_BOT), (HX0 + 22, HY_EAVE), (HX0, HY_EAVE),
    APEX, (HX1, HY_EAVE), (HX1 - 22, HY_EAVE), (HX1 - 22, HY_BOT), (HX0 + 22, HY_BOT),
]


def seg_lengths(path):
    out = []
    for i in range(len(path) - 1):
        (x0, y0), (x1, y1) = path[i], path[i + 1]
        out.append(math.hypot(x1 - x0, y1 - y0))
    return out


SEGL = seg_lengths(PATH)
TOTL = sum(SEGL)


def draw_path_progress(d, prog, color, width=7):
    want = TOTL * clamp(prog)
    acc = 0.0
    for i, L in enumerate(SEGL):
        (x0, y0), (x1, y1) = PATH[i], PATH[i + 1]
        if acc + L <= want:
            d.line([(x0, y0), (x1, y1)], fill=color, width=width)
        elif acc < want:
            f = (want - acc) / L
            d.line([(x0, y0), (x0 + (x1 - x0) * f, y0 + (y1 - y0) * f)], fill=color, width=width)
            break
        else:
            break
        acc += L


def dashed_v(d, x, y0, y1, color, width=4, dash=16, gap=12, prog=1.0):
    y = y0
    end = y0 + (y1 - y0) * clamp(prog)
    while y < end:
        d.line([(x, y), (x, min(y + dash, end))], fill=color, width=width)
        y += dash + gap


def seal(base, cx, cy, label, color, prog, fsize=118):
    if prog <= 0:
        return
    e = ease_out_back(clamp(prog))
    sc = 0.55 + 0.45 * e
    a = int(255 * clamp(prog * 2))
    r = int(96 * sc)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (a,), width=max(3, int(5 * sc)))
    f = lora(int(fsize * sc), "Bold")
    asc, desc = f.getmetrics()
    draw_ls(ld, (cx, cy - (asc + desc) // 2), label, f, color + (a,), anchor_mid=True)
    base.alpha_composite(layer)


# ---------- scenes ----------
def scene1(base, t):
    """0.30 - 2.50 : el gancho"""
    p = (t - 0.30) / 1.00
    reveal_line(base, "Heredaste la casa", lora(92, "Bold"), CREAM, 846, p)
    p2 = (t - 0.62) / 1.00
    reveal_line(base, "con tus hermanos.", lora(92, "Bold"), CREAM, 964, p2)
    # gold rule draws under
    pr = clamp((t - 1.25) / 0.85)
    if pr > 0:
        d = ImageDraw.Draw(base)
        half = int(196 * ease_out_cubic(pr))
        d.line([(W // 2 - half, 1062), (W // 2 + half, 1062)], fill=GOLD + (255,), width=5)


THIRD = (HX1 - 22 - (HX0 + 22)) / 3.0
XA = int(HX0 + 22 + THIRD)
XB = int(HX0 + 22 + 2 * THIRD)
WALL_X = 900


def house_layer(t, split_prog, detach_dx=0.0, wall_hit=0.0):
    """House with the roof always whole; only the right third of the BODY detaches."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    if detach_dx == 0.0:
        draw_path_progress(d, 1.0, GOLD + (255,))
        dashed_v(d, XA, HY_EAVE + 8, HY_BOT - 6, GOLD + (210,), prog=split_prog)
        dashed_v(d, XB, HY_EAVE + 8, HY_BOT - 6, GOLD + (210,), prog=split_prog)
        return layer

    # --- static: whole house minus the right-third body cell ---
    stat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stat)
    draw_path_progress(sd, 1.0, GOLD + (255,))
    dashed_v(sd, XA, HY_EAVE + 8, HY_BOT - 6, GOLD + (210,))
    keep = Image.new("L", (W, H), 255)
    # erase only the cell interior + its right wall, never the roof
    ImageDraw.Draw(keep).rectangle([XB + 2, HY_EAVE + 6, W, HY_BOT + 6], fill=0)
    stat.putalpha(Image.composite(stat.split()[3], Image.new("L", (W, H), 0), keep))
    layer.alpha_composite(stat)

    # the empty socket it left behind
    dashed_v(d, XB, HY_EAVE + 8, HY_BOT - 6, GOLD + (120,))
    for xx in range(XB + 14, HX1 - 22, 26):
        d.line([(xx, HY_BOT - 6), (xx + 10, HY_BOT - 6)], fill=GOLD + (80,), width=3)

    # --- moving third: its own clean rectangle ---
    mov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(mov)
    md.rectangle([XB, HY_EAVE + 6, HX1 - 22, HY_BOT - 6], outline=GOLD + (255,), width=7)
    layer.alpha_composite(mov, (int(detach_dx), 0))

    if wall_hit > 0:
        wd = ImageDraw.Draw(layer)
        a = int(240 * clamp(wall_hit))
        wd.line([(WALL_X, HY_EAVE - 40), (WALL_X, HY_BOT + 40)], fill=BRICK + (a,), width=10)
        for yy in range(HY_EAVE - 30, HY_BOT + 36, 36):
            wd.line([(WALL_X + 6, yy), (WALL_X + 22, yy + 18)], fill=BRICK + (int(a * 0.5),), width=4)
    return layer


def scene2(base, t):
    """2.50 - 4.90 : se puede vender entera"""
    pd = clamp((t - 2.52) / 0.95)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_path_progress(d, pd, GOLD + (255,))
    sp = clamp((t - 3.30) / 0.55)
    third = (HX1 - 22 - (HX0 + 22)) / 3.0
    if sp > 0:
        dashed_v(d, int(HX0 + 22 + third), HY_EAVE + 8, HY_BOT - 6, GOLD + (210,), prog=sp)
        dashed_v(d, int(HX0 + 22 + 2 * third), HY_EAVE + 8, HY_BOT - 6, GOLD + (210,), prog=sp)
    base.alpha_composite(layer)

    pc = clamp((t - 3.62) / 0.55)
    if pc > 0:
        reveal_line(base, "Venderla entera, los tres juntos", pop(50, "Medium"), CREAM, 1330, pc, rise=34)
    seal(base, W // 2, 1540, "SÍ", GOLD, (t - 4.00) / 0.50)
    credit(base, t, 4.18)


def scene3(base, t):
    """4.90 - 6.60 : tu parte sola, no"""
    tt = t - 4.92
    TRAVEL = WALL_X - (HX1 - 22) - 8  # stops flush against the wall
    push = clamp(tt / 0.44)
    dx = TRAVEL * ease_out_cubic(push)
    hit = 0.0
    if tt > 0.44:
        # recoils off the wall and settles just short of it
        dx = TRAVEL - 74 * damped_bounce((tt - 0.44) / 0.80)
        hit = clamp((tt - 0.40) / 0.16)
    dx = min(dx, TRAVEL)
    base.alpha_composite(house_layer(t, 1.0, detach_dx=dx, wall_hit=hit))
    pc = clamp((tt - 0.30) / 0.50)
    if pc > 0:
        reveal_line(base, "Vender tu parte, vos solo", pop(50, "Medium"), CREAM, 1330, pc, rise=34)
    seal(base, W // 2, 1540, "NO", BRICK, (tt - 0.62) / 0.50)
    credit(base, t, 0.0)


def credit(base, t, since):
    if t < since:
        return
    a = int(170 * clamp((t - since) / 0.5))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    f = mono(27)
    draw_ls(ld, (W // 2, 1716), "DTR 4/2026  ·  ART. 3", f, CREAM + (a,), ls=5, anchor_mid=True)
    base.alpha_composite(layer)


def scene4(base, t):
    """6.60 - 8.00 : el cierre"""
    tt = t - 6.62
    reveal_line(base, "Primero,", lora(84, "SemiBold"), CREAM, 862, tt / 0.55, rise=44)
    reveal_line(base, "la partición.", lora(112, "Bold"), GOLD, 1000, (tt - 0.22) / 0.55, rise=52)
    pr = clamp((tt - 0.58) / 0.55)
    if pr > 0:
        d = ImageDraw.Draw(base)
        half = int(232 * ease_out_cubic(pr))
        d.line([(W // 2 - half, 1094), (W // 2 + half, 1094)], fill=GOLD + (255,), width=6)
    pf = clamp((tt - 0.74) / 0.50)
    if pf > 0:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        a = int(235 * pf)
        draw_ls(ld, (W // 2, 1288), "ESTUDIO JURÍDICO PJF", mono(31), CREAM + (a,), ls=7, anchor_mid=True)
        draw_ls(ld, (W // 2, 1344), "MARTÍNEZ · SAN ISIDRO", mono(25), GOLD + (a,), ls=6, anchor_mid=True)
        base.alpha_composite(layer)


def top_rule(base, t):
    d = ImageDraw.Draw(base)
    p = clamp(t / 0.9)
    d.line([(0, 4), (int(W * ease_out_cubic(p)), 4)], fill=GOLD + (255,), width=9)


def fade_between(base, t):
    """Short dips to deepen the cuts."""
    for cut in (2.50, 4.90, 6.60):
        d = abs(t - cut)
        if d < 0.11:
            k = 1 - d / 0.11
            veil = Image.new("RGBA", (W, H), NAVY + (int(168 * k),))
            base.alpha_composite(veil)


def render():
    os.makedirs(FR, exist_ok=True)
    for i in range(NFR):
        t = i / FPS
        base = frame_background(t / DUR).convert("RGBA")
        if t < 2.50:
            scene1(base, t)
        elif t < 4.90:
            scene2(base, t)
        elif t < 6.60:
            scene3(base, t)
        else:
            scene4(base, t)
        top_rule(base, t)
        fade_between(base, t)
        # gentle vignette
        base.convert("RGB").save(os.path.join(FR, f"f{i:04d}.png"), compress_level=1)
        if i % 40 == 0:
            print("frame", i, "/", NFR, flush=True)
    print("frames done")


def encode():
    out = os.path.join(OUT, "..", "reels", "Reel_Particion_8s.mp4")
    out = os.path.normpath(out)
    cmd = [
        "ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(FR, "f%04d.png"),
        "-f", "lavfi", "-t", str(DUR), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-crf", "19", "-preset", "medium", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "96k", "-shortest", out,
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    print("wrote", out, os.path.getsize(out), "bytes")
    return out


if __name__ == "__main__":
    render()
    encode()
