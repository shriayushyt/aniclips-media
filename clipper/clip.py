#!/usr/bin/env python3
"""AniClips clipping desk: long video/podcast -> viral 9:16 Shorts.

  python3 clip.py fetch <url|file> <work>            # yt-dlp / copy -> work/source.mp4
  python3 clip.py transcribe <work> [--model small] [--lang en]
        -> work/words.json + work/transcript.txt (timestamped sentences to pick clips from)
  python3 clip.py render <work> <clips.json> [--fps 30|60] [--music bed.mp3] [--only 2]
        -> work/out/clipNN.mp4

clips.json = [{"id":1, "segments":[[s,e],...],   # concatenated; put the payoff line first as a cold-open hook
               "hook":"HE LOST *$2M* IN ONE DAY",  # top text, first ~3 s, *word* = accent
               "keywords":["million","never"],     # caption words that get accent colour + boom
               "layout":"auto|face|fit", "zoom":true, "jumpcut":true}]
"""
import sys, os, json, re, subprocess, math, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
W, H = 1080, 1920
YELLOW, RED, WHITE = "&H0000E5FF&", "&H003030FF&", "&H00FFFFFF&"   # ASS BGR


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out); s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(n) / float(d), float(j["format"]["duration"])


# ---------------------------------------------------------------- fetch
def fetch(src, work):
    os.makedirs(work, exist_ok=True); dst = os.path.join(work, "source.mp4")
    if os.path.exists(src):
        shutil.copy(src, dst)
    else:
        sh(["yt-dlp", "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
            "-o", dst, "--no-playlist", src])
    print(dst, probe(dst))


