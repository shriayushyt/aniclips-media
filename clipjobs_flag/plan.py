"""Flagship MCOC edit: 'Avengers: Doomsday's Doctor Doom is coming to MCOC'.
Writes plan.json (shots, VO placements, caption blocks) consumed by prep.py, mix.py and the Remotion comp."""
import json
TR = '/tmp/mc/AnniversaryTrailer.mp4'; RV = '/tmp/mc/Livestream_MCUDoomReveal.mp4'
FPS = 60
COVER = [0.635, 0.775]
# (out_start, src, src_t, opts)
S = []
def sh(at, src, t, **o): S.append(dict(at=at, src=src, t=t, **o))
tr = lambda at, t, **o: sh(at, TR, t, cover=o.pop('cover', COVER), **o)
rv = lambda at, t, **o: sh(at, RV, t, **o)

# --- hook (no VO yet): iconic face on frame 1, first cut at 0.8 s
tr(0.00, 40.6)
tr(0.80, 38.9)
# VO1 "I am not the storm upon that dark horizon."
tr(1.60, 18.3)
tr(3.25, 20.0)
tr(4.70, 22.0)
# breath + VO2 "Doom is the horizon itself."
tr(6.00, 23.70)
tr(6.95, 25.05)
tr(8.95, 27.42)
# VO3 "Ah, I see."
tr(10.75, 29.4)
tr(11.75, 31.0)
# VO4 "One more pretender."
tr(12.55, 33.0)
tr(14.05, 34.6)
# action peak (fast, 1.75+/s)
t = 15.40
# caption-free source windows only (no inpaint smear on fast action): 0-0.2, 10.0-10.7, 12.0-12.7, 14.0-14.45, 36.75-37.9
for st, d in [(0.05, .10), (10.05, .30), (12.0, .36), (10.35, .30), (12.36, .34), (13.74, .36), (36.75, .6)]:
    tr(round(t, 3), st); t += d
# VO5 "Prepare for the wrath of Doom."
tr(18.10, 38.2)
tr(19.70, 39.2)
tr(20.70, 40.5)
# DROP: title card, host line "Doctor Doom, Doomsday, enters the contest."
rv(23.00, 36.95, card=True)
tr(24.60, 34.9)
tr(25.90, 41.6)
rv(26.80, 42.9, card=True)
# end: "So maybe we do have a December champion after all."
tr(28.55, 38.7)
tr(30.00, 42.4)
END_PIC = 32.10
END = 33.10
for i, s in enumerate(S):
    if i in (6, 7, 10, 12, 18): s['interp'] = 'blend'
    if i in (13, 14, 15, 16, 17): s['interp'] = 'dup'  # no ghosting on chaotic gameplay
    if i in (22, 25): s['lines'] = [[18, 31], [619, 632]]  # gold guide lines in poster source
    if i == 18: s['expo'] = 0.78
    s['dur'] = round((S[i+1]['at'] if i+1 < len(S) else END_PIC) - s['at'], 3)

# VO placements: (src, src_in, src_out, out_at)
VO = [(TR, 18.80, 23.05, 1.80), (TR, 25.05, 29.05, 7.00), (TR, 29.40, 31.10, 10.90),
      (TR, 33.30, 36.10, 12.55), (TR, 38.45, 43.10, 18.25), (RV, 36.30, 41.45, 23.00), (RV, 46.00, 48.85, 28.60)]
def m(vo_i, src_t):
    s, a, b, at = VO[vo_i]; return round(at + (src_t - a), 3)

# caption blocks. each line = list of [word, t, size, flags]; size in px at 1080 wide
L, M, Sm = 230, 120, 80
def blk(lines, end, x=0.5, y=0.5, align='center', kind='dlg', gap=None):
    return dict(lines=lines, end=end, x=x, y=y, align=align, kind=kind, gap=gap)
