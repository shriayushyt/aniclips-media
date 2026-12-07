"""That MCOC game you played as a kid is still going strong - approved clip NostalgiaAngle Video1 (narration/stream audio = original audio).
Memory Reboot: section hit at song 39.87 s lands on out DROP (music-only montage), then the story continues."""
import json
SRC = '/tmp/mc/NostalgiaAngle_Video1_MCOCChannel.mp4'
B = 60 / 143.55; WIN = [656, 1264]; WY = [640, 1248]
GOLD, BLUE, RED, GREEN = '#FFC531', '#5FD8FF', '#FF4656', '#A7F13A'
SEG = [(0.0, 3.25), (12.35, 19.5)]                     # before drop
POST = [(19.85, 24.65), (29.05, 41.1), (41.55, 47.1)]  # after drop
DROP = round(sum(b - a for a, b in SEG) + 0.25, 3)
MONT = [(18.3, 2), (19.2, 1), (22.6, 1), (31.4, 2), (42.6, 1), (17.2, 1)]   # 8 beats, music only
shots, vo, at, srcmap = [], [], 0.0, []
def add(t, d):
    global at
    shots.append(dict(at=round(at, 3), src=SRC, t=round(t, 3), dur=round(d, 3), nogold=True, crop=WIN, win=WY, whip=0)); at += d
for a, b in SEG:
    vo.append((a, b, round(at, 3))); srcmap.append((a, b, at)); add(a, b - a)
shots[-1]['dur'] = round(shots[-1]['dur'] + 0.25, 3); at = DROP
for t, nb in MONT: add(t, nb * B)
for a, b in POST:
    vo.append((a, b, round(at, 3))); srcmap.append((a, b, at)); add(a, b - a)
END = round(at + 0.3, 3); shots[-1]['dur'] = round(shots[-1]['dur'] + 0.3, 3)
def o(t):
    for a, b, s in srcmap:
        if a <= t <= b: return round(s + t - a, 3)
    raise ValueError(t)
K = [(0.0, 'where it all started', 'NYCC 2014', GOLD, 'neon'), (o(13.3), 'in the first month', '11 MILLION INSTALLS', GREEN, 'chev'),
     (DROP, '', '', GOLD, 'fire'), (o(19.85), 'character models', 'EXTREMELY DETAILED', BLUE, 'typer'),
     (o(30.7), 'original champs to', 'REIMAGINED CLASSICS', GOLD, 'foil'), (o(36.0), 'new ways to play', 'EXCITING EVENTS', RED, 'fire'),
     (o(39.6), 'a strong, dedicated', 'COMMUNITY', BLUE, 'neon'), (o(41.6), '', 'YES!', GREEN, 'fire'), (o(44.2), 'and there it is', 'MCOC', GOLD, 'neon')]
kw = [dict(at=round(a, 3), until=round(K[i + 1][0] if i + 1 < len(K) else END, 3), conn=c, word=w, color=col, style=st, cont=False, y=300)
      for i, (a, c, w, col, st) in enumerate(K)]
marks = [dict(at=round(DROP + i * 2 * B, 3), w=w, d=round(2 * B * 0.92, 3), inv=i == 2, green=False) for i, w in enumerate(['STILL', 'GOING', 'STRONG'])]
bgs = [dict(at=0, until=END, color=BLUE, num='12')]
notes = [dict(at=0.3, until=DROP, text='Marvel Contest of Champions', color=GOLD), dict(at=round(END - 5.5, 3), until=END, text='Still going strong since 2014', color=GOLD)]
HDR = [dict(at=0, text='That Marvel game you played as a kid?'), dict(at=DROP, text='MCOC is still going strong.')]
FX = [dict(k='flash', at=DROP, d=3, c='#ffffff'), dict(k='zoom', at=DROP, d=6), dict(k='shake', at=DROP, d=6), dict(k='shake', at=o(41.6), d=5)]
SFX = [['hit/bassdrop_1_0.wav', DROP, 0.55], ['whoosh/whoosh_1_0.wav', DROP - 0.45, 0.3]]
P = dict(fps=60, W=1080, H=1920, end=END, end_pic=99, shots=shots, kw=kw, hdr=HDR, fx=FX, streak=[-9, -8], burst=[[DROP, 0.3]], pip=[],
         lower=dict(at=END - 1.8, text='Who else played it back then?'), plates=[], caps=[], marks=marks, bgs=bgs, notes=notes,
         vo=vo, vof=SRC, vog=1.6, sfx=SFX, song='/mnt/user-data/uploads/Videos/clipjobs/music/memory_reboot.m4a',
         song_t0=round(39.87 - DROP, 3), dir='n1', mix='n1_mix.wav', cards=[])
json.dump(P, open('/mnt/project-files/clipjobs/mcoc/nost/nplan.json', 'w'), indent=1)
print(len(shots), 'shots', END, 'DROP', DROP)