# ---------------------------------------------------------------- transcribe
def transcribe(work, model="small", lang=None):
    """offline whisper.cpp (no HuggingFace needed). model: small (multilingual) | base.en"""
    from pywhispercpp.model import Model
    src = os.path.join(work, "source.mp4"); wav = os.path.join(work, "audio16k.wav")
    sh(["ffmpeg", "-y", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", wav])
    m = Model(os.path.join(HERE, "models", f"ggml-{model}.bin"), n_threads=os.cpu_count(), print_progress=False,
              print_realtime=False)
    kw = dict(token_timestamps=True, max_len=1, split_on_word=True)
    if lang: kw["language"] = lang
    segs = m.transcribe(wav, **kw)
    words = [{"text": s.text.strip(), "start": s.t0 / 100, "end": s.t1 / 100} for s in segs if s.text.strip()]
    json.dump({"words": words, "lang": lang}, open(os.path.join(work, "raw_words.json"), "w"), ensure_ascii=False)
    import_words(work, os.path.join(work, "raw_words.json"))


def import_words(work, path):
    """ElevenLabs Scribe words.json or Colab whisper words.json -> work/words.json + transcript.txt"""
    j = json.load(open(path)); ws = j.get("words", j)
    words = [{"w": w.get("text", w.get("w", "")).strip(), "s": w.get("start", w.get("s")), "e": w.get("end", w.get("e"))}
             for w in ws if w.get("type", "word") == "word"]
    json.dump({"lang": j.get("language_code", j.get("lang")), "words": words}, open(os.path.join(work, "words.json"), "w"), ensure_ascii=False)
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!]\W*$", w["w"]):
            lines.append(f"[{cur[0]['s']:8.2f}-{cur[-1]['e']:8.2f}] " + " ".join(x["w"] for x in cur)); cur = []
    if cur: lines.append(f"[{cur[0]['s']:8.2f}-{cur[-1]['e']:8.2f}] " + " ".join(x["w"] for x in cur))
    open(os.path.join(work, "transcript.txt"), "w").write("\n".join(lines)); print(len(words), "words")


# ---------------------------------------------------------------- clip timeline
def build_timeline(words, segments, jumpcut=True, max_gap=0.45, keep_gap=0.12):
    """-> list of source intervals to keep, and words remapped to output time."""
    keep, outw, t_out = [], [], 0.0
    for s, e in segments:
        ws = [w for w in words if w["s"] >= s - 0.05 and w["e"] <= e + 0.05]
        if not ws:
            keep.append((s, e)); t_out += e - s; continue
        ivs = []; a = max(s, ws[0]["s"] - 0.08); b = ws[0]["e"]
        for w in ws[1:]:
            if jumpcut and w["s"] - b > max_gap:
                ivs.append((a, b + keep_gap / 2)); a = w["s"] - keep_gap / 2
            b = w["e"]
        ivs.append((a, min(e, b + 0.25)))
        for a, b in ivs:
            for w in ws:
                if w["s"] >= a - 1e-3 and w["e"] <= b + 1e-3:
                    outw.append({"w": w["w"], "s": t_out + w["s"] - a, "e": t_out + w["e"] - a})
            keep.append((a, b)); t_out += b - a
    return keep, outw, t_out


# ---------------------------------------------------------------- face tracking / reframe
def face_track(src, keep, fps_src):
    import cv2
    det = cv2.FaceDetectorYN.create(os.path.join(HERE, "models", "yunet.onnx"), "", (320, 320), 0.6)
    cap = cv2.VideoCapture(src); sw = cap.get(3); shh = cap.get(4)
    sc = 640 / sw; det.setInputSize((640, int(shh * sc)))
    samples = []   # (t_src, cx_norm or None, n_faces)
    for a, b in keep:
        t = a
        while t < b:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
            if not ok: break
            _, f = det.detect(cv2.resize(fr, (640, int(shh * sc))))
            if f is not None and len(f):
                big = max(f, key=lambda r: r[2] * r[3])
                samples.append((t, (big[0] + big[2] / 2) / 640, len(f), big[3] / (shh * sc)))
            else:
                samples.append((t, None, 0, 0))
            t += 0.25
    return samples


def cx_at(samples, t, last):
    best = None
    for s in samples:
        if s[1] is None: continue
        if best is None or abs(s[0] - t) < abs(best[0] - t): best = s
    return best[1] if best and abs(best[0] - t) < 1.0 else last


def render_video(src, keep, outw, kw, opts, tmp_video):
    import cv2
    sw, shh, fps_src, _ = probe(src); fps = opts["fps"]
    vertical = shh > sw
    layout = opts.get("layout", "auto")
    samples = [] if vertical else face_track(src, keep, fps_src)
    faces = [s for s in samples if s[1] is not None]
    if layout == "auto":
        multi = sum(1 for s in faces if s[2] >= 2) > 0.5 * max(1, len(samples))
        layout = "fit" if (not vertical and (len(faces) < 0.35 * max(1, len(samples)) or multi)) else "face"
    print("  layout:", layout, "faces", len(faces), "/", len(samples))
    # punch-in zoom changes on sentence-ish boundaries (every ~3-5 s) for pacing
    zooms = []
    if opts.get("zoom", True):
        t, z = 0.0, 1.0; total = sum(b - a for a, b in keep)
        bounds = [w["e"] for i, w in enumerate(outw) if re.search(r"[.?!,]$", w["w"])]
        nxt = 3.0
        for bb in bounds:
            if bb >= nxt:
                z = 1.0 if z > 1.0 else 1.14; zooms.append((bb, z)); nxt = bb + 3.0
    def zoom_at(t):
        z = 1.0
        for tt, zz in zooms:
            if t >= tt: z = zz
        return z
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", tmp_video], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture(src); cam = None; t_out = 0.0
    cropw = shh * 9 / 16
    for a, b in keep:
        n = int(round((b - a) * fps))
        for i in range(n):
            ts = a + i / fps
            cap.set(cv2.CAP_PROP_POS_MSEC, ts * 1000) if i == 0 else None
            # read frames until we reach ts (source fps may differ)
            while True:
                pos = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
                ok, fr = cap.read()
                if not ok or pos >= ts - 0.5 / fps_src: break
            if not ok: break
            z = zoom_at(t_out)
            if vertical:
                img = cv2.resize(fr, (W, H), interpolation=cv2.INTER_LANCZOS4)
            elif layout == "face":
                target = cx_at(samples, ts, cam if cam is not None else 0.5) * sw
                if cam is None: cam = target / sw
                # dead-zone + easing camera: no jitter, smooth pans
                c = cam * sw
                if abs(target - c) > cropw * 0.12: c += (target - c) * 0.12
                cam = c / sw
                cw = cropw / z; ch = shh / z
                x0 = int(np.clip(c - cw / 2, 0, sw - cw)); y0 = int((shh - ch) * 0.35)
                img = cv2.resize(fr[y0:y0 + int(ch), x0:x0 + int(cw)], (W, H), interpolation=cv2.INTER_LANCZOS4)
            else:  # fit: blurred fill + sharp full frame, slightly zoomed for presence
                bg = cv2.resize(fr, (int(H * sw / shh), H))[:, :]
                bx = (bg.shape[1] - W) // 2; bg = bg[:, bx:bx + W]
                bg = cv2.GaussianBlur(cv2.resize(bg, (W // 8, H // 8)), (0, 0), 3)
                bg = (cv2.resize(bg, (W, H)) * 0.45).astype(np.uint8)
                fw = int(W * 1.18 * z); fh = int(fw * shh / sw)
                fg = cv2.resize(fr, (fw, fh), interpolation=cv2.INTER_LANCZOS4)
                cx = (fw - W) // 2; fg = fg[:, cx:cx + W]
                y = (H - fh) // 2 - 60; img = bg; img[y:y + fh] = fg
            enc.stdin.write(img.tobytes()); t_out += 1 / fps
    enc.stdin.close(); enc.wait()


# ---------------------------------------------------------------- captions (ASS)
def ass_time(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def is_indic(text):
    return any("ऀ" <= ch <= "৿" for ch in text)


def make_ass(outw, kw, hook, dur, path, cap_y=0.70):
    font = "Anton"
    if is_indic(" ".join(w["w"] for w in outw)):
        font = "Noto Sans Bengali" if any("ঀ" <= c <= "৿" for w in outw for c in w["w"]) else "Noto Sans Devanagari"
    kws = {k.lower() for k in kw}
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,1,7,4,5,60,60,0,1
Style: Hook,{font if font != 'Anton' else 'Anton'},92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,3,22,0,8,70,70,230,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    # chunk words: 1-3 words, break on punctuation / pause / length
    chunks, cur = [], []
    for i, w in enumerate(outw):
        cur.append(w)
        nxt = outw[i + 1] if i + 1 < len(outw) else None
        txt = " ".join(x["w"] for x in cur)
        if (nxt is None or len(cur) >= 3 or len(txt) > 14 or re.search(r"[.?!,]$", w["w"])
                or (nxt and nxt["s"] - w["e"] > 0.3)):
            chunks.append(cur); cur = []
    boom_t = []
    for ch in chunks:
        cs, ce = ch[0]["s"], ch[-1]["e"]
        for j, w in enumerate(ch):
            ws = w["s"]; we = ch[j + 1]["s"] if j + 1 < len(ch) else max(ce, ws + 0.25)
            parts = []
            for k, x in enumerate(ch):
                clean = re.sub(r"[^\w$%'ऀ-৿]", "", x["w"].lower())
                word = x["w"].upper() if font == "Anton" else x["w"]
                word = re.sub(r"[.,]$", "", word)
                key = clean in kws
                if k == j:
                    col = RED if key else YELLOW
                    parts.append(f"{{\\c{col}\\fscx112\\fscy112}}{word}{{\\c{WHITE}\\fscx100\\fscy100}}")
                elif k < j or True:
                    parts.append(f"{{\\c{RED if key else WHITE}}}{word}{{\\c{WHITE}}}")
                if k == j and key: boom_t.append(ws)
            pop = "{\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)}" if j == 0 else ""
            ev.append(f"Dialogue: 1,{ass_time(ws)},{ass_time(we)},Cap,,0,0,0,,{{\\an5\\pos({W//2},{int(H*cap_y)})}}{pop}" + " ".join(parts))
    if hook:
        h = hook.upper() if font == "Anton" else hook
        h = re.sub(r"\*(.+?)\*", lambda m: f"{{\\c{RED}}}{m.group(1)}{{\\c&H000000&}}", h)
        ev.append(f"Dialogue: 2,{ass_time(0)},{ass_time(min(3.2, dur))},Hook,,0,0,0,,"
                  f"{{\\c&H000000&\\3c&HFFFFFF&\\fscx70\\fscy70\\t(0,120,\\fscx104\\fscy104)\\t(120,200,\\fscx100\\fscy100)\\fad(0,150)}}{h}")
    open(path, "w").write(hdr + "\n".join(ev) + "\n")
    return [c[0]["s"] for c in chunks], boom_t


# ---------------------------------------------------------------- sfx bed
def sfx_bed(dur, chunk_t, boom_t, path, sr=48000):
    rng = np.random.default_rng(3); buf = np.zeros(int((dur + 1) * sr), np.float32)
    def add(x, t, g):
        i = int(t * sr); j = min(len(buf), i + len(x));
        if i < len(buf) and i >= 0: buf[i:j] += x[:j - i] * g
    n = int(0.35 * sr); tt = np.arange(n) / sr
    noise = rng.standard_normal(n).astype(np.float32)
    sw = np.convolve(noise, np.ones(6) / 6, "same") * (tt / 0.35) ** 2 * np.exp(-((tt / 0.35) - 0.8) ** 2 * 18)
    m = int(0.9 * sr); tb = np.arange(m) / sr
    boom = np.sin(2 * np.pi * (48 + 60 * np.exp(-tb * 18)) * tb) * np.exp(-tb * 5)
    k = int(0.05 * sr); tk = np.arange(k) / sr
    pop = np.sin(2 * np.pi * 900 * (1 + np.exp(-tk * 90)) * tk) * np.exp(-tk * 70)
    add(sw, 0.0, 0.5)
    for t in chunk_t[1:]: add(pop, t, 0.06)
    for t in boom_t: add(boom, t, 0.35)
    pcm = (np.clip(buf[:int(dur * sr)], -1, 1) * 32767).astype(np.int16)
    sh(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-", path], input=pcm.tobytes())


# ---------------------------------------------------------------- render
def render(work, clips_path, fps=30, music=None, only=None):
    src = os.path.join(work, "source.mp4"); words = json.load(open(os.path.join(work, "words.json")))["words"]
    clips = json.load(open(clips_path)); od = os.path.join(work, "out"); os.makedirs(od, exist_ok=True)
    for c in clips:
        if only and c["id"] not in only: continue
        cid = f"clip{c['id']:02d}"; print("==", cid, c.get("hook", ""))
        keep, outw, dur = build_timeline(words, c["segments"], c.get("jumpcut", True))
        tv, ta, tsfx, tass = (os.path.join(od, f"{cid}.{x}") for x in ("v.mp4", "a.wav", "sfx.wav", "ass"))
        render_video(src, keep, outw, c.get("keywords", []), {"fps": fps, "layout": c.get("layout", "auto"),
                                                               "zoom": c.get("zoom", True)}, tv)
        sel = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in keep)
        sh(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", f"aselect='{sel}',asetpts=N/SR/TB,"
            "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,afade=t=in:d=0.03",
            "-ar", "48000", "-ac", "2", ta])
        chunk_t, boom_t = make_ass(outw, c.get("keywords", []), c.get("hook"), dur, tass, c.get("caption_y", 0.70))
        sfx_bed(dur, chunk_t, boom_t, tsfx)
        inputs = ["-i", tv, "-i", ta, "-i", tsfx]; mix = "[1:a][2:a]amix=inputs=2:normalize=0[vo];"
        if music:  # music bed ducked under the voice
            inputs += ["-stream_loop", "-1", "-i", music]
            mix = ("[1:a]asplit=2[v1][v2];[3:a]volume=0.14,afade=t=out:st=%f:d=1.2[m];"
                   "[m][v2]sidechaincompress=threshold=0.03:ratio=8:release=300[md];"
                   "[v1][2:a][md]amix=inputs=3:normalize=0[vo];" % max(0, dur - 1.2))
        out = os.path.join(od, f"{cid}.mp4")
        filt = mix + f"[vo]loudnorm=I=-14:TP=-1.2:LRA=9[a];[0:v]ass={tass}:fontsdir={FONT_DIR}[v]"
        sh(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", filt, "-map", "[v]", "-map", "[a]",
            "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
        for f in (tv, ta, tsfx): os.remove(f)
        print("  ->", out, f"{dur:.1f}s")


if __name__ == "__main__":
    a = sys.argv[1:]
    def opt(k, d=None):
        return a[a.index(k) + 1] if k in a else d
    if a[0] == "fetch": fetch(a[1], a[2])
    elif a[0] == "import": import_words(a[1], a[2])
    elif a[0] == "transcribe": transcribe(a[1], opt("--model", "small"), opt("--lang"))
    elif a[0] == "render":
        only = [int(x) for x in opt("--only").split(",")] if opt("--only") else None
        render(a[1], a[2], int(opt("--fps", 30)), opt("--music"), only)
