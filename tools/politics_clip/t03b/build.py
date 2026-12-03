"""Політика t03b: Рубіо в Мюнхені 14.02.2026 (State Department, суспільне надбання) + переклад + думка."""
import json, subprocess
from pathlib import Path
S = Path(__file__).parent
V = Path('/home/claude/provse-autopilot/voice_out')
J = S / 'job'; J.mkdir(exist_ok=True)
def dur(p): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)]))
# (тип, кліп, зсув, тривалість, x кропу або None, озвучка, затримка, гучність оригіналу, піратський прапор)
segs = [
    ('hook','rb_qa',11.9, dur(V/'rb_hook/voice.wav')+0.3, 90,'rb_hook',0.0,0.10,False),
    ('dub','rb_qa',20.9, dur(V/'rb_1/voice.wav')+0.9, 536,'rb_1',0.4,0.20,False),
    ('dub','rb_qa',30.5, dur(V/'rb_2/voice.wav')+0.9, 536,'rb_2',0.4,0.20,False),
    ('dub','rb_qa',44.6, dur(V/'rb_3/voice.wav')+0.9, 536,'rb_3',0.4,0.20,False),
    ('end','rb_qa',58.0, dur(V/'rb_end/voice.wav')+0.6, None,'rb_end',0.2,0.0,False),
]
parts_v, parts_a, t, tl = [], [], 0.0, []
for i,(kind,clip,off,d,cx,vo,vdel,ovol,pir) in enumerate(segs):
    src = S/clip/'clip.mp4'; out = J/f'seg{i}.mp4'
    pre = "[1]scale=400:285[p];[0][p]overlay=820:0[s];[s]" if pir else "[0]"
    if cx is not None:
        vf = pre + f"crop=608:1080:{cx}:0,scale=1080:1920,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=20"
    else:
        vf = (pre + "crop=1810:1080:110:0,tpad=stop_mode=clone:stop_duration=20,split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=30,eq=brightness=-0.15[bg];"
              "[b]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2-80,setsar=1,fps=30")
    cmd = ['ffmpeg','-v','error','-y','-ss',str(off),'-i',str(src)] + (['-i',str(S/'pirate.png')] if pir else []) + \
          ['-t',f'{d:.3f}','-filter_complex',vf,'-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(out)]
    subprocess.run(cmd, check=True) if not out.exists() or i>=3 else None
    aout = J/f'seg{i}.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(off),'-i',str(src),'-i',str(V/vo/'voice.wav'),'-filter_complex',
        f"[0:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS,aresample=48000,volume={ovol*6},apad=whole_dur={d:.3f}[o];"
        f"[1:a]aresample=48000,adelay={int(vdel*1000)}|{int(vdel*1000)}[v];[o][v]amix=inputs=2:normalize=0:duration=first",
        '-vn','-ac','1',str(aout)], check=True)
    tl.append(dict(kind=kind,start=t,dur=d,vdel=vdel,words=json.load(open(V/vo/'words.json')),label='',head=''))
    parts_v.append(out); parts_a.append(aout); t += d
(J/'v.txt').write_text(''.join(f"file '{p}'\n" for p in parts_v))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(J/'v.txt'),'-c','copy',str(J/'video.mp4')],check=True)
(J/'a.txt').write_text(''.join(f"file '{p}'\n" for p in parts_a))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(J/'a.txt'),str(J/'voice.wav')],check=True)
json.dump(tl,open(J/'timeline.json','w'),ensure_ascii=False,indent=1)
(J/'END.txt').write_text(f'{t:.3f}')
print('total',round(t,2),'starts',','.join(f"{s['start']:.2f}" for s in tl))
