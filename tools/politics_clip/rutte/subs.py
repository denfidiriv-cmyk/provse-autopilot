import json
from pathlib import Path
J = Path(__file__).parent / 'job'
tl = json.load(open(J / 'timeline.json'))
RED = ('pac-3', 'путін', 'зброю', 'платити', '50', 'москал', 'перемир', 'гаранті', 'двадцять', 'порушив', 'порушува', 'пауза', 'ударом', 'шостого')

def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter Black,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,2,2,90,90,560,1
Style: Head,Inter Black,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,9,3,8,60,60,170,1
Style: Name,Inter SemiBold,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB4000000,0,0,0,0,100,100,0,0,3,14,0,1,70,70,860,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
NUMS = [(('двадцять', "п'ять"), '25'), (('двадцять', "п'ятого"), '2025'), (('двадцять', 'шостого'), '26-го'),
        (('дві', 'тисячі', 'чотирнадцятого'), '2014'), (("п'ятдесят",), '50'), (("п'ятдесяти",), '50')]
def merge_nums(ws):
    out, i = [], 0
    while i < len(ws):
        for seq, rep in NUMS:
            n = len(seq)
            if all(i + k < len(ws) and ws[i + k][0].lower().strip(".,?") == seq[k] for k in range(n)):
                tail = ws[i + n - 1][0][len(seq[-1]):] if ws[i + n - 1][0].lower().startswith(seq[-1]) else ''
                out.append([rep + tail, ws[i][1]]); i += n; break
        else:
            out.append(ws[i]); i += 1
    return out
def col(w):
    return '{\\c&H2B2BE5&}' + w + '{\\c&HFFFFFF&}' if any(k in w.lower() for k in RED) else w

for s in tl:
    t0 = s['start'] + s['vdel']; end = s['start'] + s['dur']
    ws = merge_nums(s['words'])
    # субтитри: до 3 слів, кінець речення завжди закриває фразу
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if w[0][-1] in '.?!' or len(cur) == 3 or (w[0][-1] == ',' and len(cur) >= 2):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for ci, grp in enumerate(chunks):
        a = t0 + grp[0][1]
        b = t0 + (chunks[ci + 1][0][1] if ci + 1 < len(chunks) else ws[-1][1] + 0.7)
        b = min(b, end)
        txt = ' '.join(col(w.upper()) for w, _ in grp)
        ev.append(f"Dialogue: 1,{ts(a)},{ts(b)},Sub,,0,0,0,,{{\\fad(60,0)\\t(0,90,\\fscx108\\fscy108)\\t(90,180,\\fscx100\\fscy100)}}{txt}")
    if False and s['label']:
        ev.append(f"Dialogue: 0,{ts(s['start'] + 0.15)},{ts(end - 0.1)},Name,,0,0,0,,{{\\fad(200,150)}}{s['label']}")
    if False and s['head']:
        ev.append(f"Dialogue: 2,{ts(s['start'])},{ts(end)},Head,,0,0,0,,{{\\c&H2B2BE5&\\t(0,200,\\fscx115\\fscy115)\\t(200,400,\\fscx100\\fscy100)}}{s['head']}")
    if False and s['kind'] == 'end':
        wl = [w.lower() for w, _ in ws]
        def at(word):
            return t0 + next(t for w, t in ws if w.lower().startswith(word))
        marks = [('ЛЮТИЙ 2025', at('це'), at('сьогодні')), ('ЛИСТОПАД 2026', at('сьогодні'), at('але')),
                 ('СЛОВО МОСКАЛІВ?', at('але'), at('перемир')), ('ПАУЗА ПЕРЕД УДАРОМ', at('перемир'), at('ви')), ('26-Й РАЗ?', at('ви'), end)]
        for txt, a, b in marks:
            ev.append(f"Dialogue: 2,{ts(a)},{ts(b)},Head,,0,0,0,,{{\\fs110\\pos(540,420)\\an8\\c&H2B2BE5&\\fad(80,0)}}{txt}" if '?' in txt or 'УДАР' in txt else f"Dialogue: 2,{ts(a)},{ts(b)},Head,,0,0,0,,{{\\fs110\\pos(540,420)\\an8\\fad(80,0)}}{txt}")
(J / 'subs.ass').write_text(head + '\n'.join(ev) + '\n')
print(len(ev))
