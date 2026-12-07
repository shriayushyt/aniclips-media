"""'Lights, Camera, Action' trend edit: Doctor Doom's MCOC eras.
Song = the trend reel's own audio (22.7 s, ~95.7 BPM, beat k at 0.09 + 0.6285 k).
Writes plan.json for lprep.py (footage), lmix.py (audio) and the Remotion comp /home/user/lca."""
import json, os
YT = os.environ.get('YT') == '1'   # 30 s+ YouTube cut: the 8-beat section (beats 18-26) plays 3x
LOOPS = 2 if YT else 0
LD = 0.0
M = '/mnt/user-data/uploads/Videos/clipjobs/mcoc/'
TR = '/tmp/mc/AnniversaryTrailer.mp4'
RV = '/tmp/mc/Livestream_MCUDoomReveal.mp4'
TOP5 = M + 'Variety/Copy of Top5Angle_Video1_MCOCChannel.mp4'
MEME3 = M + 'Memes/Copy of MemeAngle_Video3_MCOCChannel.mp4'
MEME1 = M + 'Memes/Copy of MemeAngle_Video1_Lagacy.mp4'
COVER = [0.635, 0.775]
FPS = 60
BT = [0.09, 0.74, 1.39, 2.0, 2.62, 3.27, 3.9, 4.53, 5.15, 5.78, 6.43, 7.06, 7.69, 8.31, 8.94, 9.59, 10.22, 10.84, 11.47, 12.1,
      12.72, 13.35, 13.98, 14.63, 15.26, 15.88, 16.51, 17.14, 17.76, 18.39, 19.04]   # librosa beat track of the song
