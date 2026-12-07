"""7-Star Hercules is coming to MCOC - approved clip Livestream_7StarHercules (host VO = original audio, louder than music).
Murder In My Mind: drop 17.067 s lands at out 11.55 (silent stretch of the stream = HE'S BACK)."""
import json
SRC = '/tmp/mc/Livestream_7StarHercules.mp4'
B = 60 / 117.45; DROP = 11.55; SHIFT = round(DROP + 16 * B - 20.5, 3)    # VO2 src 20.5 -> out after the music section
WIN = [420, 1030]; WY = [640, 1250]
GOLD, GREEN, RED = '#FFC531', '#A7F13A', '#FF4656'
CAP = [0.555, 0.645]
# (src t, beats, mode)  mode: f=full frame (captions covered), w=slide window on our bg, F=full w/ lower cover
S1 = [(0.0, 4, 'f'), (15.0, 5, 'w'), (5.0, 5, 'w'), (7.2, 4, 'f'), (9.3, None, 'w')]
S2 = [(11.7, 2, 'w'), (14.4, 2, 'f'), (15.3, 2, 'w'), (0.4, 2, 'w'), (12.6, 2, 'w'), (17.6, 2, 'w'), (2.4, 2, 'f'), (18.4, 2, 'w')]
S3 = [(16.6, 4, 'w'), (16.0, 4, 'w'), (1.0, 4, 'w'), (13.0, 4, 'w'), (17.0, 4, 'w'), (6.5, 4, 'w'), (2.0, 4, 'w'), (15.5, None, 'w')]
END = round(36.25 + SHIFT + 0.35, 3)
shots, at = [], 0.0
for grp, stop in ((S1, DROP), (S2, None), (S3, END)):
    for t, nb, m in grp:
        d = (stop - at) if nb is None else nb * B
        s = dict(at=round(at, 3), src=SRC, t=t, dur=round(d, 3), nogold=True, whip=0)
        if m == 'f': s['cover'] = CAP
        elif m == 'F': s['cover'] = [0.63, 0.75]
        else: s.update(crop=WIN, win=WY)
        shots.append(s); at += d
def o(src_t): return round(src_t + SHIFT, 3)
K = [(0.0, 'it’s finally', 'HAPPENING', RED, 'fire'), (2.75, 'at long last', '7-STAR HERCULES', GOLD, 'neon'), (6.7, 'a familiar booming', 'LAUGH', GOLD, 'fire'),
     (10.3, 'echoed through', 'CASTLE DOOM', GREEN, 'chev'), (DROP, '', '', GOLD, 'fire'),
     (o(20.6), 'available in', 'BANQUET 2026', GOLD, 'typer'), (o(24.0), 'after years of', 'ANTICIPATION', GOLD, 'foil'),
     (o(26.4), 'the first', 'SUMMONER’S CHOICE', GOLD, 'neon'), (o(29.0), 'triumphant return to the', '7-STAR ROSTER', RED, 'fire'),
     (o(32.2), 'net unit cost', '22,500 UNITS', GREEN, 'chev')]
kw = [dict(at=round(a, 3), until=round(K[i + 1][0] if i + 1 < len(K) else END, 3), conn=c, word=w, color=col, style=st, cont=False, y=300)
      for i, (a, c, w, col, st) in enumerate(K)]
marks = [dict(at=round(DROP + i * B, 3), w=w, d=round(B * 0.92, 3), inv=i == 2, green=False) for i, w in enumerate(['HE’S', 'BACK', 'HERCULES'])]
bgs = [dict(at=0, until=END, color=GOLD, num='7')]
notes = [dict(at=round(DROP + 3 * B, 3), until=round(DROP + 16 * B, 3), text='The first Summoner’s Choice champion', color=GOLD)]
HDR = [dict(at=0, text='7-Star Hercules is coming to MCOC'), dict(at=DROP, text='The Lion of Olympus is back.')]
FX = [dict(k='flash', at=DROP, d=3, c='#ffffff'), dict(k='zoom', at=DROP, d=6), dict(k='shake', at=DROP, d=6),
      dict(k='flash', at=o(20.5), d=2, c=GOLD), dict(k='shake', at=round(DROP + 4 * B, 3), d=4), dict(k='shake', at=o(32.2), d=4)]
SFX = [['hit/bassdrop_1_0.wav', DROP, 0.6], ['whoosh/whoosh_1_0.wav', DROP - 0.45, 0.3], ['whoosh/whoosh_1_0.wav', o(20.5) - 0.2, 0.25]]
VO = [(0.0, 11.5, 0.0), (20.45, 36.25, o(20.45))]
P = dict(fps=60, W=1080, H=1920, end=END, end_pic=99, shots=shots, kw=kw, hdr=HDR, fx=FX, streak=[-9, -8], burst=[[DROP, 0.3]], pip=[],
         lower=dict(at=END - 1.8, text='7-Star Hercules · Banquet 2026'), plates=[], caps=[], marks=marks, bgs=bgs, notes=notes,
         vo=VO, vof=SRC, vog=1.6, sfx=SFX, song='/mnt/user-data/uploads/Videos/clipjobs/music/murder_in_my_mind.m4a',
         song_t0=round(17.067 - DROP, 3), dir='hc1', mix='hc1_mix.wav', cards=[])
json.dump(P, open('/mnt/project-files/clipjobs/mcoc/herc/hcplan.json', 'w'), indent=1)
print(len(shots), 'shots', END, 'SHIFT', SHIFT)
