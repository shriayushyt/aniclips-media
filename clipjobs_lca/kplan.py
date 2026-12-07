"""Knull, God of the Symbiotes - MCOC montage (approved clip AbilitiesBroughtToLife Video2).
Beat cuts on DVRST Close Eyes (drop 22.3 s lands on the SP3 cinematic at out 6.0). Original aspect, our plates cover the burned labels."""
import json
SRC = '/tmp/mc/AbilitiesBroughtToLifeAngle_Video2_MCOCChannel.mp4'
B = 60 / 129.2; DROP = 6.0
RED, GREEN, GOLD = '#FF2A3A', '#A7F13A', '#FFD16D'
# (src t, beats)
S = [(25.45, 2), (2.6, 3), (0.5, 2), (23.0, 2), (4.2, 2), (24.2, None),        # pre-drop (last fills to DROP)
     (25.0, 4), (6.4, 3), (8.0, 3), (9.5, 2), (12.9, 4),                        # drop -> SP1
     (15.0, 3), (17.0, 3), (18.7, 3), (20.0, 2), (22.5, 4),                     # SP2
     (27.2, 3), (28.0, 3), (29.0, 4), (30.2, 4), (31.55, 4.5), (3.75, 4.5)]       # SP3 -> hero end
shots, at = [], 0.0
for i, (t, nb) in enumerate(S):
    d = (DROP - at) if nb is None else nb * B
    intro = t < 6.3
    s = dict(at=round(at, 3), src=SRC, t=t, dur=round(d, 3), nogold=True, whip=0)
    if intro: s['cover'] = [0.38, 0.66]; s['white'] = True
    shots.append(s); at += d
END = round(at, 3)
def sp(t): return 0 if t < 6.3 else 1 if t < 15 else 2 if t < 25 else 3
PL = {1: ('SPECIAL ATTACK 1', 'ALL-BLACK THE NECROSWORD'), 2: ('SPECIAL ATTACK 3', 'SYMBIOTE CORRUPTION'), 3: ('CINEMATIC SPECIAL ATTACK 3', 'GOD OF THE SYMBIOTES')}
plates = []
for s in shots:
    k = sp(s['t'])
    if k: plates.append(dict(at=s['at'], until=round(s['at'] + s['dur'], 3), sp=k, label=PL[k][0], title=PL[k][1]))
K = [dict(at=0.93, conn='god of the', word='SYMBIOTES', color=RED, style='fire'),
     dict(at=2.32, conn='', word='KNULL', color=RED, style='neon'),
     dict(at=3.25, conn='', word='', color=RED, style='fire')]
endhero = shots[-1]['at']
K += [dict(at=endhero, conn='the', word='KNULL', color=RED, style='neon')]
kw = []
for i, k in enumerate(K):
    nxt = K[i + 1]['at'] if i + 1 < len(K) else END
    kw.append(dict(k, until=nxt, cont=False))
kw.insert(-1, dict(at=4.18, until=endhero, conn='', word='', color=RED, style='fire', cont=False))
HDR = [dict(at=0, text='Is Knull the scariest champion in MCOC?'), dict(at=DROP, text='MCOC brought his comics to life.')]
FX = [dict(k='flash', at=DROP, d=3, c='#FF2A3A'), dict(k='zoom', at=DROP, d=6), dict(k='shake', at=DROP, d=6), dict(k='rgb', at=DROP, d=4)]
for s in shots[7:]:
    if s['t'] in (15.0, 27.2): FX += [dict(k='flash', at=s['at'], d=2, c='#ffffff'), dict(k='shake', at=s['at'], d=4)]
    elif s['t'] in (12.9, 22.5, 29.0, 30.2): FX += [dict(k='shake', at=s['at'], d=4)]
SFX = [['hit/bassdrop_1_0.wav', DROP, 0.6], ['whoosh/whoosh_1_0.wav', DROP - 0.45, 0.3]]
VO = [(29.0, 31.6, round(shots[18]['at'], 3))]            # Knull's roar from the separated clip vocals (original audio)
P = dict(fps=60, W=1080, H=1920, end=END, end_pic=99, shots=shots, kw=kw, hdr=HDR, fx=FX, streak=[-9, -8], burst=[[DROP, 0.3]], pip=[],
         lower=dict(at=END - 1.6, text='Knull · God of the Symbiotes'), plates=plates, caps=[], marks=[],
         vo=VO, vof='/mnt/project-files/clipjobs/mcoc/knull/kn_audio_(Vocals)_UVR-MDX-NET-Inst_HQ_3.flac', vog=2.2,
         orig=[(s['t'], s['dur'], s['at']) for s in shots], origf='/mnt/project-files/clipjobs/mcoc/knull/kn_audio_(Instrumental)_UVR-MDX-NET-Inst_HQ_3.flac',
         sfx=SFX, song='/mnt/user-data/uploads/Videos/clipjobs/music/close_eyes.m4a', song_t0=round(22.3 - DROP, 3), dir='k1', mix='k1_mix.wav', cards=[])
json.dump(P, open('/mnt/project-files/clipjobs/mcoc/knull/kplan.json', 'w'), indent=1)
print(len(shots), 'shots', END, 's'); print([(s['at'], s['t'], s['dur']) for s in shots])
