"""v5: 'How do you beat Doctor Doom?' - copies ref IG DgQAWYmCeYc structure: slow problem intro (0-5 s), light-streak chapter wipe,
dialogue close-ups cut on beats (~0.55-0.75 s), drop on DOOM, rapid 0.4-0.65 s cuts after, keywords on the spoken word.
ALL shots full-frame 9:16 AnniversaryTrailer (no windowed/cropped shots). YT=1 prepends Doom's intro lines (30 s+)."""
import json, os
YT = os.environ.get('YT') == '1'
TR = '/tmp/mc/AnniversaryTrailer.mp4'; CT = [0.635, 0.775]
GOLD, GREEN, RED, VIOLET = '#FFD16D', '#A7F13A', '#F04F62', '#C4A0FA'
DROP = 10.65
VO = [(9.15, 9.75, 0.40), (9.95, 10.75, 1.05), (12.40, 13.20, 1.75), (14.60, 15.30, 2.45), (15.40, 18.00, 3.05),
      (18.30, 23.30, 5.50), (24.55, 28.30, 10.45), (33.05, 35.70, 14.20), (37.80, 42.30, 16.85)]
END = 22.3
P = [(0.00, 41.6), (0.40, 9.15), (1.05, 10.0), (1.75, 12.4), (2.45, 14.6), (3.05, 16.0), (3.80, 17.0), (4.45, 39.0),
     (5.50, 18.55), (6.50, 19.5), (7.10, 20.3), (7.66, 30.25), (8.53, 22.3), (9.30, 31.2), (9.95, 25.6), (10.45, 24.55),
     (10.65, 33.9), (11.25, 27.2), (11.85, 38.55), (12.25, 39.0), (12.90, 28.6), (13.40, 30.6),
     (14.20, 33.05), (14.85, 34.4), (15.25, 35.0), (15.90, 32.7), (16.50, 36.4), (16.85, 37.8), (17.50, 38.4), (18.10, 31.8),
     (18.65, 41.0), (19.30, 39.1), (19.75, 33.6), (20.05, 42.2)]
STREAK = (5.00, 5.10)            # black + contracting light streak (ref 4.9-5.4)
WHIP = {7.66, 9.30, 13.40, 18.10}
K = [(0.0, 'the', 'BIG PROBLEM', GREEN, 'neon'), (0.55, '', 'FIGHT.', VIOLET, 'foil'), (1.15, '', 'LEAD.', VIOLET, 'fire'), (1.90, '', 'POWER.', GOLD, 'foil'), (2.60, '', 'PRAY.', GOLD, 'fire'),
     (3.15, 'The results shall be', '', GOLD, 'chev'), (4.80, 'The results shall be', 'THE SAME', GOLD, 'chev'), (5.00, '', '', GOLD, 'fire'),
     (5.62, 'I am not the', '', RED, 'fire'), (6.50, 'I am not the', 'STORM', RED, 'fire'),
     (7.66, 'upon that', '', VIOLET, 'typer'), (8.53, 'upon that', 'DARK HORIZON', VIOLET, 'typer'),
     (10.65, 'the', 'DOOM', GREEN, 'neon'), (12.25, 'is the', 'HORIZON ITSELF', GOLD, 'foil'),
     (14.40, 'One more,', '', GREEN, 'chev'), (15.25, 'One more,', 'PRETENDER', GREEN, 'chev'),
     (17.00, 'Prepare for the', '', GREEN, 'typer'), (18.65, 'Prepare for the', 'WRATH', GREEN, 'typer'), (20.05, 'of', 'DOOM', GREEN, 'neon'),
     (21.40, '', '', GREEN, 'fire')]
HDR = [(0.0, 'How do you beat Doctor Doom?'), (5.5, 'You don’t.')]
LOWER = (21.40, 'Doctor Doom (Doomsday) enters the Contest')
FX = [dict(k='flash', at=DROP, d=2, c='#A7FF3D'), dict(k='zoom', at=DROP, d=6), dict(k='shake', at=DROP, d=5), dict(k='rgb', at=DROP, d=3),
      dict(k='shake', at=0.55, d=4), dict(k='shake', at=1.90, d=4), dict(k='shake', at=4.80, d=5), dict(k='flash', at=6.50, d=2, c='#ffffff'), dict(k='shake', at=6.50, d=5),
      dict(k='zoom', at=12.25, d=5), dict(k='rgb', at=15.25, d=3), dict(k='shake', at=15.25, d=4), dict(k='flash', at=18.65, d=2, c='#ffffff'), dict(k='shake', at=18.65, d=6),
      dict(k='zoom', at=20.05, d=6), dict(k='shake', at=20.05, d=5)]
