"""7-Star Doctor Doom is coming to MCOC - approved clips MemeAngle Video3 (host announcement) + Video1 (Doom gameplay) + Doom's real trailer lines.
Montagem Tomada drop (song 7.37 s) at out DROP; all game windows kept whole on our bg."""
import json
M3 = '/tmp/mc/MemeAngle_Video3_MCOCChannel.mp4'; M1 = '/tmp/mc/MemeAngle_Video1_Lagacy.mp4'
DV = '/mnt/project-files/clipjobs/mcoc/uad/voice_full.flac'
B = 60 / 129.2; WIN = [656, 1264]; WY = [640, 1248]
GREEN, GOLD, VIOLET = '#A7F13A', '#FFD16D', '#C4A0FA'
shots, vo, at = [], [], 0.0
def add(src, t, d):
    global at
    shots.append(dict(at=round(at, 3), src=src, t=round(t, 3), dur=round(d, 3), nogold=True, crop=WIN, win=WY, whip=0)); at += d
# cold open: Doom's line over his gameplay
vo.append((33.05, 35.70, 0.0, DV)); add(M1, 6.0, 1.4); add(M1, 4.0, 1.4)
# host announcement (in sync with his slide + facecam)
HO = at; vo.append((3.55, 11.95, round(at, 3), M3)); add(M3, 3.55, 11.95 - 3.55)
DROP = round(at + 0.15, 3); shots[-1]['dur'] = round(shots[-1]['dur'] + 0.15, 3); at = DROP
for t, nb in [(5.1, 2), (2.0, 2), (8.0, 2), (11.4, 2), (3.0, 2), (9.5, 2), (0.6, 2), (10.4, 2)]: add(M1, t, nb * B)  # music-only montage
L = [(18.30, 23.30), (24.55, 28.30), (37.80, 42.30)]
VS = [[(M3, 0.5, 2.5), (M1, 6.2, 2.5)], [(M1, 4.1, 1.9), (M3, 13.0, 1.95)], [(M1, 2.6, 2.3), (M1, 8.6, 2.4)]]
LA = []
for (a, b), vis in zip(L, VS):
    LA.append(at); vo.append((a, b, round(at, 3), DV))
    for src, t, d in vis: add(src, t, d)
END = round(at + 0.2, 3); shots[-1]['dur'] = round(shots[-1]['dur'] + 0.2, 3)
K = [(0.0, 'one more', 'PRETENDER', GREEN, 'neon'), (HO, '7-star', 'DOCTOR DOOM', GREEN, 'fire'), (HO + 4.9, 'to fight back against', 'STELLAR FORGE', VIOLET, 'typer'),
     (DROP, '', '', GREEN, 'fire'), (LA[0], 'I am not the', 'STORM', VIOLET, 'fire'), (LA[1], 'Doom is the', 'HORIZON ITSELF', GOLD, 'foil'),
     (LA[2], 'prepare for the', 'WRATH OF DOOM', GREEN, 'chev')]
kw = [dict(at=round(a, 3), until=round(K[i + 1][0] if i + 1 < len(K) else END, 3), conn=c, word=w, color=col, style=st, cont=False, y=300)
      for i, (a, c, w, col, st) in enumerate(K)]
marks = [dict(at=round(DROP + i * 2 * B, 3), w=w, d=round(2 * B * 0.92, 3), inv=i == 2, green=i != 2) for i, w in enumerate(['7-STAR', 'DOCTOR', 'DOOM'])]
bgs = [dict(at=0, until=END, color=GREEN, num='7')]
notes = [dict(at=round(HO + 0.2, 3), until=DROP, text='Coming to the Contest', color=GREEN)]
HDR = [dict(at=0, text='7-Star Doctor Doom is coming to MCOC'), dict(at=DROP, text='Bow to Doom.')]
FX = [dict(k='flash', at=DROP, d=3, c='#A7FF3D'), dict(k='zoom', at=DROP, d=6), dict(k='shake', at=DROP, d=6),
      dict(k='shake', at=round(LA[0], 3), d=4), dict(k='flash', at=round(LA[2], 3), d=2, c='#ffffff'), dict(k='shake', at=round(LA[2], 3), d=5)]
SFX = [['hit/bassdrop_1_0.wav', DROP, 0.6], ['whoosh/whoosh_1_0.wav', DROP - 0.45, 0.3]]
P = dict(fps=60, W=1080, H=1920, end=END, end_pic=99, shots=shots, kw=kw, hdr=HDR, fx=FX, streak=[-9, -8], burst=[[DROP, 0.3]], pip=[],
         lower=dict(at=END - 1.8, text='7-Star Doctor Doom · MCOC'), plates=[], caps=[], marks=marks, bgs=bgs, notes=notes,
         vo=vo, vog=1.6, sfx=SFX, song='/mnt/user-data/uploads/Videos/clipjobs/music/montagem_tomada.m4a',
         song_t0=round(7.37 - DROP, 3), dir='d7', mix='d7_mix.wav', cards=[])
json.dump(P, open('/mnt/project-files/clipjobs/mcoc/doom7/dplan.json', 'w'), indent=1)
print(len(shots), 'shots', END, 'DROP', DROP, 'song_t0', P['song_t0'])
