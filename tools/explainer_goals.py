"""Спортивна схема голів матчу (кадри малюються кодом). Перший приклад: Тоттенгем 1:1 Фулгем, 03.12.2026.

python3 tools/explainer_goals.py <src_dir> <spec.json> <out_mp4>
spec.json: {"home": "ТОТТЕНГЕМ", "away": "ФУЛГЕМ", "score": "1:1", "home_col": [..], "away_col": [..],
            "hook": ["1", "УДАР У СТВІР"], "hook_w": [0, 7],
            "goals": [{"w": 10, "min": "21′", "scorer": "МУНІС", "assist": "РОБІНСОН", "team": "away",
                       "from": [180, 560], "pass_to": [600, 420]}, ...],
            "end_w": 40}
Без логотипів клубів. Траєкторії умовні.
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from explainer_freekick import F as _F
from explainer_freekick import (BLACK, DARK, GOLD, RED, W, H, FPS, GRASS1, back, bez, ctext, ease, pitch,  # noqa: E402
                                player)


def F(p, s):
    return _F(p, max(8, int(s)))


def main():
    src, spec, out = Path(sys.argv[1]), json.load(open(sys.argv[2])), sys.argv[3]
    T = [w[1] for w in json.load(open(src / "words.json"))]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src / "voice.wav")]))
    hc, ac = tuple(spec["home_col"]), tuple(spec["away_col"])
    goals = spec["goals"]
    starts = [T[g["w"]] for g in goals]
    t_score = T[spec["score_w"]]
    t_end = T[spec["end_w"]]
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(int(dur * FPS) + 1):
        t = fi / FPS
        im = Image.new("RGB", (W, H), GRASS1)
        d = ImageDraw.Draw(im)
        if t < t_score:
            # хук: велика цифра з першого кадру
            im.paste(DARK, [0, 0, W, H])
            d = ImageDraw.Draw(im)
            k = back(t / 0.35)
            ctext(d, (W / 2, 640), spec["hook"][0], F(BLACK, 420 * max(0.3, k)), GOLD)
            ctext(d, (W / 2, 900), spec["hook"][1], F(BLACK, 84), (255, 255, 255))
            if spec.get("hook_tag", "= ГОЛ") and t > T[spec["hook_w"][1]] - 0.1:
                k2 = back((t - T[spec["hook_w"][1]] + 0.1) / 0.3)
                ctext(d, (W / 2, 1060), spec.get("hook_tag", "= ГОЛ"), F(BLACK, 120 * max(0.2, k2)), RED, 8, (255, 255, 255))
        elif t < starts[0]:
            pitch(im, 1.0, 760)
            ov = Image.new("RGBA", (W, H), (10, 14, 22, 170))
            im.paste(ov, (0, 0), ov)
            d = ImageDraw.Draw(im)
            k = back((t - t_score) / 0.35)
            ctext(d, (W / 2, 470), spec["home"], F(BLACK, 76), (255, 255, 255), 6, (0, 0, 0))
            ctext(d, (W / 2, 760), spec["score"], F(BLACK, 300 * max(0.3, k)), (255, 255, 255), 10, (0, 0, 0))
            ctext(d, (W / 2, 1040), spec["away"], F(BLACK, 76), GOLD, 6, (0, 0, 0))
        elif t < t_end:
            gi = max(i for i, s in enumerate(starts) if t >= s)
            g = goals[gi]
            st = starts[gi]
            P = pitch(im, 1.1, 836)
            d = ImageDraw.Draw(im)
            col = hc if g["team"] == "home" else ac
            a = P(*g["from"])
            s = P(*g["pass_to"])
            goal_pt = P(*g.get("goal", [500, 270]))
            k1 = ease((t - st - 0.3) / 0.9)
            k2 = ease((t - st - 1.4) / 0.6)
            player(d, a, col, 28, g["assist"], F(BLACK, 40))
            player(d, s, col, 30, g["scorer"], F(BLACK, 44), ring=GOLD)
            for dx in (-120, 60, 170):  # захисники умовно
                player(d, P(g["pass_to"][0] + dx, g["pass_to"][1] + 170), hc if col == ac else ac, 24)
            mid = ((a[0] + s[0]) / 2, min(a[1], s[1]) - 60)
            n = int(k1 * 20)
            pts = [bez(a, mid, s, j / 20) for j in range(21)]
            for j in range(n):
                d.line([pts[j], pts[j + 1]], fill=(255, 255, 255), width=7)
            if k1 >= 1:
                e = (s[0] + (goal_pt[0] - s[0]) * k2, s[1] + (goal_pt[1] - s[1]) * k2)
                d.line([s, e], fill=GOLD, width=9)
                bp = e
            else:
                bp = pts[n]
            d.ellipse([bp[0] - 15, bp[1] - 15, bp[0] + 15, bp[1] + 15], fill=(255, 255, 255), outline=(0, 0, 0), width=4)
            ctext(d, P(860, 400), g["min"], F(BLACK, 130), (255, 255, 255), 9, (0, 0, 0))
            if k2 >= 1:
                ctext(d, P(860, 510), g["score_after"], F(BLACK, 90), GOLD, 8, (0, 0, 0))
        else:
            k = ease((t - t_end) / 0.5)
            im.paste(DARK, [0, 0, W, H])
            d = ImageDraw.Draw(im)
            ctext(d, (W / 2, 720), "УСЕ ПРО", F(BLACK, 110), (255, 255, 255))
            ctext(d, (W / 2, 860), "СПОРТ", F(BLACK, 150 * max(0.2, k)), GOLD)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    ff.wait()
    print("dur", dur)


if __name__ == "__main__":
    main()