C = [
    # hook (text only, before VO)
    blk([[["AVENGERS: DOOMSDAY", 0.0, Sm, '']], [["DOCTOR", 0.0, L, ''], ["DOOM", 0.17, L, 'acc']], [["IS COMING TO", 0.40, M, ''], ["MCOC", 0.60, M, 'acc']]],
        1.55, y=0.73, kind='hook'),
    blk([[["I AM", m(0, 18.84), M, ''], ["NOT", m(0, 19.52), M, '']], [["THE", m(0, 19.86), Sm, '']], [["STORM", m(0, 20.36), L, '']]], m(0, 20.86) + 0.2, x=0.07, y=0.24, align='left'),
    blk([[["UPON THAT", m(0, 20.88), Sm, '']], [["DARK", m(0, 21.78), M, '']], [["HORIZON", m(0, 22.44), L, '']]], 6.0, x=0.07, y=0.27, align='left'),
    blk([[["DOOM", m(1, 25.45), L, "acc"]], [["IS THE", m(1, 26.46), Sm, '']], [["HORIZON", m(1, 27.54), L, '']], [["ITSELF", m(1, 28.24), M, '']]], 10.6, x=0.07, y=0.27, align='left'),
    blk([[["AH,", m(2, 29.55), M, '']], [["I SEE", m(2, 29.96), L, '']]], 12.45, y=0.22),
    blk([[["ONE MORE", m(3, 33.44), M, '']], [["PRETENDER", m(3, 34.80), 170, 'acc']]], 15.12, x=0.94, y=0.14, align='right'),
    blk([[["PREPARE", m(4, 38.62), M, '']], [["FOR THE", m(4, 39.70), Sm, '']], [["WRATH", m(4, 40.44), L, '']], [["OF", m(4, 41.28), M, '']]], 22.95, y=0.69),
    blk([[["DOOM", m(4, 42.02), 400, '']]], 22.95, y=0.15, kind='behind'),
    # title card overlay is its own component (kind=card), words follow host VO
    blk([[["DOCTOR", m(5, 36.44), L, ''], ["DOOM", m(5, 37.00), L, 'acc']], [["(DOOMSDAY)", m(5, 37.86), M, '']], [["ENTERS THE CONTEST", m(5, 39.78), Sm, '']]], 28.55, y=0.80, kind='card', gap=[0, 4, 34]),
    blk([[["SO MAYBE WE DO HAVE A", m(6, 46.12), Sm, '']], [["DECEMBER", m(6, 47.34), L, 'acc']], [["CHAMPION", m(6, 47.92), M, '']], [["AFTER ALL", m(6, 48.24), Sm, '']]], END_PIC, y=0.74, kind='shade'),
]
# fit every line into 88% of width (Anton measured with PIL), skew adds ~4%
from PIL import ImageFont
FONT = '/home/user/remo/public/fonts/Anton-Regular.ttf'
def lw(line):
    return sum(ImageFont.truetype(FONT, int(sz)).getlength(w) + sz * 0.16 for w, t, sz, fl in line) * 1.06
for b in C:
    for ln in b['lines']:
        k = min(1.0, 1080 * (1.02 if b['kind'] == 'behind' else 0.86) / lw(ln))
        for w in ln: w[2] = round(w[2] * k)
for b in C:
    if b['kind'] == 'card': b['start'] = 23.0
C.sort(key=lambda b: b['lines'][0][0][1])
for a, b in zip(C, C[1:]):
    a['end'] = round(min(a['end'], b['lines'][0][0][1] - 0.10), 3)
plan = dict(gaps=[[17.80, 18.10]], sfx=[['hit/boom_2_0.wav', 0.0, 0.55], ['whoosh/whoosh_1_0.wav', 15.25, 0.35], ['hit/bassdrop_1_0.wav', 23.0, 0.6], ['riser/riser_1_0.wav', 20.6, 0.25], ['hit/boom_2_1.wav', 18.10, 0.35], ['impact/boom_1_0.wav', 21.82, 0.4]], fg=[21], fps=FPS, W=1080, H=1920, end_pic=END_PIC, end=END, shots=S, vo=VO, caps=C, flash=[],
            song='/mnt/project-files/clipjobs/music/red_sex_restrung.m4a', drop_out=23.0, song_drop=159.44)
json.dump(plan, open('/mnt/project-files/clipjobs/mcoc/flag/plan.json', 'w'), indent=1)
print(len(S), 'shots, end', END)