SFX = [['hit/bassdrop_1_0.wav', DROP, 0.55], ['whoosh/whoosh_1_0.wav', 4.95, 0.35]] + [['whoosh/whoosh_1_0.wav', w - 0.08, 0.18] for w in sorted(WHIP)]
song_t0 = 80.5          # same Alvida section the reference uses (chroma match ~80.5-82.5 s); beats land on our cuts
if YT:
    O = 7.0
    VO = [(1.45, 4.30, 0.0), (4.45, 8.55, 2.90)] + [(a, b, at + O) for a, b, at in VO]
    P = [(0.0, 1.45), (1.30, 2.9), (2.90, 4.45), (4.30, 5.9), (5.55, 7.0)] + [(at + O, t) for at, t in P]
    K = [(0.0, 'I cannot allow', '', VIOLET, 'fire'), (0.23, 'I cannot allow', 'PRETENDERS', VIOLET, 'fire'), (1.75, 'to my', 'THRONE.', GOLD, 'foil'),
         (2.90, 'I burn with a fire', '', VIOLET, 'typer'), (4.15, 'ripped from', '', VIOLET, 'typer'), (5.65, 'ripped from', 'STELLAR GODS.', VIOLET, 'typer')] + [(at + O, c, w, col, st) for at, c, w, col, st in K]
    HDR = [(0.0, ''), (0.5, 'How do you beat Doctor Doom?'), (3.0, 'You don’t.')]
    FX = [dict(e, at=e['at'] + O) for e in FX] + [dict(k='shake', at=0.23, d=4), dict(k='zoom', at=5.65, d=5), dict(k='flash', at=3.0, d=3, c='#A7FF3D'), dict(k='zoom', at=3.0, d=5)]
    SFX = [[f, at + O, g] for f, at, g in SFX]
    STREAK = (STREAK[0] + O, STREAK[1] + O); WHIP = {w + O for w in WHIP}
    LOWER = (LOWER[0] + O, LOWER[1]); END = END + O + 1.0; song_t0 = 80.5 - O
BURST = [(DROP + (O if YT else 0), 0.35)]
PIP = [dict(at=DROP + (O if YT else 0) + 0.05, d=0.6, src=31.0, x=50, y=300, w=270, h=480), dict(at=DROP + (O if YT else 0) + 0.15, d=0.5, src=41.2, x=760, y=1420, w=270, h=480)]
shots = []
for i, (at, t) in enumerate(P):
    nxt = P[i + 1][0] if i + 1 < len(P) else END
    shots.append(dict(at=at, src=TR, t=t, dur=round(nxt - at, 3), cover=CT, nogold=True, whip=int(round(at, 2) in {round(w, 2) for w in WHIP})))
    assert not (t < 40.45 and t + (nxt - at) + 0.15 > 40.25), ('white flash', at, t)
kw = []
for i, (at, c, w, col, st) in enumerate(K):
    nxt = K[i + 1][0] if i + 1 < len(K) else END
    kw.append(dict(at=at, until=nxt, conn=c, word=w, color=col, style=st, cont=(i > 0 and K[i - 1][1] == c and c != '')))
plan = dict(fps=60, W=1080, H=1920, end=round(END, 3), end_pic=99, shots=shots, kw=kw, hdr=[dict(at=a, text=t) for a, t in HDR], fx=FX,
            streak=STREAK, burst=BURST, pip=PIP, lower=dict(at=LOWER[0], text=LOWER[1]),
            vo=VO, sfx=SFX, song='/mnt/user-data/uploads/Videos/clipjobs/music/alvida_slowed.m4a', song_t0=round(song_t0, 3),
            dir='u5_yt' if YT else 'u5', mix='u5_mix_yt.wav' if YT else 'u5_mix.wav', cards=[])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plan_yt.json' if YT else 'plan.json')
json.dump(plan, open(out, 'w'), indent=1); print(out, len(shots), 'shots', round(END, 2), 's')
