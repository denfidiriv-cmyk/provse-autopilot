"""Шортс нового формату V2 (грудень 2026): справжні кадри, суцільні субтитри, цифри-накладки.

  python3 tools/v2_short.py <spec.json>     -> spec["out"] або $V2_OUT/short_<name>.mp4 (+ sheet.jpg у папці роботи)

Змінні: V2_JOBS (робоча папка, за замовчуванням /tmp/claude-0/v2jobs), V2_OUT, HF_BROWSER (Chrome для рендеру).
Якщо в папці голосу вже є words.json (tools/cc_voice.py), він використовується без повторного вирівнювання.

spec:
{"name": "v2_val_punch", "look": "punch" | "vox", "voice": "voice_out/<dir>",  # voice.wav + script.txt
 "accent": "#ffd60a", "mood": "tense", "end_w": 52, "outro": ["УСЕ ПРО", "ЕКОНОМІКУ"],
 "keywords": ["мільярда", ...], "hits": [0, 12, 30],          # індекси слів для наїздів камери (punch)
 "media": ["<dir>", ...],                                      # де шукати файли сцен
 "sfx": false,                                                 # тихі whoosh на склейках (власник раніше просив без звуків)
 "scenes": [[індекс слова, "file.mp4|file.jpg", {"from": 2, "move": "in", "focus": [.5,.4], "stat": {"big": "1,51", "label": "млрд $ за тиждень"}, "mark": [540, 900, 160]}], ...]}

Голос проходить обробку (прибрати гул, додати чіткості, компресія), потім вирівнювання слів (tools/cc_align.py),
мікс із музикою за настроєм (pipeline.audio), рендер композиції ShortV2 у remotion_short.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import audio  # noqa: E402

RS = ROOT / "remotion_short"
spec = json.loads(Path(sys.argv[1]).read_text())
name = spec["name"]
import os  # noqa: E402
job = Path(os.environ.get("V2_JOBS", "/tmp/claude-0/v2jobs")) / name
job.mkdir(parents=True, exist_ok=True)
run = lambda *a: subprocess.run(list(a), check=True)
dur_of = lambda p: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))

# 1. голос: чіткіший і щільніший, 48 кГц, пауза в кінці
vdir = Path(spec["voice"]) if Path(spec["voice"]).is_absolute() else ROOT / spec["voice"]
src = job / "src"
src.mkdir(exist_ok=True)
tempo = spec.get("tempo", 1.0)
# м'яко: спершу запас гучності, прибрати свист «с/ш», без підйому верхів, лімітер нижче нуля (без кліпінгу й тріску)
chain = (f"volume=-6dB,highpass=f=80,deesser=i=0.4:m=0.5:f=0.5,equalizer=f=250:t=q:w=1.2:g=-1.5,"
         f"equalizer=f=2800:t=q:w=1.2:g=1,equalizer=f=7000:t=q:w=1.5:g=-1.5,lowpass=f=14000,"
         f"acompressor=threshold=-24dB:ratio=2:attack=12:release=120:makeup=2,alimiter=limit=0.7:level=false,"
         f"atempo={tempo},apad=pad_dur=0.5,aresample=48000")
run("ffmpeg", "-v", "error", "-y", "-i", str(vdir / "voice.wav"), "-af", chain, "-ac", "1", str(src / "voice.wav"))
shutil.copy(vdir / "script.txt", src / "script.txt")
if tempo == 1.0 and (vdir / "words.json").exists() and not (src / "words.json").exists():
    shutil.copy(vdir / "words.json", src / "words.json")  # cc_voice.py уже вирівняв слова, обробка час не змінює
if not (src / "words.json").exists():
    run(sys.executable, str(ROOT / "tools/cc_align.py"), str(src))
words = json.loads((src / "words.json").read_text())
ts = [float(w[1]) for w in words]
end = round(dur_of(src / "voice.wav"), 2)
outro = ts[spec["end_w"]]

# 2. мікс: голос + музика за настроєм (+ тихі whoosh, якщо дозволено)
scene_t = [ts[s[0]] for s in spec["scenes"]]
audio.mix(src / "voice.wav", end, "", [], [], job / "mix.wav", vo=0.0, mood=spec.get("mood", "upbeat"))
if spec.get("sfx"):
    sys.path.insert(0, str(ROOT / "tools"))
    import sfx_lib  # noqa: E402
    import wave
    with wave.open(str(job / "mix.wav")) as w:
        y = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    for t in scene_t[1:] + [outro]:
        s = sfx_lib.whoosh(0.35) * 0.12
        a = max(0, int((t - 0.18) * 48000))
        y[a:a + len(s)] += s[: len(y) - a]
    y = np.clip(y, -1, 1)
    with wave.open(str(job / "mix.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((y * 32767).astype(np.int16).tobytes())

# 3. медіа: відео обрізаємо під 9:16 і потрібний шматок, фото копіюємо
media = RS / "public/media" / name
if media.exists():
    shutil.rmtree(media)
media.mkdir(parents=True)
shutil.copy(job / "mix.wav", media / "mix.wav")
find = lambda f: next(Path(d) / f for d in spec["media"] if (Path(d) / f).exists())
scenes = []
for i, (wi, f, opt) in enumerate(spec["scenes"]):
    a = ts[wi]
    b = ts[spec["scenes"][i + 1][0]] if i + 1 < len(spec["scenes"]) else outro
    s = {"start": round(a, 3), "end": round(b, 3)}
    for k in ("move", "focus", "stat", "mark"):
        if k in opt:
            s[k] = opt[k]
    p = find(f)
    if p.suffix.lower() in (".mp4", ".mov", ".webm"):
        out = media / f"s{i}.mp4"
        need = (b - a) + 0.6
        if i == len(spec["scenes"]) - 1:
            need += end - outro  # фінал іде поверх розмитого останнього кадру
        cut = "crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',scale=1080:1920,setsar=1,fps=30"
        run("ffmpeg", "-v", "error", "-y", "-ss", str(opt.get("from", 0)), "-stream_loop", "-1", "-i", str(p), "-t", f"{need:.2f}",
            "-vf", cut, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(out))
        s.update(src=f"media/{name}/s{i}.mp4", video=True)
    else:
        shutil.copy(p, media / f"s{i}{p.suffix}")
        s["src"] = f"media/{name}/s{i}{p.suffix}"
    scenes.append(s)
# перший кадр (і петля) теж на відео, тож сцена 0 підтягує кліп

ws = []
for i, (t, st) in enumerate(words):
    e = ts[i + 1] if i + 1 < len(ts) else float(st) + 0.6
    ws.append({"text": t, "start": float(st), "end": max(float(st) + 0.12, e - 0.03)})
props = {
    "audio": f"media/{name}/mix.wav", "duration": end, "look": spec.get("look", "punch"), "accent": spec.get("accent", "#ffd60a"),
    "keywords": spec.get("keywords", []), "words": ws, "scenes": scenes, "hits": [ts[i] for i in spec.get("hits", [])],
    "outro": {"start": round(outro, 3), "top": spec["outro"][0], "acc": spec["outro"][1]},
}
pp = RS / "props" / f"{name}.json"
pp.write_text(json.dumps(props, ensure_ascii=False, indent=1))

# 4. рендер
import glob  # noqa: E402
browser = os.environ.get("HF_BROWSER") or (glob.glob("/opt/pw-browsers/chromium-*/chrome-linux64/chrome") or [""])[-1]
rm = job / "rm.mp4"
r = subprocess.run(["npx", "remotion", "render", "ShortV2", str(rm), f"--props=props/{name}.json", f"--browser-executable={browser}",
                    "--crf=18", "--concurrency=2"], cwd=RS, capture_output=True, text=True)
if r.returncode:
    print(r.stdout[-2000:], r.stderr[-2000:])
    sys.exit(1)
out = Path(spec["out"]) if spec.get("out") else Path(os.environ.get("V2_OUT", "/mnt/user-data/outputs")) / f"short_{name}.mp4"
out.parent.mkdir(parents=True, exist_ok=True)
run("ffmpeg", "-v", "error", "-y", "-i", str(rm), "-c:v", "libx264", "-crf", "22", "-maxrate", "6M", "-bufsize", "12M", "-preset", "veryfast",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out))
D = dur_of(out)
from PIL import Image  # noqa: E402
im = Image.new("RGB", (10 * 216, 384))
for k in range(10):
    run("ffmpeg", "-v", "error", "-y", "-ss", str(D * (k + 0.5) / 10), "-i", str(out), "-frames:v", "1", "-vf", "scale=216:384", str(job / "f.png"))
    im.paste(Image.open(job / "f.png"), (216 * k, 0))
im.save(job / "sheet.jpg")
shutil.copy(job / "sheet.jpg", out.with_name(out.stem + "_sheet.jpg"))
print("ok", out, round(D, 2), "sheet", out.with_name(out.stem + "_sheet.jpg"))
