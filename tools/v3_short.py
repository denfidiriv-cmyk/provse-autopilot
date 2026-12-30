"""Шортс формату V3 «документальний монтаж» (з 23.12.2026): повноекранні кадри, фразові субтитри, своє оформлення каналу.

  python3 tools/v3_short.py <spec.json>     (змінні V2_JOBS, V2_OUT, HF_BROWSER як у v2_short.py; STILLS=1 робить лише кадри)

spec як у V2, але замість look/accent поле "theme": dim | polityka | svit | sport | ekonomika | avto | yizha.
Опції сцени: from, move, focus (діє і для відео), stat, cut: cut | wipe | push | fade.
"disp": {"17": [4, "3400 гривень."]} : слова з 17-го, 4 штуки, показати в субтитрах як один напис; порожній текст ховає слова,
коли те саме число вже велике на екрані. "brk": [індекси] починають нову фразу субтитрів.
"festive": true додає святковий шар (Festive.tsx), "music": шлях до треку.
Перевірки: один файл двічі в ролику, закороткий кліп, сцена довша за 4,2 с зупиняють складання.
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
scene_t[0] = 0.0  # перший кадр видно одразу, навіть якщо голос починається із затримкою
if spec.get("music"):  # конкретний трек замість вибору за настроєм
    audio.FIXED = ROOT / spec["music"]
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
used = [s[1] for s in spec["scenes"]]
bad = sorted({u for u in used if used.count(u) > 1})
assert not bad, f"кадр повторюється: {bad}"
for i, t in enumerate(scene_t):
    d = (scene_t[i + 1] if i + 1 < len(scene_t) else outro) - t
    assert d <= 4.2, f"сцена {i} триває {d:.1f} с, треба ділити"
media = RS / "public/media" / name
if media.exists():
    shutil.rmtree(media)
media.mkdir(parents=True)
shutil.copy(job / "mix.wav", media / "mix.wav")
find = lambda f: next(Path(d) / f for d in spec["media"] if (Path(d) / f).exists())
scenes = []
for i, (wi, f, opt) in enumerate(spec["scenes"]):
    a = scene_t[i]  # для першої сцени це 0
    b = ts[spec["scenes"][i + 1][0]] if i + 1 < len(spec["scenes"]) else outro
    s = {"start": round(a, 3), "end": round(b, 3)}
    for k in ("move", "focus", "stat", "cut"):
        if k in opt:
            s[k] = opt[k]
    p = find(f)
    if p.suffix.lower() in (".mp4", ".mov", ".webm"):
        out = media / f"s{i}.mp4"
        need = (b - a) + 0.6
        if i == len(spec["scenes"]) - 1:
            need += end - outro  # фінал іде поверх розмитого останнього кадру
        have = dur_of(p) - opt.get("from", 0)
        assert have >= need - 0.35, f"{f}: кліпу {have:.1f} с, треба {need:.1f}"
        fx, fy = opt.get("focus", [0.5, 0.5])
        s.pop("focus", None)
        cut = f"crop='min(iw,ih*9/16)':'min(ih,iw*16/9)':(iw-ow)*{fx}:(ih-oh)*{fy},scale=1080:1920:flags=lanczos,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=0.5"
        run("ffmpeg", "-v", "error", "-y", "-ss", str(opt.get("from", 0)), "-i", str(p), "-t", f"{need:.2f}",
            "-vf", cut, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", str(out))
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
disp = {int(k): x for k, x in spec.get("disp", {}).items()}
shown, i = [], 0
while i < len(ws):
    n, txt = disp.get(i, [1, ws[i]["text"]])
    if txt:
        shown.append({"text": txt, "start": ws[i]["start"], "end": ws[i + n - 1]["end"], "brk": i in spec.get("brk", [])})
    i += n
ws = shown
props = {
    "audio": f"media/{name}/mix.wav", "duration": end, "theme": spec["theme"],
    "keywords": spec.get("keywords", []), "words": ws, "scenes": scenes,
    "festive": bool(spec.get("festive")),
    "outro": {"start": round(outro, 3), "top": spec["outro"][0], "acc": spec["outro"][1]},
}
pp = RS / "props" / f"{name}.json"
pp.write_text(json.dumps(props, ensure_ascii=False, indent=1))

# 4. рендер
import glob  # noqa: E402
browser = os.environ.get("HF_BROWSER") or (glob.glob("/opt/pw-browsers/chromium-*/chrome-linux64/chrome") or [""])[-1]
if os.environ.get("STILLS"):
    fr = [0] + [int((s["start"] + min(1.1, (s["end"] - s["start"]) * 0.6)) * 30) for s in scenes[1:]] + [int((outro + 1.2) * 30)]
    (job / "st").mkdir(exist_ok=True)
    r = subprocess.run(["node", "stills.mjs", "ShortV3", f"props/{name}.json", str(job / "st"), browser, ",".join(map(str, fr))], cwd=RS, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit(1)
    from PIL import Image  # noqa: E402
    im = Image.new("RGB", (len(fr) * 324, 576))
    for k, x in enumerate(fr):
        im.paste(Image.open(job / "st" / f"{x}.jpg").resize((324, 576)), (324 * k, 0))
    im.save(job / "stills.jpg"); print("stills", job / "stills.jpg"); sys.exit(0)
rm = job / "rm.mp4"
r = subprocess.run(["npx", "remotion", "render", "ShortV3", str(rm), f"--props=props/{name}.json", f"--browser-executable={browser}",
                    "--crf=18", "--concurrency=2"], cwd=RS, capture_output=True, text=True)
if r.returncode:
    print(r.stdout[-2000:], r.stderr[-2000:])
    sys.exit(1)
out = Path(spec["out"]) if spec.get("out") else Path(os.environ.get("V2_OUT", "/mnt/user-data/outputs")) / f"short_{name}.mp4"
out.parent.mkdir(parents=True, exist_ok=True)
run("ffmpeg", "-v", "error", "-y", "-i", str(rm), "-c:v", "libx264", "-crf", "19", "-maxrate", "10M", "-bufsize", "20M", "-preset", "medium",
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
