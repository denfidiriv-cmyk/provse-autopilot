"""Навчальне відео для «Все про ОСББ»: повітряна пробка в батареї (кадри малюються кодом).

python3 tools/explainer_air.py <src_dir> <out_mp4>
src_dir: voice.wav + words.json ([[слово, сек], ...]). Пише відео без звуку, звук додає зовнішній мікс.
Сцени прив'язані до слів озвучки (індекси слів у SCENES).
"""
import json
import math
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = 1080, 1920, 30
BG = (243, 238, 228)
INK = (34, 38, 46)
HOT = (232, 72, 56)
COLD = (86, 140, 214)
AIR = (214, 226, 240)
WATER = (120, 178, 230)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Cam:
    """Віртуальна камера: світові координати 1080x1920 -> кадр з масштабом і центром."""

    def __init__(self, s=1.0, cx=W / 2, cy=H / 2):
        self.s, self.cx, self.cy = s, cx, cy

    def p(self, x, y):
        return (W / 2 + (x - self.cx) * self.s, H / 2 + (y - self.cy) * self.s)

    def r(self, x0, y0, x1, y1):
        a, b = self.p(x0, y0), self.p(x1, y1)
        return [a[0], a[1], b[0], b[1]]


# Радіатор у світових координатах
RX0, RX1, RY0, RY1 = 190, 890, 640, 1180
N = 8


def radiator(d, cam, heat, air):
    """heat: частка висоти, прогріта знизу (0..1); air: частка висоти зверху, зайнята повітрям."""
    secw = (RX1 - RX0) / N
    # труби підводу
    d.rounded_rectangle(cam.r(RX0 - 120, RY1 - 70, RX0 + 10, RY1 - 30), radius=12 * cam.s, fill=mix(COLD, HOT, heat))
    d.rounded_rectangle(cam.r(RX1 - 10, RY0 + 40, RX1 + 120, RY0 + 80), radius=12 * cam.s, fill=(180, 184, 190))
    for i in range(N):
        x0 = RX0 + i * secw + 8
        x1 = x0 + secw - 16
        # градієнт по висоті: знизу гаряче до рівня heat, вище холодне
        steps = 40
        for k in range(steps):
            y0 = RY1 - (k + 1) * (RY1 - RY0) / steps
            y1 = RY1 - k * (RY1 - RY0) / steps
            frac = (k + 0.5) / steps
            if frac > 1 - air:
                col = AIR
            else:
                t = 1.0 if frac < heat else max(0.0, 1 - (frac - heat) * 6)
                col = mix(COLD, HOT, t)
            d.rectangle(cam.r(x0, y0, x1, y1 + 1), fill=col)
        d.rounded_rectangle(cam.r(x0, RY0, x1, RY1), radius=34 * cam.s, outline=INK, width=max(2, int(6 * cam.s)))
    # верхній і нижній колектори
    d.rounded_rectangle(cam.r(RX0, RY0 + 10, RX1, RY0 + 60), radius=20 * cam.s, outline=INK, width=max(2, int(6 * cam.s)))
    d.rounded_rectangle(cam.r(RX0, RY1 - 60, RX1, RY1 - 10), radius=20 * cam.s, outline=INK, width=max(2, int(6 * cam.s)))


VX, VY = RX1 - 40, RY0 + 35  # кран Маєвського (верхній правий кут)


def valve(d, cam, ang):
    cx, cy = cam.p(VX + 40, VY)
    r = 26 * cam.s
    d.rectangle(cam.r(VX - 10, VY - 14, VX + 40, VY + 14), fill=(170, 174, 182), outline=INK, width=max(2, int(4 * cam.s)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(205, 208, 214), outline=INK, width=max(2, int(4 * cam.s)))
    # шліц під викрутку, обертається
    a = math.radians(ang)
    dx, dy = math.cos(a) * r * 0.8, math.sin(a) * r * 0.8
    d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=INK, width=max(3, int(7 * cam.s)))


def cup(d, cam, fill_t):
    x0, x1, y0, y1 = VX + 10, VX + 130, VY + 120, VY + 260
    d.polygon([cam.p(x0, y0), cam.p(x1, y0), cam.p(x1 - 14, y1), cam.p(x0 + 14, y1)], fill=(250, 250, 250), outline=INK)
    if fill_t > 0:
        wy = lerp(y1 - 4, y0 + 40, fill_t)
        d.polygon([cam.p(x0 + 6, wy), cam.p(x1 - 6, wy), cam.p(x1 - 16, y1 - 4), cam.p(x0 + 16, y1 - 4)], fill=WATER)


