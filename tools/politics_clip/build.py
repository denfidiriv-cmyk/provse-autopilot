"""Пілот формату «нарізка + дубляж + думка» для каналу про політику."""
import json, subprocess, os
from pathlib import Path

S = Path(__file__).parent
R = Path('/home/claude/provse-autopilot')
V = R / 'voice_out'
J = S / 'job'; J.mkdir(exist_ok=True)

def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)]))

ZC, TC = 216, 1166  # x кадрування 608x1080 для Зеленського й Трампа
# (тип, кліп, зсув у кліпі, тривалість, кадр, озвучка, затримка озвучки, гучність оригіналу, підпис, заголовок)
segs = [
    ('hook', 'oval_z', 23.0, dur(V/'pz_hook/voice.wav') + 0.3, ZC, 'pz_hook', 0.0, 0.12, '', '25 РАЗІВ'),
    ('dub', 'oval_z', 2.6, 5.3, ZC, 'pz_z1', 0.5, 0.22, 'Володимир Зеленський, 28.02.2025 (переклад)', ''),
    ('dub', 'oval_z', 16.1, 5.7, ZC, 'pz_z2', 0.5, 0.22, 'Володимир Зеленський (переклад)', ''),
    ('dub', 'oval_z', 54.3, 6.3, ZC, 'pz_z3', 0.5, 0.22, 'Володимир Зеленський (переклад)', ''),
    ('dub', 'oval_t', 4.0, 9.6, TC, 'pz_t1', 0.6, 0.22, 'Дональд Трамп (переклад)', ''),
    ('end', 'oval_z', 30.0, dur(V/'pz_end/voice.wav') + 0.6, None, 'pz_end', 0.2, 0.0, '', ''),
]

parts_v, parts_a, t = [], [], 0.0
timeline = []
for i, (kind, clip, off, d, cx, vo, vdel, ovol, label, head) in enumerate(segs):
    src = S / clip / 'clip.mp4'
    out = J / f'seg{i}.mp4'
    if cx is not None:
        vf = f"crop=608:1080:{cx}:0,scale=1080:1920,setsar=1,fps=30"
    else:
        vf = ("split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=30,eq=brightness=-0.15[bg];"
              "[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2-80,setsar=1,fps=30")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(off), '-i', str(src), '-t', f'{d:.3f}', '-filter_complex', vf,
                    '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(out)], check=True)
    # аудіо: оригінал тихо + озвучка
    aout = J / f'seg{i}.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(off), '-i', str(src), '-i', str(V/vo/'voice.wav'), '-filter_complex',
                    f"[0:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS,aresample=48000,volume={ovol}[o];"
                    f"[1:a]aresample=48000,adelay={int(vdel*1000)}|{int(vdel*1000)}[v];[o][v]amix=inputs=2:normalize=0:duration=first[m];[m]apad,atrim=0:{d:.3f}",
                    '-ac', '1', str(aout)], check=True)
    words = json.load(open(V/vo/'words.json'))
    timeline.append(dict(kind=kind, start=t, dur=d, vdel=vdel, words=words, label=label, head=head))
    parts_v.append(out); parts_a.append(aout); t += d

(J/'v.txt').write_text(''.join(f"file '{p}'\n" for p in parts_v))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(J/'v.txt'), '-c', 'copy', str(J/'video.mp4')], check=True)
(J/'a.txt').write_text(''.join(f"file '{p}'\n" for p in parts_a))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(J/'a.txt'), str(J/'voice.wav')], check=True)
json.dump(timeline, open(J/'timeline.json', 'w'), ensure_ascii=False, indent=1)
print('total', round(t, 2))
