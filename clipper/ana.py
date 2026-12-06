#!/usr/bin/env python3
"""Measure edit style of a reel: cuts, beat sync, camera motion, layout, color, audio.
usage: ana.py out.json file1.mp4 [file2.mp4 ...]"""
import sys, json, subprocess, os, numpy as np, cv2

def frames(path, w=144):
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    W = cap.get(cv2.CAP_PROP_FRAME_WIDTH); H = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    out = []
    while True:
        ok, f = cap.read()
        if not ok: break
        h = int(w * f.shape[0] / f.shape[1])
        out.append(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA))
    return np.array(out), fps, int(W), int(H)

def audio(path):
    try:
        import librosa
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "22050", "-f", "f32le", "-"], capture_output=True).stdout
        y = np.frombuffer(raw, np.float32)
        if len(y) < 22050: return None
        oenv = librosa.onset.onset_strength(y=y, sr=22050)
        tempo, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=22050)
        on = librosa.onset.onset_detect(onset_envelope=oenv, sr=22050, units="time")
        bt = librosa.frames_to_time(beats, sr=22050)
        rms = librosa.feature.rms(y=y)[0]
        return dict(tempo=float(np.atleast_1d(tempo)[0]), beats=bt.tolist(), onsets=on.tolist(),
                    rms_db_p10=float(20*np.log10(np.percentile(rms, 10)+1e-6)), rms_db_p90=float(20*np.log10(np.percentile(rms, 90)+1e-6)))
    except Exception as e:
        return None

def lufs(path):
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    try:
        s = r[r.rindex("Summary"):]
        I = float(s.split("I:")[1].split("LUFS")[0]); LRA = float(s.split("LRA:")[1].split("LU")[0])
        return I, LRA
    except Exception: return None, None

def analyse(path):
    F, fps, W, H = frames(path)
    n = len(F); dur = n / fps
    g = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in F]).astype(np.float32)
    hsv = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2HSV) for f in F])
    # cut detection: mean abs diff + hist distance, adaptive
    d = np.r_[0, np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))]
    hd = [0.0]
    for i in range(1, n):
        h1 = cv2.calcHist([hsv[i-1]], [0, 1], None, [16, 8], [0, 180, 0, 256]); h2 = cv2.calcHist([hsv[i]], [0, 1], None, [16, 8], [0, 180, 0, 256])
        hd.append(cv2.compareHist(cv2.normalize(h1, h1), cv2.normalize(h2, h2), cv2.HISTCMP_BHATTACHARYYA))
    hd = np.array(hd)
    med = np.median(d) + 1e-3
    score = d / med
    cuts = []
    for i in range(1, n):
        loc = d[max(0, i-6):i+7]
        if (score[i] > 4 and d[i] >= loc.max() and d[i] > 12) or (hd[i] > 0.45 and d[i] > 10 and d[i] >= loc.max()):
            if not cuts or i - cuts[-1] > 2: cuts.append(i)
    ct = np.array(cuts) / fps
    shots = np.diff(np.r_[0, ct, dur])
    # flashes (very bright / dark frames)
    lum = g.mean(axis=(1, 2))
    flashes = int(np.sum((lum[1:] - lum[:-1]) > 60))
    # layout: rows that are flat (letterbox or blurred bars) -> active picture band
    rowvar = np.median(np.array([np.abs(np.diff(x, axis=1)).mean(axis=1) for x in g[::max(1, n//40)]]), axis=0)
    act = rowvar > 2.0
    band = float(act.mean())
    # camera motion via optical flow on sampled consecutive frames (skip cuts)
    cutset = set(cuts); zooms = []; mags = []; rots = []; shake = []
    step = max(1, int(round(fps / 12)))
    for i in range(1, n, step):
        if i in cutset or i+1 in cutset: continue
        fl = cv2.calcOpticalFlowFarneback(g[i-1].astype(np.uint8), g[i].astype(np.uint8), None, 0.5, 3, 15, 3, 5, 1.2, 0)
        hh, ww = fl.shape[:2]; yy, xx = np.mgrid[0:hh, 0:ww]
        cx, cy = xx - ww/2, yy - hh/2; r2 = (cx**2 + cy**2) + 1e-3
        div = ((fl[..., 0]*cx + fl[..., 1]*cy) / r2).mean()  # zoom rate per frame
        rot = ((fl[..., 1]*cx - fl[..., 0]*cy) / r2).mean()
        mags.append(float(np.hypot(fl[..., 0], fl[..., 1]).mean())); zooms.append(float(div)); rots.append(float(rot))
        shake.append((float(fl[..., 0].mean()), float(fl[..., 1].mean())))
    zooms = np.array(zooms) * fps / step * step  # per second approx (flow is per frame-pair)
    sh = np.array(shake) if shake else np.zeros((1, 2))
    a = audio(path); I, LRA = lufs(path)
    sync = None
    if a and len(ct):
        on = np.array(a["onsets"]); bt = np.array(a["beats"])
        near = lambda arr, tol: float(np.mean([np.min(np.abs(arr - c)) < tol for c in ct])) if len(arr) else None
        sync = dict(cut_on_onset_50ms=near(on, 0.05), cut_on_beat_60ms=near(bt, 0.06))
    sat = hsv[..., 1].mean() / 255; con = g.std(axis=(1, 2)).mean() / 255
    return dict(file=os.path.basename(path), W=W, H=H, fps=round(fps, 2), dur=round(dur, 2), cuts=len(cuts),
                cuts_per_s=round(len(cuts)/dur, 2), shot_med=round(float(np.median(shots)), 2), shot_mean=round(float(shots.mean()), 2),
                shot_p10=round(float(np.percentile(shots, 10)), 2), shot_p90=round(float(np.percentile(shots, 90)), 2),
                cuts_first3s=int(np.sum(ct < 3)), first_cut=round(float(ct[0]), 2) if len(ct) else None,
                flashes=flashes, active_rows=round(band, 2),
                motion_mean=round(float(np.mean(mags)), 3) if mags else 0,
                zoom_abs_mean=round(float(np.mean(np.abs(zooms))), 4) if len(zooms) else 0,
                zoom_frac_moving=round(float(np.mean(np.abs(zooms) > 0.01)), 2) if len(zooms) else 0,
                rot_abs_mean=round(float(np.mean(np.abs(rots))), 4) if rots else 0,
                shake_std=round(float(sh.std(axis=0).mean()), 3),
                sat=round(float(sat), 3), contrast=round(float(con), 3), bright=round(float(lum.mean()/255), 3),
                lufs=I, lra=LRA, tempo=a and round(a["tempo"], 1), rms_p10=a and round(a["rms_db_p10"], 1), rms_p90=a and round(a["rms_db_p90"], 1),
                sync=sync, cut_times=[round(float(x), 2) for x in ct])

if __name__ == "__main__":
    out = sys.argv[1]; res = []
    if os.path.exists(out): res = json.load(open(out))
    done = {r["file"] for r in res}
    for p in sys.argv[2:]:
        if os.path.basename(p) in done: continue
        try:
            r = analyse(p); res.append(r); print(r["file"], r["dur"], r["cuts_per_s"], r["shot_med"], r["sync"], flush=True)
        except Exception as e:
            print("ERR", p, e, flush=True)
        json.dump(res, open(out, "w"), indent=1)