def building(d, t_air, t_cold, cam):
    bx0, bx1, by0, by1 = 300, 780, 300, 1500
    d.rectangle(cam.r(bx0, by0, bx1, by1), fill=(226, 218, 204), outline=INK, width=6)
    floors = 9
    fh = (by1 - by0) / floors
    for f in range(floors):
        y = by0 + f * fh
        d.line(cam.r(bx0, y, bx1, y)[:2] + cam.r(bx0, y, bx1, y)[2:], fill=(190, 180, 164), width=3)
        for wx in (bx0 + 60, bx1 - 160):
            d.rectangle(cam.r(wx, y + 30, wx + 100, y + fh - 30), fill=(250, 246, 236), outline=(150, 140, 124), width=3)
        # маленька батарея на кожному поверсі
        rx = bx0 + 210
        hot = 0.0 if (f < 3 and t_cold > 0) else 1.0
        d.rounded_rectangle(cam.r(rx, y + fh - 70, rx + 70, y + fh - 30), radius=8, fill=mix(COLD, HOT, hot), outline=INK, width=3)
    # стояк
    px = bx0 + 300
    d.rectangle(cam.r(px, by0 - 60, px + 24, by1), fill=mix(COLD, HOT, 1 - t_cold * 0.0), outline=INK, width=3)
    # повітря вгорі стояка
    if t_air > 0:
        ah = 260 * ease(t_air)
        d.rectangle(cam.r(px + 3, by0 - 57, px + 21, by0 - 57 + ah), fill=AIR)
        for k in range(5):
            yy = by0 - 40 + k * 50 * ease(t_air)
            d.ellipse(cam.r(px + 4, yy, px + 20, yy + 16), outline=COLD, width=3)


def bubbles(d, cam, t, n=10, rise=True):
    for k in range(n):
        ph = (t * 0.6 + k / n) % 1.0
        x = RX0 + 60 + (k * 83) % (RX1 - RX0 - 120)
        y = lerp(RY1 - 80, RY0 + 70, ph if rise else 0)
        r = 10 + (k % 3) * 6
        d.ellipse(cam.r(x - r, y - r, x + r, y + r), outline=(255, 255, 255), width=max(2, int(4 * cam.s)))


def hiss(d, cam, t):
    cx, cy = cam.p(VX + 70, VY - 10)
    for k in range(8):
        ph = (t * 2 + k / 8) % 1.0
        a = math.radians(-60 + k * 15)
        rr = (20 + 140 * ph) * cam.s
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
        s = (6 - 4 * ph) * cam.s
        d.ellipse([x - s, y - s, x + s, y + s], fill=(200, 210, 225))


def drops(d, cam, t):
    for k in range(4):
        ph = (t * 1.5 + k / 4) % 1.0
        x, y = cam.p(VX + 70, lerp(VY + 20, VY + 200, ph))
        s = 9 * cam.s
        d.ellipse([x - s, y - s, x + s, y + s * 1.4], fill=WATER)


def main():
    src, out = Path(sys.argv[1]), sys.argv[2]
    words = json.load(open(src / 'words.json'))
    T = [w[1] for w in words]
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(src / 'voice.wav')]))
    # межі сцен за індексами слів (див. сценарій t02_air)
    b = {k: T[i] for k, i in dict(pr=6, phys=9, valve=22, cup=27, water=37, bld=42, end=52).items()}
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    nf = int(dur * FPS) + 1
    for fi in range(nf):
        t = fi / FPS
        im = Image.new('RGB', (W, H), BG)
        d = ImageDraw.Draw(im)
        # м'яка підлога й стіна
        d.rectangle([0, 1420, W, H], fill=(225, 214, 196))
        if t < b['bld']:
            # камера: загальний план -> наїзд на кран -> назад
            if t < b['valve']:
                cam = Cam(1.0 + 0.04 * t / b['valve'])
            elif t < b['water'] + 1.2:
                k = ease((t - b['valve']) / 0.8)
                cam = Cam(lerp(1.04, 2.3, k), lerp(W / 2, VX + 40, k), lerp(H / 2, VY + 120, k))
            else:
                k = ease((t - b['water'] - 1.2) / 0.8)
                cam = Cam(lerp(2.3, 1.0, k), lerp(VX + 40, W / 2, k), lerp(VY + 120, H / 2, k))
            # стан батареї
            air = 0.0
            heat = 0.55
            if t >= b['pr']:
                air = 0.32 * ease((t - b['pr']) / 0.7)
            if t >= b['water']:
                k = ease((t - b['water']) / 1.6)
                air *= (1 - k)
                heat = lerp(0.55, 1.0, k)
            radiator(d, cam, heat, air)
            if b['phys'] <= t < b['valve']:
                bubbles(d, cam, t - b['phys'])
                # стрілки потоку тільки знизу
                for k in range(3):
                    ph = ((t - b['phys']) * 0.8 + k / 3) % 1.0
                    x = lerp(RX0 - 60, RX1 + 60, ph)
                    y = RY1 - 120
                    d.polygon([cam.p(x, y - 18), cam.p(x + 40, y), cam.p(x, y + 18)], fill=HOT)
            ang = 90
            if t >= b['cup']:
                ang = 90 - 180 * ease((t - b['cup'] - 1.2) / 1.4)
            if t >= b['valve']:
                valve(d, cam, ang)
            if t >= b['cup']:
                ft = 0.0 if t < b['water'] else ease((t - b['water']) / 2.0) * 0.7
                cup(d, cam, ft)
            if b['cup'] + 2.4 <= t < b['water']:
                hiss(d, cam, t)
            if b['water'] <= t < b['water'] + 2.0:
                drops(d, cam, t)
        elif t < b['end']:
            k = t - b['bld']
            building(d, min(1, k / 1.2), 1.0, Cam(1.22, W / 2, 900))
        else:
            k = ease((t - b['end']) / 0.6)
            d.rectangle([0, 0, W, H], fill=mix(BG, (34, 38, 46), k))
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    ff.wait()
    print('frames', nf, 'dur', dur)


if __name__ == '__main__':
    main()
