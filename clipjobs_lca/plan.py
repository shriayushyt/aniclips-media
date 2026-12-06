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
    dict(id='cA', src=TOP5, t=3.0, dur=2.7, crop=[640, 1247], era='ERA I', name='INFAMOUS IRON MAN', at=0.0, end=2.45),
    dict(id='cB', src=MEME3, t=0.0, dur=2.6, crop=[656, 1263], era='ERA II', name='THE 7-STAR ERA', at=2.45, end=4.85),
    dict(id='cC', src=RV, t=17.1, dur=2.4, crop=None, cover=[0.665, 0.745], era='ERA III', name='DOOMSDAY', at=4.85, end=7.0),
]
# --- montage (full-frame 9:16). (song_at, src, src_t, opts)
S = []
def sh(at, src, t, **o): S.append(dict(at=at, src=src, t=t, **o))
tr = lambda at, t, **o: sh(at, TR, t, cover=COVER, **o)
rv = lambda at, t, **o: sh(at, RV, t, cover=[0.665, 0.745], **o)
win = lambda at, src, t, crop, **o: sh(at, src, t, crop=crop, win=True, **o)
tr(9.25, 38.56, con=1.12)  # Doom fades into the viewfinder before ACTION (ref: subject already there)            # ACTION: Doom stands in the ring
tr(beat(16), 38.45, expo=0.85, con=1.15)        # wide, orange ring
tr(beat(17), 33.0, expo=0.8, con=1.18)        # Doom with the champions
win(beat(18), TOP5, 3.2, [640, 1247], expo=1.15, con=1.1)   # Infamous Iron Man (16:9 window, no zoom)
tr(beat(19), 40.6)        # "DOOM" (VO1) -> face in the ring
tr(beat(20), 34.6)        # purple hood
tr(beat(21), 33.6)
tr(beat(22), 37.3)        # energy orb
win(beat(23), TOP5, 6.0, [640, 1247], expo=1.2, con=1.1)   # Zero-point barrage
tr(beat(24), 35.2)        # purple close
tr(beat(25), 38.3)        # PREPARE (VO2): rising
tr(beat(26), 39.62)       # wide Doom; ends before the trailer's white flash at 40.27
if YT:   # loop section: "I am not the storm upon that dark horizon" + Doom windows
    tr(beat(27), 10.1)                                   # glowing hood
    tr(beat(29), 19.55)                                  # STORM (VO0) - the trailer's own shot for the line
    tr(beat(31), 31.6)
    tr(beat(33), 22.06)                                  # DARK HORIZON
    win(beat(35), RV, 13.6, [655, 1265])
    tr(beat(37), 41.15)                                 # Doom close-up, eyes
    win(beat(39), RV, 1.0, [652, 1268])
    win(beat(41), RV, 41.5, [60, 1260])
tr(beat(27 + SH), 34.0)
tr(beat(28 + SH), 35.8)
tr(beat(29 + SH), 36.8, expo=0.85)
rv(beat(30 + SH), 18.8)        # "DOOM" (VO2) -> mask
tr(beat(32 + SH), 41.4)        # extra close-up cuts before the dissolve (ChatGPT v8 review)
rv(beat(33 + SH), 20.2)
END_PIC = round(22.05 + DT, 3)
END = round(23.6 + DT, 3)
for s_ in S[1:]: s_['at'] = round(s_['at'] - 0.12, 3)   # cuts land just ahead of the beat
for i, s in enumerate(S):
    s['dur'] = round((S[i + 1]['at'] if i + 1 < len(S) else END_PIC) - s['at'], 3)

# VO from the separated trailer voice stem: (src_in, src_out, out_at)
VO = [(25.05, 29.05, beat(19) - (25.45 - 25.05)),       # "Doom is the horizon itself." DOOM on beat 19
      (38.45, 43.10, beat(31 + SH) - (42.02 - 38.45))]
if YT: VO.append((18.3, 22.95, beat(29) - (19.55 - 18.3)))          # "I am not the storm upon that dark horizon." STORM on beat 29       # "Prepare for the wrath of Doom." DOOM on beat 31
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
            sfx=[['whoosh/whoosh_1_0.wav', 2.30, 0.30], ['whoosh/whoosh_2_0.wav', 4.70, 0.30], ['pop/shutter_1_0.wav', 8.58, 0.55],
                 ['boom/subdrop_1_0.wav', END_PIC, 0.35]],
            beats=[beat(k) for k in range(37)],
            song=SONG, dir='shots_yt' if YT else 'shots', mix='mix_yt.wav' if YT else 'mix.wav',
            green=dict(src=RV, t=21.3, dur=0.45, cover=[0.665, 0.745], nogold=True),
            t=dict(streak=7.0, lights=7.69, push=8.05, green=8.51, green_end=8.80, cam=8.78, clap=8.94, focus=9.25, action=9.59, dissolve=round(21.1 + DT, 3)))
json.dump(plan, open('/mnt/project-files/clipjobs/mcoc/lca/' + ('plan_yt.json' if YT else 'plan.json'), 'w'), indent=1)
print(len(S), 'montage shots; VO at', [round(v[2], 2) for v in VO])