def beat0(k): return BT[k] if k < len(BT) else round(BT[-1] + 0.6285 * (k - len(BT) + 1), 3)
LD = BT[26] - BT[18]          # one loop = 8 beats
def beat(k):                  # beat k on the (possibly looped) song
    n = min(LOOPS, max(0, -(-(k - 26) // 8)))
    return round(beat0(k - 8 * n) + n * LD, 3)
SH = LOOPS * 8; DT = LOOPS * LD   # later beats/times move by SH beats / DT seconds

# --- timeline cards (intro). crop = [y0, y1] of the source's own 16:9 picture window (no zoom), None = full frame
CARDS = [
    dict(id='cA', src=TOP5, t=3.0, dur=2.7, crop=[640, 1247], era='ERA I', name='INFAMOUS IRON MAN', at=0.0, end=2.5),
    dict(id='cB', src=MEME3, t=0.0, dur=3.0, crop=[656, 1263], era='ERA II', name='THE 7-STAR ERA', at=2.5, end=5.08),
    dict(id='cC', src=RV, t=17.1, dur=2.4, crop=None, cover=[0.665, 0.745], era='ERA III', name='DOOMSDAY', at=5.08, end=7.0),
]
# --- montage (full-frame 9:16). (song_at, src, src_t, opts)
S = []
def sh(at, src, t, **o): S.append(dict(at=at, src=src, t=t, **o))
tr = lambda at, t, **o: sh(at, TR, t, cover=COVER, **o)
rv = lambda at, t, **o: sh(at, RV, t, cover=[0.665, 0.745], **o)
win = lambda at, src, t, crop, **o: sh(at, src, t, crop=crop, win=True, **o)
tr(9.25, 38.56, con=1.12)  # Doom fades into the viewfinder before ACTION (ref: subject already there)            # ACTION: Doom stands in the ring
if not YT:
    tr(beat(16), 38.45, expo=0.85, con=1.15)        # wide, orange ring
    tr(beat(17), 10.4)
    tr(beat(18), 34.25)
    tr(beat(19), 40.6)        # "DOOM" (VO1) -> face in the ring
    tr(beat(20), 34.6)        # purple hood
    tr(beat(21), 33.8)
    tr(beat(22), 35.3)
    tr(beat(23), 41.2)        # mask close-up
    tr(beat(24), 31.6)
    tr(beat(25), 38.3)
    tr(beat(26), 39.45)       # wide Doom (+0.15 s tail) ends before the trailer's white flash at 40.27
else:    # YT order: I AM NOT THE STORM -> UPON THAT DARK HORIZON -> DOOM IS THE HORIZON ITSELF -> (loop montage) -> WRATH OF DOOM
    tr(beat(16), 38.45, expo=0.85, con=1.15)
    tr(beat(17), 10.4)                                   # "I am not the"
    tr(beat(18), 19.55)                                  # STORM - the trailer's own shot for the line
    tr(beat(19), 34.25)
    tr(beat(20), 20.81)                                  # "upon that"
    tr(beat(21), 22.06)                                  # DARK HORIZON
    tr(beat(22), 34.6)
    tr(beat(23), 31.6)
    tr(beat(24), 33.8)
    tr(beat(25), 40.6)                                   # DOOM (is the horizon itself)
    tr(beat(26), 35.3)
    tr(beat(27), 41.2)
    tr(beat(28), 38.3)
    tr(beat(29), 10.1)
    tr(beat(30), 39.45)
    rv(beat(31), 21.0)
    tr(beat(32), 35.5)
    tr(beat(33), 38.9)
    tr(beat(34), 41.0)
    tr(beat(35), 33.0, expo=0.8, con=1.18)
    tr(beat(37), 31.0)
    tr(beat(39), 10.6)
    tr(beat(41), 41.5)
tr(beat(27 + SH), 34.0)
tr(beat(28 + SH), 37.6)
tr(beat(29 + SH), 38.05)
tr(beat(30 + SH), 41.6)
rv(beat(31 + SH), 18.8)        # "DOOM" (VO2) lands on the cut to the mask
tr(beat(32 + SH), 39.0)        # extra close-up cuts before the dissolve (ChatGPT v8 review)
sh(21.117 + DT, RV, 44.0, cover=[0.62, 0.722], whipl=True)    # ref: final whip pan (from the left) into a distinct image -> Doomsday poster
END_PIC = round(22.467 + DT, 3)       # ref: hard cut at 22.467 (we cut to the MCOC card)
END = round(23.6 + DT, 3)
for s_ in S[1:]:
    if not s_.get('whipl'): s_['at'] = round(s_['at'] - 0.12, 3)   # cuts land just ahead of the beat
for i, s in enumerate(S):
    s['dur'] = round((S[i + 1]['at'] if i + 1 < len(S) else END_PIC) - s['at'], 3)

# VO from the separated trailer voice stem: (src_in, src_out, out_at)
VO = [(25.05, 29.05, beat(25 if YT else 19) - (25.45 - 25.05)),       # "Doom is the horizon itself." DOOM on beat 19
      (38.45, 43.10, beat(31 + SH) - (42.02 - 38.45))]
if YT: VO.append((18.3, 22.95, beat(18) - (19.55 - 18.3)))          # "I am not the storm upon that dark horizon." STORM on beat 29       # "Prepare for the wrath of Doom." DOOM on beat 31
def m(i, src_t): return round(VO[i][2] + (src_t - VO[i][0]), 3)
SUBS = [  # lockups: lines of [word, t, size]; DOOM gets its own huge line
    dict(lines=[[["DOOM", m(0, 25.45), 190]], [["IS THE", m(0, 26.46), 64], ["HORIZON", m(0, 27.54), 64], ["ITSELF", m(0, 28.24), 64]]], end=m(0, 29.0)),
    dict(lines=[[["PREPARE", m(1, 38.62), 64], ["FOR THE", m(1, 39.70), 64]], [["WRATH", m(1, 40.44), 96], ["OF", m(1, 41.28), 64]], [["DOOM", m(1, 42.02), 190]]], end=m(1, 43.0)),
]
if YT: SUBS[1:1] = [
    dict(lines=[[["I AM NOT", m(2, 18.35), 64], ["THE", m(2, 19.2), 64]], [["STORM", m(2, 19.55), 190]]], end=m(2, 20.0)),
    dict(lines=[[["UPON", m(2, 20.05), 64], ["THAT", m(2, 20.65), 64]], [["DARK", m(2, 21.45), 96]], [["HORIZON", m(2, 21.75), 96]]], end=m(2, 22.9)),
]
SONG = '/mnt/project-files/clipjobs/music/lights_camera_action_reel.m4a'
if YT:   # splice: play to beat 26, jump back to beat 18, LOOPS times (8 ms crossfades at the joins)
    import numpy as np, subprocess
    SR = 48000
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', SONG, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2)
    j0, j1, xf = int(BT[18] * SR), int(BT[26] * SR), int(0.008 * SR)
    out = a[:j1]
    for _ in range(LOOPS + 1):
        nxt = a[j0:j1] if _ < LOOPS else a[j1:]
        r = np.linspace(0, 1, xf)[:, None]
        seam = out[-xf:] * (1 - r) + nxt[:xf] * r
        out = np.concatenate([out[:-xf], seam, nxt[xf:]])
    SONG = '/mnt/project-files/clipjobs/mcoc/lca/song_yt.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', SONG], input=out.astype(np.float32).tobytes(), check=True)
plan = dict(fps=FPS, W=1080, H=1920, end_pic=END_PIC, end=END, cards=CARDS, shots=S, vo=VO, subs=SUBS,
            sfx=[['whoosh/whoosh_1_0.wav', 2.35, 0.30], ['whoosh/whoosh_2_0.wav', 4.93, 0.30], ['pop/shutter_1_0.wav', 8.58, 0.55],
                 ['boom/subdrop_1_0.wav', END_PIC, 0.35]],
            beats=[beat(k) for k in range(37)],
            song=SONG, dir='shots_yt' if YT else 'shots', mix='mix_yt.wav' if YT else 'mix.wav',
            alts=[dict(id='cA2', card='cA', src=TOP5, t=5.3, dur=1.3, crop=[640, 1247], at=1.27),
                  dict(id='cB2', card='cB', src=RV, t=1.0, dur=1.3, crop=[652, 1268], at=3.7),
                  dict(id='cC2', card='cC', src=RV, t=44.0, dur=0.65, at=5.72),
                  dict(id='cC3', card='cC', src=TR, t=41.2, dur=0.75, cover=COVER, at=6.32)],
            fx=[dict(k=k, at=round(a + (DT if a >= 16.9 else 0), 3), d=d) for k, a, d in [
                ('pop', 9.917, 12), ('tear', 15.2, 2), ('pop', 17.0, 3), ('burn', 18.25, 8), ('sil', 20.05, 10), ('flick', 20.22, 11), ('tear', 21.05, 3)]],
            green=dict(src=RV, t=21.3, dur=0.45, cover=[0.665, 0.745], nogold=True),
            t=dict(streak=6.95, lights=7.53, push=8.05, green=8.51, green_end=8.80, cam=8.78, clap=8.94, focus=9.25, action=9.59, dissolve=99, wordmark=12.583))
json.dump(plan, open('/mnt/project-files/clipjobs/mcoc/lca/' + ('plan_yt.json' if YT else 'plan.json'), 'w'), indent=1)
print(len(S), 'montage shots; VO at', [round(v[2], 2) for v in VO])
