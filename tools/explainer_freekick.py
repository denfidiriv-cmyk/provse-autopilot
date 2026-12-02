"""Спортивна схема для «Все про спорт»: Реал Сосьєдад 0:4 Реал Мадрид, штрафний Гюлера (кадри малюються кодом).

python3 tools/explainer_freekick.py <src_dir> <out_mp4>
src_dir: voice.wav + words.json. Схематична реконструкція, траєкторія умовна. Без логотипів клубів.
Сцени прив'язані до індексів слів озвучки t02_rma.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
GRASS1, GRASS2 = (38, 120, 62), (44, 132, 70)
LINE = (235, 245, 235)
RMA = (250, 250, 250)
RSO = (30, 90, 190)
GOLD = (255, 205, 60)
RED = (230, 57, 70)
DARK = (14, 20, 30)
BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


def F(path, size):
    return ImageFont.truetype(path, size)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def back(t):  # пружний виліт
    t = max(0.0, min(1.0, t))
    c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def ctext(d, xy, s, font, fill, stroke=0, sc=(0, 0, 0)):
    d.text(xy, s, font=font, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=sc)


def pitch(im, zoom=1.0, cy=700):
    """Штрафний майданчик зверху, ворота вгорі. zoom/cy = камера."""
    d = ImageDraw.Draw(im)
    for i in range(0, H, 120):
        d.rectangle([0, i, W, i + 60], fill=GRASS2)
    def P(x, y):
        return (W / 2 + (x - W / 2) * zoom, cy + (y - 700) * zoom)
    lw = max(4, int(6 * zoom))
    # лінія воріт, штрафний, воротарський, дуга
    d.line([P(0, 300), P(W, 300)], fill=LINE, width=lw)
    d.rectangle([*P(140, 300), *P(940, 760)], outline=LINE, width=lw)
    d.rectangle([*P(360, 300), *P(720, 450)], outline=LINE, width=lw)
    a, b = P(400, 660), P(680, 860)
    d.arc([a[0], a[1], b[0], b[1]], 20, 160, fill=LINE, width=lw)
    d.ellipse([*P(532, 632), *P(548, 648)], fill=LINE)
    # ворота з сіткою
    g0, g1 = P(440, 240), P(640, 300)
    for k in range(0, 21):
        x = g0[0] + (g1[0] - g0[0]) * k / 20
        d.line([x, g0[1], x, g1[1]], fill=(200, 210, 200), width=1)
    for k in range(0, 7):
        y = g0[1] + (g1[1] - g0[1]) * k / 6
        d.line([g0[0], y, g1[0], y], fill=(200, 210, 200), width=1)
    d.rectangle([g0[0], g0[1], g1[0], g1[1]], outline=(255, 255, 255), width=lw + 2)
    return P


def player(d, p, col, r=26, label=None, font=None, ring=None):
    x, y = p
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(20, 20, 20), width=4)
    if ring:
        d.ellipse([x - r - 10, y - r - 10, x + r + 10, y + r + 10], outline=ring, width=6)
    if label:
        ctext(d, (x, y + r + 34), label, font, (255, 255, 255), 5)


def bez(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])


def main():
    src, out = Path(sys.argv[1]), sys.argv[2]
    T = [w[1] for w in json.load(open(src / "words.json"))]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src / "voice.wav")]))
    b = {k: T[i] for k, i in dict(hero=7, fk=11, kick=15, assist=22, goals=32, end=41).items()}
    f_big, f_mid, f_sm, f_lab = F(BLACK, 300), F(BLACK, 96), F(BOLD, 52), F(BLACK, 44)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    wall_x = [470, 520, 570, 620]
    ball0, keeper = (610, 900), (540, 330)
    for fi in range(int(dur * FPS) + 1):
        t = fi / FPS
        im = Image.new("RGB", (W, H), GRASS1)
        d = ImageDraw.Draw(im)
        if t < b["hero"]:
            # хук: рахунок з першого кадру
            pitch(im, 1.0 + 0.03 * t, 700)
            d.rectangle([0, 0, W, H], fill=None)
            ov = Image.new("RGBA", (W, H), (10, 14, 22, 170))
            im.paste(ov, (0, 0), ov)
            d = ImageDraw.Draw(im)
            k = back(t / 0.35)
            ctext(d, (W / 2, 760), "0:4", F(BLACK, int(300 * max(0.3, k))), (255, 255, 255), 10)
            ctext(d, (W / 2, 470), "РЕАЛ СОСЬЄДАД", f_mid if False else F(BLACK, 72), (120, 170, 255), 6)
            ctext(d, (W / 2, 1040), "РЕАЛ МАДРИД", F(BLACK, 72), GOLD, 6)
        elif t < b["fk"]:
            k = ease((t - b["hero"]) / 0.6)
            P = pitch(im, 1.0 + 0.1 * k, 760 + 76 * k)
            d = ImageDraw.Draw(im)
            player(d, P(*ball0), RMA, 30, "ГЮЛЕР", f_lab, ring=GOLD)
            ctext(d, P(540, 560), "ГЕРОЙ", F(BLACK, int(110 * k) + 1), GOLD, 8)
        elif t < b["assist"]:
            P = pitch(im, 1.1, 836)
            d = ImageDraw.Draw(im)
            # стінка, воротар, м'яч
            jump = 0.0
            if t >= b["kick"]:
                jump = math.sin(min(1.0, (t - b["kick"]) / 0.6) * math.pi)
            for x in wall_x:
                p = P(x, 640)
                player(d, (p[0], p[1] - 30 * jump), RSO, int(26 + 6 * jump))
            kp = P(*keeper)
            dive = ease((t - b["kick"] - 0.5) / 0.5) if t >= b["kick"] else 0
            player(d, (kp[0] - 70 * dive, kp[1]), (40, 40, 40), 26)
            kicker = P(ball0[0] + 40, ball0[1] + 60)
            player(d, kicker, RMA, 28, "ГЮЛЕР", f_lab)
            if t < b["kick"] + 0.2:
                bp = P(*ball0)
                ctext(d, P(540, 530), "71′ ШТРАФНИЙ", F(BLACK, 84), (255, 255, 255), 8)
            else:
                k = ease((t - b["kick"] - 0.2) / 1.2)
                path = [bez(P(*ball0), P(820, 520), P(470, 262), s / 30) for s in range(31)]
                n = int(k * 30)
                for s in range(n):
                    d.line([path[s], path[s + 1]], fill=GOLD, width=8)
                bp = path[n]
                if k >= 1:
                    fl = 1 - min(1, (t - b["kick"] - 1.4) / 0.8)
                    if fl > 0:
                        ctext(d, P(540, 530), "ГОЛ!", F(BLACK, int(150 + 40 * fl)), GOLD, 10)
                    else:
                        ctext(d, P(540, 530), "0:3", F(BLACK, 150), (255, 255, 255), 10)
            d.ellipse([bp[0] - 16, bp[1] - 16, bp[0] + 16, bp[1] + 16], fill=(255, 255, 255), outline=(0, 0, 0), width=4)
        elif t < b["goals"]:
            P = pitch(im, 1.1, 836)
            d = ImageDraw.Draw(im)
            g = P(560, 900)
            player(d, g, RMA, 30, "ГЮЛЕР", f_lab, ring=GOLD)
            for i, (tgt, name, minute) in enumerate((((520, 380), "РЮДІГЕР", "65′"), ((760, 470), "ВІНІСІУС", "77′"))):
                st = b["assist"] + 0.4 + i * 1.2
                if t < st:
                    continue
                k = ease((t - st) / 0.7)
                e = P(*tgt)
                m = (g[0] + (e[0] - g[0]) * k, g[1] + (e[1] - g[1]) * k)
                d.line([g, m], fill=GOLD, width=10)
                if k >= 1:
                    player(d, e, RMA, 28, name, f_lab, ring=RED)
                    ctext(d, (e[0], e[1] - 70), minute, F(BLACK, 54), (255, 255, 255), 6)
            ctext(d, P(270, 620), "+2", F(BLACK, 150), GOLD, 10)
            ctext(d, P(270, 720), "ГОЛЬОВІ", F(BLACK, 60), GOLD, 7)
        elif t < b["end"]:
            im.paste(DARK, [0, 0, W, H])
            d = ImageDraw.Draw(im)
            rows = (("51′", "КАМАВІНГА", "0:1"), ("65′", "РЮДІГЕР", "0:2"), ("71′", "ГЮЛЕР", "0:3"), ("77′", "ВІНІСІУС", "0:4"))
            marks = [b["goals"], T[35], b["goals"] + 1.0, T[38]]
            for i, (mn, nm, sc) in enumerate(rows):
                st = marks[i] - 0.1
                if t < st:
                    continue
                k = back((t - st) / 0.35)
                y = 420 + i * 190
                x = W / 2 + (1 - k) * 600
                col = GOLD if nm == "ГЮЛЕР" else (255, 255, 255)
                d.rounded_rectangle([x - 440, y - 70, x + 440, y + 70], radius=24, fill=(28, 38, 56))
                d.text((x - 400, y), mn, font=F(BLACK, 64), fill=RED, anchor="lm")
                d.text((x - 230, y), nm, font=F(BLACK, 64), fill=col, anchor="lm")
                d.text((x + 400, y), sc, font=F(BLACK, 64), fill=(255, 255, 255), anchor="rm")
        else:
            k = ease((t - b["end"]) / 0.5)
            im.paste(DARK, [0, 0, W, H])
            d = ImageDraw.Draw(im)
            ctext(d, (W / 2, 720), "УСЕ ПРО", F(BLACK, 110), (255, 255, 255))
            ctext(d, (W / 2, 860), "СПОРТ", F(BLACK, int(150 * max(0.2, k))), GOLD)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    ff.wait()
    print("dur", dur)


if __name__ == "__main__":
    main()
