"""Doom x Hymn (sped) - copies IG reel DgnXPjcIRnh look: song-led, thin typed caption line + green key word,
huge hand-drawn marker flash words, white flashes. Captions = Doom's REAL trailer lines (no song lyrics)."""
import json
B = json.load(open('/mnt/project-files/clipjobs/mcoc/uad/plan_yt.json'))
SP = 1.0595; T0 = 80.1 / SP
G0, BT = 0.30, 0.6266           # beat grid of the sped song section
def snap(t, q=BT / 2):
    return round(G0 + round((t - G0) / q) * q, 3) if t > 0.2 else 0.0
# lines: (TR start, TR end, out at) from the YT plan, text, key words with TR times, marker words
LINES = [
 ('I cannot allow pretenders to my throne', [('pretenders', 1.68, 'm'), ('throne', 3.64, 'g')]),
 ('I burn with a fire ripped from stellar gods', [('fire', 5.6, 'g'), ('gods', 7.7, 'm')]),
 ('Fight.', [('fight', 9.3, 'm')]), ('Lead.', [('lead', 10.05, 'm')]), ('Power.', [('power', 12.55, 'm')]), ('Pray.', [('pray', 14.75, 'm')]),
 ('The results shall be the same', [('same', 17.15, 'g')]),
 ('I am not the storm upon that dark horizon', [('storm', 19.3, 'm'), ('horizon', 21.33, 'g')]),
 ('Doom is the horizon itself', [('doom', 24.75, 'm'), ('itself', 26.35, 'g')]),
 ('One more pretender', [('pretender', 34.1, 'g')]),
 ('Prepare for the wrath of Doom', [('wrath', 39.6, 'm'), ('doom', 41.0, 'm')]),
]
caps, marks = [], []
for (a, b, at), (txt, keys) in zip(B['vo'], LINES):
    o = at - a
    caps.append(dict(at=round(at, 3), end=round(at + (b - a) + 0.25, 3), text=txt.lower(),
                     keys=[dict(w=w, at=round(t + o, 3)) for w, t, k in keys]))
    for w, t, k in keys:
        if k == 'm': marks.append(dict(at=round(t + o, 3), w=w.upper(), d=0.42, inv=len(marks) % 3 == 2, green=w in ('doom', 'storm')))
# cuts on the half-beat grid
sh = [dict(s) for s in B['shots']]
for s in sh:
    n = snap(s['at']); s['t'] = round(max(0, s['t'] + n - s['at']), 3); s['at'] = n
for i, s in enumerate(sh):
    nxt = sh[i + 1]['at'] if i + 1 < len(sh) else B['end']
    s['dur'] = round(nxt - s['at'], 3); s['whip'] = 0
sh = [s for s in sh if s['dur'] > 0.05]
FX = [dict(k='flash', at=m['at'] - 0.02, d=4, c='#ffffff') for m in marks[::2]]
P = dict(B, shots=sh, kw=[], caps=caps, marks=marks, hdr=[dict(at=0, text='')], fx=FX, streak=[-9, -8], burst=[], pip=[],
         song='/mnt/project-files/clipjobs/mcoc/hymn/hymn_fast.wav', song_t0=round(T0, 3), sfx=[], dir='h1', mix='h1_mix.wav',
         lower=dict(at=B['end'] - 1.9, text='Doctor Doom (Doomsday) · Marvel Contest of Champions'))
json.dump(P, open('/mnt/project-files/clipjobs/mcoc/hymn/hplan.json', 'w'), indent=1)
print(len(sh), 'shots', P['end'], 's', len(marks), 'marks'); print([ (s['at'], s['dur']) for s in sh])
