"""Навчальне відео для «Все про ОСББ»: правило двох стін і тип будинку (кадри малюються кодом).

python3 tools/explainer_walls.py <src_dir> <out_mp4>
src_dir: voice.wav + words.json озвучки t03_walls. Сцени прив'язані до індексів слів.
Схеми умовні: показують принцип з пояснень ДСНС, не інженерний розрахунок.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG = (240, 236, 228)
INK = (34, 38, 46)
RED = (226, 60, 56)
GREEN = (46, 160, 90)
PANEL = (196, 200, 208)
BRICK = (178, 92, 64)
MONO = (150, 156, 166)
DARK = (22, 26, 34)
BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
_fc = {}


def F(p, s):
    s = max(8, int(s))
    if (p, s) not in _fc:
        _fc[(p, s)] = ImageFont.truetype(p, s)
    return _fc[(p, s)]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def back(t):
    t = max(0.0, min(1.0, t))
    c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def ctext(d, xy, s, font, fill, stroke=0, sc=(255, 255, 255)):
    d.text(xy, s, font=font, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sc)


def person(d, x, y, s=1.0, col=INK):
    d.ellipse([x - 18 * s, y - 70 * s, x + 18 * s, y - 34 * s], fill=col)
    d.rounded_rectangle([x - 22 * s, y - 32 * s, x + 22 * s, y + 30 * s], radius=10 * s, fill=col)


def plan(d, t):
    """Квартира зверху: коридор між двома стінами, людина посередині."""
    x0, y0, x1, y1 = 140, 420, 940, 1180
    d.rectangle([x0, y0, x1, y1], fill=(250, 248, 242), outline=INK, width=14)
    d.rectangle([x0, 700, x1, 900], fill=(236, 230, 216))
    d.line([x0, 700, 560, 700], fill=INK, width=14)
    d.line([660, 700, x1, 700], fill=INK, width=14)
    d.line([x0, 900, 420, 900], fill=INK, width=14)
    d.line([520, 900, x1, 900], fill=INK, width=14)
    for wx in (300, 700):  # вікна
        d.line([wx, y0, wx + 140, y0], fill=(120, 180, 230), width=14)
        d.line([wx, y1, wx + 140, y1], fill=(120, 180, 230), width=14)
    person(d, 760, 830, 1.1)
    pulse = 0.5 + 0.5 * math.sin(t * 6)
    d.line([760, 600, 760, 700], fill=RED, width=int(6 + 4 * pulse))
    d.line([760, 900, 760, 1000], fill=RED, width=int(6 + 4 * pulse))
    d.text((800, 640), "1", font=F(BLACK, 60), fill=RED, anchor="lm")
    d.text((800, 960), "2", font=F(BLACK, 60), fill=RED, anchor="lm")


def bld(d, x, y, w, h, kind, crack=0.0, fall=0.0, glow=0.0):
    """Будинок у розрізі. fall: 0..1 складання панелей; crack: локальна діра."""
    floors = 6
    fh = h / floors
    for f in range(floors):
        top = y + f * fh
        if kind == "panel":
            drop = fall * (floors - f) * 40 * ease(fall * 1.5)
            ang = fall * (12 if f % 2 else -10)
            cx = x + w / 2 + (f % 2 * 2 - 1) * fall * 30
            pts = []
            for px, py in ((-w / 2, 0), (w / 2, 0), (w / 2, fh - 8), (-w / 2, fh - 8)):
                a = math.radians(ang)
                pts.append((cx + px * math.cos(a) - py * math.sin(a), top + drop + px * math.sin(a) + py * math.cos(a)))
            d.polygon(pts, fill=PANEL, outline=INK)
        elif kind == "brick":
            d.rectangle([x, top, x + w, top + fh], fill=BRICK, outline=(110, 54, 36), width=3)
            for r in range(0, int(fh), 22):
                off = 0 if (r // 22) % 2 else 20
                for c in range(-1, int(w // 40) + 1):
                    bx = x + c * 40 + off
                    if x <= bx <= x + w:
                        d.line([bx, top + r, bx, top + r + 22], fill=(140, 70, 48), width=2)
                d.line([x, top + r, x + w, top + r], fill=(140, 70, 48), width=2)
        else:
            d.rectangle([x, top, x + w, top + fh], fill=MONO, outline=(90, 94, 104), width=3)
        if kind != "panel" or fall < 0.05:
            for wx in (x + w * 0.18, x + w * 0.58):
                d.rectangle([wx, top + fh * 0.28, wx + w * 0.24, top + fh * 0.7], fill=(214, 230, 244))
    if kind == "brick" and crack > 0:
        r = 70 * ease(crack)
        cx, cy = x + w * 0.65, y + fh * 1.5
        d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=DARK)
    if glow > 0:
        d.rectangle([x - 10, y - 10, x + w + 10, y + h + 10], outline=GREEN, width=int(10 * glow))


def main():
    src, out = Path(sys.argv[1]), sys.argv[2]
    T = [w[1] for w in json.load(open(src / "words.json"))]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src / "voice.wav")]))
    b = {k: T[i] for k, i in dict(types=9, panel=13, brick=20, wall=26, gyps=33, shelter=36, end=47).items()}
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(int(dur * FPS) + 1):
        t = fi / FPS
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        if t < b["types"]:
            plan(d, t)
            ctext(d, (W / 2, 300), "ПРАВИЛО 2 СТІН", F(BLACK, 92), INK)
            if t > T[3] - 0.1:
                k = back((t - T[3] + 0.1) / 0.35)
                d.line([200, 1060, 880, 1060], fill=RED, width=0)
                ctext(d, (W / 2, 1090), "НЕ ГАРАНТІЯ", F(BLACK, 100 * max(0.2, k)), RED, 8)
        elif t < b["wall"]:
            xs = (90, 400, 710)
            kinds = ("panel", "brick", "mono")
            names = ("ПАНЕЛЬ", "ЦЕГЛА", "МОНОЛІТ")
            for i in range(3):
                st = b["types"] + i * 0.25
                if t < st:
                    continue
                k = back((t - st) / 0.4)
                y = 460 + (1 - k) * 300
                fall = ease((t - T[16]) / 1.6) if t > T[16] else 0.0
                crack = ease((t - T[21]) / 0.6) if t > T[21] else 0.0
                glow = ease((t - T[24]) / 0.5) if t > T[24] else 0.0
                bld(d, xs[i], y, 280, 600, kinds[i], crack=crack if i == 1 else 0, fall=fall if i == 0 else 0, glow=glow if i == 2 else 0)
                col = RED if (i == 0 and t > b["panel"]) else (GREEN if (i == 2 and t > T[24]) else INK)
                ctext(d, (xs[i] + 140, 1140), names[i], F(BLACK, 54), col)
            if t > b["panel"] and t < b["brick"]:
                ctext(d, (230, 380), "КАРТКОВИЙ", F(BLACK, 46), RED)
                ctext(d, (230, 330), "ЯК", F(BLACK, 40), RED)
        elif t < b["gyps"]:
            k = ease((t - b["wall"]) / 0.6)
            wall_w = 360 * k
            d.rectangle([W / 2 - wall_w / 2, 380, W / 2 + wall_w / 2, 1000], fill=BRICK, outline=(110, 54, 36), width=6)
            for r in range(380, 1000, 40):
                d.line([W / 2 - wall_w / 2, r, W / 2 + wall_w / 2, r], fill=(140, 70, 48), width=3)
            if k >= 1:
                d.line([W / 2 - 180, 1040, W / 2 + 180, 1040], fill=INK, width=6)
                for xx in (W / 2 - 180, W / 2 + 180):
                    d.line([xx, 1020, xx, 1060], fill=INK, width=6)
                ctext(d, (W / 2, 1110), "50+ см", F(BLACK, 96), GREEN)
        elif t < b["shelter"]:
            d.rectangle([W / 2 - 14, 380, W / 2 + 14, 1100], fill=(236, 236, 232), outline=(170, 170, 170), width=3)
            k = (t - b["gyps"]) / 1.2
            x = -100 + (W + 200) * min(1, k)
            d.polygon([(x, 720), (x - 90, 690), (x - 90, 750)], fill=DARK)
            if x > W / 2:
                for j in range(6):
                    a = math.radians(-40 + j * 16)
                    d.line([W / 2, 720, W / 2 + math.cos(a) * 90, 720 + math.sin(a) * 90], fill=(170, 170, 170), width=6)
            ctext(d, (W / 2, 300), "ГІПСОКАРТОН", F(BLACK, 90), INK)
            ctext(d, (W / 2, 1110), "НЕ РЯТУЄ", F(BLACK, 100), RED)
        elif t < b["end"]:
            bld(d, 330, 360, 420, 600, "mono")
            d.rectangle([250, 1000, 830, 1180], fill=(120, 124, 132), outline=INK, width=6)
            ctext(d, (540, 1090), "УКРИТТЯ", F(BLACK, 80), (255, 255, 255))
            k = ease((t - b["shelter"]) / 1.0)
            ay = 420 + 520 * k
            d.line([900, 420, 900, ay], fill=GREEN, width=18)
            d.polygon([(870, ay), (930, ay), (900, ay + 50)], fill=GREEN)
            person(d, 900, 440 + 520 * k, 0.9, GREEN)
        else:
            k = ease((t - b["end"]) / 0.5)
            im.paste(DARK, [0, 0, W, H])
            d = ImageDraw.Draw(im)
            ctext(d, (W / 2, 720), "УСЕ ПРО", F(BLACK, 110), (255, 255, 255))
            ctext(d, (W / 2, 860), "ОСББ", F(BLACK, 150 * max(0.2, k)), (255, 205, 60))
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    ff.wait()
    print("dur", dur)


if __name__ == "__main__":
    main()
