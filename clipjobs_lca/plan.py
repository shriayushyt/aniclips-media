"""'How do you beat Doctor Doom?' - Underrated-Avengers-style dialogue edit (ref IG DgQAWYmCeYc).
White top bar w/ quoted chapter title, one huge extruded keyword per REAL Doom line (AnniversaryTrailer VO),
Alvida slowed+reverb under, drop (song 33.2 s) on "DOOM is the horizon itself". YT=1 adds the 'pretenders/stellar gods' intro (30 s+)."""
import json, os
YT = os.environ.get('YT') == '1'
TR = '/tmp/mc/AnniversaryTrailer.mp4'; RV = '/tmp/mc/Livestream_MCUDoomReveal.mp4'
CT = [0.635, 0.775]; CR = [0.665, 0.745]
OFF = 8.55 if YT else 0.0
GOLD, GREEN, RED, VIOLET = '#FFD16D', '#A8FF42', '#FF4D5E', '#C59BFF'
# voice segments: (src_a, src_b, out_at)  - src = AnniversaryTrailer time
VO = [(9.05, 9.85, 0.00), (9.90, 11.30, 0.80), (12.30, 13.60, 2.20), (14.45, 15.35, 3.50), (15.40, 18.00, 4.40),
      (18.30, 23.30, 7.00), (24.55, 28.30, 12.25), (33.05, 35.70, 16.00), (37.80, 42.30, 18.65)]
END_PIC = 23.15; END = 25.0
# pictures: (out_at, src, src_t, opts)
P = [(0.00, TR, 9.05, {}), (0.80, TR, 9.90, {}), (2.20, TR, 12.30, {}), (3.50, TR, 14.45, {}), (4.40, TR, 15.40, {}),
     (7.00, TR, 18.30, {}), (9.16, TR, 30.25, dict(whip=1)), (10.03, TR, 21.33, {}),
     (12.25, TR, 24.55, {}), (12.45, RV, 0.20, {}), (14.05, RV, 15.0, dict(whip=1)),
     (16.00, TR, 33.05, {}), (18.65, TR, 37.80, {}), (21.05, TR, 40.50, {})]
# keywords: (out_at, connector, word, colour, hold_until)
K = [(0.0, '', 'FIGHT.', GOLD), (0.95, '', 'LEAD.', GOLD), (2.45, '', 'POWER.', GOLD), (3.80, '', 'PRAY.', GOLD),
     (4.50, 'The results shall be', '', GOLD), (6.15, 'The results shall be', 'THE SAME', GOLD),
     (7.12, 'I am not the', '', RED), (8.00, 'I am not the', 'STORM', RED),
     (9.16, 'upon that', '', VIOLET), (10.03, 'upon that', 'DARK\nHORIZON', VIOLET),
     (12.45, '', 'DOOM', GREEN), (14.05, 'is the', 'HORIZON\nITSELF', GREEN),
     (16.20, 'One more,', '', GREEN), (17.05, 'One more,', 'PRETENDER', GREEN),
     (18.80, 'Prepare for the', '', GREEN), (20.45, 'Prepare for the', 'WRATH', GREEN), (21.85, 'Prepare for the', 'WRATH\nOF DOOM', GREEN)]
HDR = [(0.0, 'How do you beat Doctor Doom?'), (7.0, 'You don’t.'), (END_PIC, 'Marvel Contest of Champions')]
FX = [dict(k='flash', at=12.45, d=4, c=GREEN), dict(k='shake', at=12.45, d=8), dict(k='rgb', at=12.45, d=4),
      dict(k='flash', at=8.00, d=3, c=RED), dict(k='shake', at=8.00, d=5), dict(k='shake', at=20.45, d=6), dict(k='flash', at=21.05, d=2, c=GREEN),
      dict(k='rgb', at=17.05, d=3), dict(k='shake', at=0.10, d=4)]
SFX = [['hit/bassdrop_1_0.wav', 12.45, 0.55], ['whoosh/whoosh_1_0.wav', 9.06, 0.25], ['whoosh/whoosh_1_0.wav', 13.95, 0.25], ['impact/boom_1_0.wav', END_PIC, 0.35]]
if YT:   # Doom's own intro lines first
    VO = [(0.0, 8.55, 0.0)] + [(a, b, at + OFF) for a, b, at in VO]
    P = [(0.0, TR, 0.0, {}), (4.45, TR, 4.45, {})] + [(at + OFF, s, t, o) for at, s, t, o in P]
    K = [(0.0, 'I cannot allow', '', GOLD), (1.68, 'I cannot allow', 'PRETENDERS', GOLD), (3.55, 'to my', 'THRONE.', GOLD),
         (4.50, 'I burn with a fire', '', GOLD), (6.10, 'ripped from', '', GOLD), (7.20, 'ripped from', 'STELLAR\nGODS.', GOLD)] + [(at + OFF, c, w, col) for at, c, w, col in K]
    HDR = [(0.0, 'How do you beat Doctor Doom?')] + [(at + OFF, h) for at, h in HDR[1:]]
    FX = [dict(e, at=e['at'] + OFF) for e in FX] + [dict(k='shake', at=1.68, d=4), dict(k='flash', at=7.20, d=3, c=GOLD)]
    SFX = [[f, at + OFF, g] for f, at, g in SFX]
    END_PIC += OFF; END += OFF
shots = []
for i, (at, src, t, o) in enumerate(P):
    nxt = P[i + 1][0] if i + 1 < len(P) else END
    shots.append(dict(at=at, src=src, t=t, dur=round(nxt - at, 3), cover=CT if src == TR else CR, nogold=True, **o))
kw = []
for i, (at, c, w, col) in enumerate(K):
    nxt = K[i + 1][0] if i + 1 < len(K) else END_PIC
    kw.append(dict(at=at, until=nxt, conn=c, word=w, color=col, cont=(i > 0 and K[i - 1][1] == c and c != '')))
song_t0 = 33.2 - (12.45 + OFF)
plan = dict(fps=60, W=1080, H=1920, end=END, end_pic=END_PIC, shots=shots, kw=kw, hdr=[dict(at=a, text=t) for a, t in HDR], fx=FX,
            vo=VO, sfx=SFX, song='/mnt/user-data/uploads/Videos/clipjobs/music/alvida_slowed.m4a', song_t0=round(song_t0, 3),
            dir='u_shots_yt' if YT else 'u_shots', mix='u_mix_yt.wav' if YT else 'u_mix.wav', cards=[])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plan_yt.json' if YT else 'plan.json')
json.dump(plan, open(out, 'w'), indent=1); print(out, len(shots), 'shots', END, 's')
