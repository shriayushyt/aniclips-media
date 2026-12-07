"""5 Marvel characters you probably didn't know were playable in MCOC - approved clip Top5Angle Video1.
Game window kept whole in its original 16:9 frame on our own designed background (no blurred fill). Beat cuts on Passo Bem Solto."""
import json
SRC = '/tmp/mc/Top5.mp4'; WIN = [656, 1264]
B = 60 / 129.2; INTRO = 6 * B; SONG_DROP = 13.49
C = [('#1', 'INFAMOUS IRON MAN', '(Doctor Doom)', '#A7F13A', 'neon', [(3.3, 4), (5.2, 4), (6.9, 4)]),
     ('#2', 'SPIDER-MAN NOIR', '', '#FFD16D', 'typer', [(9.0, 3), (10.6, 5), (12.95, 3)]),
     ('#3', 'SPIDER-SLAYER', '(J. Jonah Jameson)', '#C4A0FA', 'fire', [(14.55, 5), (16.9, 2), (18.1, 3)]),
     ('#4', 'COSMIC GHOST RIDER', '', '#5FD8FF', 'chev', [(20.0, 3), (21.2, 3), (23.0, 3), (24.4, 3)]),
     ('#5', 'GWENOM', '', '#FF6FB5', 'foil', [(27.4, 3), (29.2, 3), (32.4, 3), (35.5, 3), (37.3, 4)])]
shots = [dict(at=0.0, src=SRC, t=0.0, dur=round(3 * B, 3), nogold=True, cover=[0.40, 0.60], white=True, whip=0),
         dict(at=round(3 * B, 3), src=SRC, t=1.5, dur=round(3 * B, 3), nogold=True, cover=[0.40, 0.60], white=True, whip=0)]
at = INTRO; kw, bg, notes, FX, SFX = [], [], [], [], []
kw.append(dict(at=0.0, until=INTRO, conn="didn't know these were", word='PLAYABLE', color='#A7F13A', style='fire', cont=False, y=1080))
for num, name, sub, col, st, ss in C:
    a0 = at
    for j, (t, nb) in enumerate(ss):
        d = nb * B
        shots.append(dict(at=round(at, 3), src=SRC, t=t, dur=round(d, 3), nogold=True, crop=WIN, win=WIN, whip=1 if j == 0 else 0))
        at += d
    kw.append(dict(at=round(a0, 3), until=round(at, 3), conn=num, word=name, color=col, style=st, cont=False, y=300))
    bg.append(dict(at=round(a0, 3), until=round(at, 3), color=col, num=num[1:]))
    if sub: notes.append(dict(at=round(a0 + 0.3, 3), until=round(at, 3), text=sub, color=col))
    FX += [dict(k='flash', at=round(a0, 3), d=3, c='#ffffff'), dict(k='shake', at=round(a0, 3), d=4)]
    SFX.append(['whoosh/whoosh_1_0.wav', round(a0 - 0.12, 3), 0.35])
END = round(at, 3)
SFX.append(['hit/bassdrop_1_0.wav', round(INTRO, 3), 0.5])
P = dict(fps=60, W=1080, H=1920, end=END, end_pic=99, shots=shots, kw=kw, hdr=[dict(at=0, text='5 champs you didn’t know were in MCOC')], fx=FX,
         streak=[-9, -8], burst=[], pip=[], lower=dict(at=END - 1.8, text='Which one surprised you most?'), plates=[], caps=[], marks=[], bgs=bg, notes=notes,
         vo=[], sfx=SFX, song='/mnt/user-data/uploads/Videos/clipjobs/music/passo_bem_solto.m4a', song_t0=round(SONG_DROP - INTRO, 3), dir='t1', mix='t1_mix.wav', cards=[])
json.dump(P, open('/mnt/project-files/clipjobs/mcoc/top5/tplan.json', 'w'), indent=1)
print(len(shots), 'shots', END)
