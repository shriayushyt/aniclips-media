"""Beat-synced pro vertical movie edit (v2): vertical sources fill the 9:16 canvas, 16:9 sources go in a window.
usage: python3 beatedit2.py spec.json out.mp4 [--preview] [--from S --to E]
spec keys:
  song, song_start, cuts [t0=0, t1, ...] (output seconds, len = shots+1), pulses [output beat times], fps, W, H,
  title (top line), end_title, end_sub, accent,
  shots: [{src, t, speed, ramp: slowmo|fast|rev?, fit: fill|window, crop_bottom, x, zoom, win,
           fx: flash|whip|glitch|zoomblur|punch|none (transition INTO this shot), punch: [output-local secs],
           text, text_style: slam|echo|duo|stamp, text_y}]
  dialog: [{src, t, dur, at, gain, cap}]   (cap = caption text, shown word-by-word)
  sfx_extra: [{kind, at, gain}]
"""
import json, os, sys, subprocess, math, random, glob, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.join(HERE, "fonts")
rng = random.Random(11)
cv2.setNumThreads(4)


def sh(cmd): subprocess.run(cmd, check=True)


_fc = {}
def font(name, size):
    k = (name, size)
    if k not in _fc:
        fn, _, var = name.partition(":")
        f = ImageFont.truetype(os.path.join(FONTS, fn), size)
        if var: f.set_variation_by_name(var)
        _fc[k] = f
    return _fc[k]


_sc = {}
def text_sprite(txt, fname, size, col=(255, 255, 255), glow=0, glow_col=None, stroke=0, track=0, shadow=0, hollow=0):
    key = (txt, fname, size, col, glow, glow_col, stroke, track, shadow, hollow)
    if key in _sc: return _sc[key]
    f = font(fname, size); pad = 30 + glow * 3 + shadow * 2
    w = int(sum(f.getlength(ch) + track for ch in txt)) + pad * 2; h = int(size * 1.4) + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    def draw_txt(d, fill, sw=0, sf=None, off=(0, 0)):
        x = pad + off[0]
        for ch in txt:
            d.text((x, pad + off[1]), ch, font=f, fill=fill, stroke_width=sw, stroke_fill=sf); x += f.getlength(ch) + track
    if shadow:
        sd = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw_txt(ImageDraw.Draw(sd), (0, 0, 0, 200), stroke, (0, 0, 0, 200), (0, shadow // 2))
        im = Image.alpha_composite(im, sd.filter(ImageFilter.GaussianBlur(shadow)))
    if glow:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw_txt(ImageDraw.Draw(g), (glow_col or col) + (255,))
        g = g.filter(ImageFilter.GaussianBlur(glow)); im = Image.alpha_composite(im, g); im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(glow * 2)))
    top = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if hollow:
        draw_txt(ImageDraw.Draw(top), col + (255,), hollow, col + (255,))
        inner = Image.new("L", im.size, 0); x = pad; di = ImageDraw.Draw(inner)
        for ch in txt: di.text((x, pad), ch, font=f, fill=255); x += f.getlength(ch) + track
        inner = inner.filter(ImageFilter.MinFilter(3)) if hollow > 2 else inner
        ta = np.asarray(top).copy(); ta[..., 3] = (ta[..., 3].astype(np.int32) * (255 - np.asarray(inner).astype(np.int32)) // 255).astype(np.uint8)
        top = Image.fromarray(ta); im = Image.new("RGBA", im.size, (0, 0, 0, 0)) if not shadow else im
    else:
        draw_txt(ImageDraw.Draw(top), col + (255,), stroke, (0, 0, 0, 255))
    im = Image.alpha_composite(im, top)
    a = np.asarray(im).astype(np.float32) / 255
    ys, xs = np.where(a[..., 3] > 0.01)
    if len(xs): a = np.ascontiguousarray(a[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3])
    a[..., :3] *= a[..., 3:4]  # premultiply
    _sc[key] = a; return a


def blit(dst, spr, cx, cy, scale=1.0, alpha=1.0, blur=0.0):
    if alpha <= 0.003: return
    s = spr
    if abs(scale - 1) > 0.005:
        s = cv2.resize(s, (max(1, int(s.shape[1] * scale)), max(1, int(s.shape[0] * scale))), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    if blur > 0.5: s = cv2.GaussianBlur(s, (0, 0), blur)
    h, w = s.shape[:2]; x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2)); H, W = dst.shape[:2]
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    sub = s[ya - y0:yb - y0, xa - x0:xb - x0]; a = sub[..., 3:4] * alpha
    dst[ya:yb, xa:xb] = dst[ya:yb, xa:xb] * (1 - a) + sub[..., :3] * alpha


def eo(p): p = min(1, max(0, p)); return 1 - (1 - p) ** 3
def eio(p): p = min(1, max(0, p)); return p * p * (3 - 2 * p)


_CL = cv2.createCLAHE(clipLimit=1.1, tileGridSize=(8, 8))
def grade(u8):
    """u8 RGB uint8 at output res -> float32 graded (light touch: footage is already graded)"""
    lab = cv2.cvtColor(u8, cv2.COLOR_RGB2LAB); lab[..., 0] = _CL.apply(lab[..., 0])
    x = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB).astype(np.float32) * (1 / 255)
    bl = cv2.GaussianBlur(x, (0, 0), 2.2)
    x = cv2.addWeighted(x, 1.32, bl, -0.32, 0)
    g = x.mean(2, keepdims=True); x = g + (x - g) * 1.1
    small = cv2.resize(x, (x.shape[1] // 8, x.shape[0] // 8), interpolation=cv2.INTER_AREA)
    hi = cv2.GaussianBlur(np.clip(small - 0.75, 0, 1), (0, 0), 6)
    x = x + cv2.resize(hi, (x.shape[1], x.shape[0])) * 0.4
    return np.clip(x, 0, 1)


CACHE = "/tmp/be3cache"; os.makedirs(CACHE, exist_ok=True)
def shot_cache(src, t, need, fps):
    import hashlib
    h = hashlib.md5(f"{src}|{t:.3f}|{need:.3f}|{fps}".encode()).hexdigest()[:12]
    p = os.path.join(CACHE, h + ".mp4")
    if not os.path.exists(p):
        vf = f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" if fps > 30 else f"fps={fps}"
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", src, "-t", f"{need + 0.25:.3f}", "-an", "-vf", vf,
            "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", p + ".tmp.mp4"])
        os.replace(p + ".tmp.mp4", p)
    return p


class Shot:
    def __init__(self, s, need, fps=60):
        self.s = s; self.fps = float(fps)
        info = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", s["src"]]).decode().strip().split(",")
        w, h = int(info[0]), int(info[1]); self.w, self.h = w, h
        p = shot_cache(s["src"], s["t"], need, int(fps))
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
        n = len(raw) // (w * h * 3)
        self.frames = np.frombuffer(raw, np.uint8)[:n * w * h * 3].reshape(n, h, w, 3)
        if n == 0: raise RuntimeError("no frames " + s["src"])
        self.face_x = None

    def at(self, st):
        fpos = st * self.fps; i = int(math.floor(fpos)); a = fpos - i
        i0 = min(max(i, 0), len(self.frames) - 1); i1 = min(i0 + 1, len(self.frames) - 1)
        if a < 0.25 or i0 == i1: return self.frames[i0]
        if a > 0.75: return self.frames[i1]
        return cv2.addWeighted(self.frames[i0], 1 - a, self.frames[i1], a, 0)


_FD = None
def face_cx(img):
    """x centre (0..1) of the largest face in an RGB uint8 frame, or None"""
    global _FD
    h, w = img.shape[:2]; sc = 640 / max(h, w); im = cv2.resize(img, (int(w * sc), int(h * sc)))
    if _FD is None: _FD = cv2.FaceDetectorYN.create(os.path.join(HERE, "models", "yunet.onnx"), "", (im.shape[1], im.shape[0]), 0.6)
    _FD.setInputSize((im.shape[1], im.shape[0])); _, f = _FD.detect(cv2.cvtColor(im, cv2.COLOR_RGB2BGR))
    if f is None or len(f) == 0: return None
    f = max(f, key=lambda r: r[2] * r[3]); return float((f[0] + f[2] / 2) / im.shape[1])


def speed_map(lt, dur, sp, ramp):
    if ramp == "slowmo":      # normal -> 0.3x -> catch-up
        a, b = dur * 0.22, dur * 0.85
        if lt < a: return lt * sp
        if lt < b: return a * sp + (lt - a) * sp * 0.3
        return a * sp + (b - a) * sp * 0.3 + (lt - b) * sp * 2.2
    if ramp == "slow":        # constant slow
        return lt * sp * 0.45
    if ramp == "fast":        # fast in, slow out
        k = dur * 0.4
        return lt * sp * 2.2 if lt < k else k * sp * 2.2 + (lt - k) * sp * 0.5
    return lt * sp


def draw_cap(frame, cp, t, side, W, H, sc, acc):
    """stack: words stacked beside the head (clean sans, word-by-word rise, hollow keywords)
       lockup: italic heavy lockup, lines of mixed size, words hard-pop in"""
    style = cp.get("style", "stack"); words = cp["words"]; endt = cp["end"]
    out_a = 1.0 if t < endt - 0.12 else max(0, (endt - t) / 0.12)
    xc = {"left": 0.25, "right": 0.75, "center": 0.5}[side] * W
    if style == "stack":
        fs = int(cp.get("size", 175) * sc); y = H * cp.get("y", 0.42); lh = fs * 0.98
        n = len(words); y0 = y - (n - 1) * lh / 2
        for k, w in enumerate(words):
            txt, wt = w[0], w[1]; d = t - wt
            if d < 0: continue
            p = eo(d / 0.16); hol = len(w) > 2 and w[2] == "hollow"
            spr = text_sprite(txt.upper(), "Montserrat.ttf:Black" if not hol else "Montserrat.ttf:Black", fs, (255, 255, 255), shadow=int(12 * sc), hollow=int(7 * sc) if hol else 0, track=int(2 * sc))
            s_ = min(1.0, W * 0.44 / spr.shape[1]) if side != "center" else min(1.0, W * 0.8 / spr.shape[1])
            xx = xc - (spr.shape[1] * s_ / 2 if False else 0)
            blit(frame, spr, xx, y0 + k * lh + (1 - p) * 30 * sc, scale=s_ * (1.06 - 0.06 * p), alpha=min(1, d / 0.08) * out_a, blur=(1 - p) * 5 * sc)
    else:  # lockup
        lines = cp["lines"]  # [[word_indices], size, align(-1..1 offset in W units)]
        y = H * cp.get("y", 0.40); fn = "BarlowCondensed-BlackItalic.ttf"
        hs = [int(L[1] * sc) for L in lines]; tot = sum(h_ * 0.9 for h_ in hs); yy = y - tot / 2
        for L, fs in zip(lines, hs):
            shown = [words[j] for j in L[0] if t >= words[j][1]]
            if shown:
                txt = " ".join(w[0] for w in shown).upper()
                spr = text_sprite(txt, fn, fs, (255, 255, 255), shadow=int(14 * sc), track=int(2 * sc))
                full = text_sprite(" ".join(words[j][0] for j in L[0]).upper(), fn, fs, (255, 255, 255), shadow=int(14 * sc), track=int(2 * sc))
                s_ = min(1.0, W * cp.get("maxw", 0.6) / full.shape[1])
                last = shown[-1][1]; p = eo((t - last) / 0.09)
                xcl = {"left": 0.4, "right": 0.6, "center": 0.5}[side] * W
                fw_ = full.shape[1] * s_; lx0 = float(np.clip(xcl + L[2] * W * 0.08, fw_ / 2 + W * 0.05, W * 0.95 - fw_ / 2))
                lx = lx0 - fw_ / 2 + spr.shape[1] * s_ / 2
                blit(frame, spr, lx, yy + fs * 0.45, scale=s_ * (1.0 if len(shown) > 1 else (1.12 - 0.12 * p)), alpha=out_a)
            yy += fs * 0.9


def render(spec, out, preview=False, t_from=None, t_to=None):
    W, H = spec.get("W", 1440), spec.get("H", 2560); fps = spec.get("fps", 30)
    if preview: W, H = W // 2, H // 2
    sc = W / 1440
    shots = spec["shots"]; cuts = spec["cuts"]; assert len(cuts) == len(shots) + 1, (len(cuts), len(shots))
    bounds = list(zip(cuts[:-1], cuts[1:])); total = cuts[-1]
    pulses = spec.get("pulses", [])
    acc = tuple(spec.get("accent", [255, 200, 70]))
    tmp = "/tmp/be3_" + os.path.splitext(os.path.basename(out))[0]; os.makedirs(tmp, exist_ok=True)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    VIG = (1 - 0.28 * (((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)).clip(0.55, 1)[..., None].astype(np.float32)
    del yy, xx
    title = spec.get("title")
    tsp = text_sprite(title.upper(), "Inter-ExtraBold.otf", int(50 * sc), (255, 255, 255), track=int(4 * sc), shadow=int(10 * sc)) if title else None
    f0 = int((t_from or 0) * fps); f1 = int((t_to or total) * fps)
    vout = os.path.join(tmp, "v.mp4")
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                             "-c:v", "libx264", "-preset", "veryfast" if preview else "slow", "-tune", "film", "-crf", "22" if preview else "13",
                             "-pix_fmt", "yuv420p", vout], stdin=subprocess.PIPE)
    events = [(a, shots[i].get("fx", "whip" if i else None)) for i, (a, b) in enumerate(bounds)]
    cur_i, cur = -1, None
    dl = spec.get("dialog", [])
    # pre-pass: build interpolated shot caches in parallel
    from concurrent.futures import ThreadPoolExecutor
    jobs = []
    for i_, (s_, (a_, b_)) in enumerate(zip(shots, bounds)):
        if b_ <= (t_from or 0) or a_ >= (t_to or total): continue
        jobs.append((s_["src"], s_["t"], speed_map(b_ - a_, b_ - a_, s_.get("speed", 1.0), s_.get("ramp")) + 0.2, int(fps)))
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: shot_cache(*j), jobs))
    print("cache ready", len(jobs), flush=True)
    caps = spec.get("caps", []); side_cache = {}
    for fi in range(f0, f1):
        t = fi / fps
        i = max(k for k, (a, b) in enumerate(bounds) if a <= t + 1e-6)
        a, b = bounds[i]; s = shots[i]; lt = t - a; dur = b - a
        if i != cur_i:
            cur = None; cur = Shot(s, speed_map(dur, dur, s.get("speed", 1.0), s.get("ramp")) + 0.2, fps); cur_i = i
        st = speed_map(lt, dur, s.get("speed", 1.0), s.get("ramp"))
        src = cur.at(st)
        # camera: slow push + beat pulses + punch-ins
        z = s.get("zoom", 1.0) * (1.0 + s.get("push", 0.03) * eio(lt / max(dur, 0.01)))
        for pb in pulses:
            d = t - pb
            if 0 <= d < 0.18: z *= 1 + 0.018 * (1 - d / 0.18) ** 2
        for pp in s.get("punch", []):
            d = lt - pp
            if 0 <= d < 0.35: z *= 1 + 0.09 * (1 - eo(d / 0.35))
        fx = None; ft = 9
        for (ea, ef) in events:
            if ef and ef != "none" and -0.001 <= t - ea < 0.22: fx, ft = ef, t - ea
        if fx == "zoomblur" and ft < 0.2: z *= 1 + 0.25 * (1 - eo(ft / 0.2))
        fit = s.get("fit", "fill" if cur.h > cur.w else "window")
        if fit == "fill":
            # crop source rect with aspect W:H, zoom z, centred on x
            ch = cur.h / z; cw = ch * W / H
            if cw > cur.w: cw = cur.w; ch = cw * H / W
            cx = s.get("x", 0.5) * cur.w; cy = s.get("y", 0.5) * cur.h
            x0 = float(np.clip(cx - cw / 2, 0, cur.w - cw)); y0 = float(np.clip(cy - ch / 2, 0, cur.h - ch))
            M = np.float32([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]])
            img = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4 if not preview else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            frame = grade(img)
        else:
            cb = s.get("crop_bottom", 0.0); sh_ = int(cur.h * (1 - cb)); srcc = src[:sh_]
            pw = int(W * s.get("win", 1.25) * z); ph = int(pw * sh_ / cur.w)
            pic = cv2.resize(srcc, (pw, ph), interpolation=cv2.INTER_LANCZOS4 if not preview else cv2.INTER_LINEAR)
            cx = s.get("x", 0.5) * pw; x0 = int(np.clip(cx - W / 2, 0, max(0, pw - W)))
            pic = pic[:, x0:x0 + W]
            bg = cv2.resize(src, (W // 16, H // 16), interpolation=cv2.INTER_AREA)
            bg = cv2.resize(cv2.GaussianBlur(bg, (0, 0), 2.5), (W, H), interpolation=cv2.INTER_LINEAR)
            frame = grade(bg) * 0.55
            py = int(H * s.get("win_y", 0.5) - ph / 2)
            g = grade(np.ascontiguousarray(pic)); frame[py:py + ph, (W - g.shape[1]) // 2:(W - g.shape[1]) // 2 + g.shape[1]] = g
        # transitions
        shake = 0.0
        if fx in ("whip", "glitch") and ft < 0.14:
            k = int((1 - ft / 0.14) * 90 * sc) | 1
            frame = cv2.blur(frame, (k, 1)); off = int((1 - eo(ft / 0.14)) * 120 * sc) * (1 if (i % 2) else -1)
            frame = np.roll(frame, off, 1)
            if fx == "glitch" or ft < 0.07:
                o = int(14 * sc * (1 - ft / 0.14)); frame[..., 0] = np.roll(frame[..., 0], o, 1); frame[..., 2] = np.roll(frame[..., 2], -o, 1)
        if fx == "zoomblur" and ft < 0.16:
            k = 1 - ft / 0.16; acc_ = frame.copy(); n_ = 5
            for j in range(1, n_):
                zz = 1 + 0.035 * j * k; M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, zz)
                acc_ += cv2.warpAffine(frame, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            frame = acc_ / n_
        if fx == "flash" and ft < 0.16: shake = 16 * sc * (1 - ft / 0.16)
        if fx == "punch" and ft < 0.2: shake = 10 * sc * (1 - ft / 0.2)
        for pp in s.get("punch", []):
            d = lt - pp
            if 0 <= d < 0.2: shake = max(shake, 12 * sc * (1 - d / 0.2))
        if shake > 0.3:
            frame = cv2.warpAffine(frame, np.float32([[1, 0, rng.uniform(-shake, shake)], [0, 1, rng.uniform(-shake, shake)]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        if fx == "flash" and ft < 0.09:
            k = (1 - ft / 0.09) * 0.9; frame = frame * (1 - k) + k
        frame *= VIG
        # shot text
        tx = s.get("text")
        if tx:
            style = s.get("text_style", "slam"); ty = s.get("text_y", 0.24) * H; p = lt / 0.14
            if style == "slam":
                lines = tx.upper().split("|")
                y = ty - (len(lines) - 1) * 120 * sc
                for k_, ln in enumerate(lines):
                    sp_ = text_sprite(ln, "Anton-Regular.ttf", int(200 * sc), (255, 255, 255), glow=int(12 * sc), glow_col=acc, shadow=int(14 * sc))
                    s_ = min(1.0, W * 0.88 / sp_.shape[1]); pk = (lt - k_ * 0.1) / 0.14
                    if pk > 0: blit(frame, sp_, W / 2, y, scale=s_ * (1.35 - 0.35 * eo(pk)), alpha=min(1, pk * 2.5), blur=max(0, (1 - pk) * 8 * sc))
                    y += sp_.shape[0] * s_ * 0.95
            elif style == "echo":
                sp_ = text_sprite(tx.upper(), "BebasNeue-Regular.ttf", int(170 * sc), (255, 255, 255), glow=int(10 * sc), glow_col=(255, 255, 255), track=int(8 * sc), shadow=int(8 * sc))
                s_ = min(1.0, W * 0.84 / sp_.shape[1])
                for k_, (yy_, aa) in enumerate([(ty - 210 * sc, 0.35), (ty, 1.0), (ty + 210 * sc, 0.35)]):
                    pk = (lt - abs(k_ - 1) * 0.07) / 0.1
                    if pk > 0: blit(frame, sp_, W / 2, yy_, scale=s_ * (1.08 - 0.08 * eo(pk)), alpha=min(1, pk) * aa)
            elif style == "duo":  # small white line + huge gold keyword
                top, key = tx.split("|")
                a1 = text_sprite(top.upper(), "Inter-ExtraBold.otf", int(64 * sc), (255, 255, 255), shadow=int(10 * sc), track=int(3 * sc))
                a2 = text_sprite(key, "InstrumentSerif-Italic.ttf", int(250 * sc), acc, glow=int(14 * sc), glow_col=acc, shadow=int(12 * sc))
                s2 = min(1.0, W * 0.9 / a2.shape[1])
                blit(frame, a1, W / 2, ty - 120 * sc, alpha=min(1, p * 2))
                pk = (lt - 0.12) / 0.16
                if pk > 0: blit(frame, a2, W / 2, ty + 40 * sc, scale=s2 * (1.3 - 0.3 * eo(pk)), alpha=min(1, pk * 2), blur=max(0, (1 - pk) * 6 * sc))
            elif style == "stamp":  # typewriter-ish digital stamp
                n_ = max(1, int(len(tx) * min(1, lt / 0.4)))
                sp_ = text_sprite(tx[:n_].upper(), "VT323-Regular.ttf", int(120 * sc), (120, 255, 170), glow=int(8 * sc), glow_col=(60, 255, 140), shadow=int(6 * sc))
                blit(frame, sp_, W / 2, ty)
        # dialogue captions (word by word)
        for dg in dl:
            cap = dg.get("cap")
            if not cap: continue
            d = t - dg["at"]
            if -0.02 <= d <= dg["dur"] + dg.get("tail", 0.12):
                words = cap.split(); per = dg["dur"] * 0.85 / len(words); nshow = min(len(words), int(d / per) + 1)
                txt = " ".join(words[:nshow]); key = dg.get("key")
                sp_ = text_sprite(txt, "Inter-ExtraBold.otf", int(88 * sc), (255, 255, 255), stroke=int(6 * sc), shadow=int(12 * sc))
                s_ = min(1.0, W * 0.86 / sp_.shape[1])
                pk = (d - (nshow - 1) * per) / 0.08
                blit(frame, sp_, W / 2, H * dg.get("y", 0.69), scale=s_ * (1.04 - 0.04 * eo(pk)))
        if tsp is not None and t < spec.get("title_until", total - 2.2):
            s_ = min(1.0, W * 0.88 / tsp.shape[1]); blit(frame, tsp, W / 2, H * 0.135, scale=s_, alpha=min(1, t / 0.25))
        # pro captions
        for ci, cp in enumerate(caps):
            if not (cp["words"][0][1] - 0.02 <= t <= cp["end"]): continue
            if ci not in side_cache:
                sd = cp.get("side", "auto")
                if sd == "auto":
                    fx_ = face_cx(src) if fit == "fill" else None
                    sd = "center" if fx_ is None else ("right" if fx_ < 0.5 else "left")
                side_cache[ci] = sd
            draw_cap(frame, cp, t, side_cache[ci], W, H, sc, acc)
        for cd in spec.get("cards", []):
            d = t - cd["at"]
            if 0 <= d < cd["dur"] + cd.get("fade", 0.5):
                hold = cd["dur"]; k = 1.0 if d < hold else 1 - eio((d - hold) / cd.get("fade", 0.5))
                frame *= (1 - k * cd.get("black", 1.0))
                e1 = text_sprite(cd["text"].upper(), cd.get("font", "Anton-Regular.ttf"), int(cd.get("size", 170) * sc), (255, 255, 255), glow=int(16 * sc), glow_col=acc, shadow=int(14 * sc), track=int(cd.get("track", 4) * sc))
                s1 = min(1.0, W * 0.9 / e1.shape[1]) * (1.08 - 0.08 * eo(d / (hold + 0.5)))
                blit(frame, e1, W / 2, H * cd.get("y", 0.47), scale=s1, alpha=min(1, d / 0.06) * k)
                if cd.get("sub"):
                    e2 = text_sprite(cd["sub"].upper(), "Inter-ExtraBold.otf", int(52 * sc), acc, track=int(10 * sc), shadow=int(8 * sc))
                    blit(frame, e2, W / 2, H * cd.get("y", 0.47) - e1.shape[0] * s1 * 0.72, scale=min(1.0, W * 0.8 / e2.shape[1]), alpha=min(1, max(0, d - 0.08) / 0.1) * k)
        # end card
        et = spec.get("end_title")
        if et and t > total - spec.get("end_dur", 2.2):
            d = t - (total - spec.get("end_dur", 2.2))
            frame *= 1 - 0.45 * eo(d / 0.4)
            e1 = text_sprite(et.upper(), "Anton-Regular.ttf", int(150 * sc), (255, 255, 255), glow=int(14 * sc), glow_col=acc, shadow=int(14 * sc))
            s1 = min(1.0, W * 0.9 / e1.shape[1])
            blit(frame, e1, W / 2, H * 0.42, scale=s1 * (1.2 - 0.2 * eo(d / 0.3)), alpha=min(1, d / 0.15), blur=max(0, (1 - d / 0.2) * 6 * sc))
            es = spec.get("end_sub")
            if es:
                e2 = text_sprite(es.upper(), "Inter-ExtraBold.otf", int(58 * sc), acc, track=int(6 * sc), shadow=int(10 * sc))
                blit(frame, e2, W / 2, H * 0.42 + e1.shape[0] * s1 * 0.75, scale=min(1.0, W * 0.86 / e2.shape[1]), alpha=min(1, max(0, d - 0.25) / 0.25))
        proc.stdin.write((np.clip(frame, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        if fi % (fps * 2) == 0: print(f"  {t:.1f}/{total:.1f}s", flush=True)
    proc.stdin.close(); proc.wait()
    # ---------------- audio ----------------
    sr = 48000; a0 = (t_from or 0); dur_out = (t_to or total) - a0
    inputs = ["-ss", str(spec.get("song_start", 0)), "-i", spec["song"]]
    fo = spec.get("fade_out", 1.2)
    lp = spec.get("lp_until")
    base = f"[0:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={max(0, total - fo):.3f}:d={fo},volume={spec.get('song_gain', 0.85)},aresample={sr}"
    if lp:
        filt = [base + "[m0]", "[m0]asplit=2[ma][mb]",
                f"[ma]lowpass=f={spec.get('lp_f', 700)},lowpass=f={spec.get('lp_f', 700)},volume={spec.get('lp_gain', 0.8)},volume='clip(({lp}-t)/0.12+0.5,0,1)':eval=frame[mla]",
                f"[mb]volume='clip((t-{lp})/0.12+0.5,0,1)':eval=frame[mhb]", "[mla][mhb]amix=inputs=2:normalize=0[m]"]
    else:
        filt = [base + "[m]"]
    k = 1; dlabs = []
    for j, dg in enumerate(dl):
        inputs += ["-ss", str(dg["t"]), "-t", str(dg["dur"]), "-i", dg["src"]]
        ms = int(dg["at"] * 1000)
        filt.append(f"[{k}:a]aresample={sr},pan=stereo|c0=c0|c1=c1,highpass=f=80,acompressor=threshold=-22dB:ratio=3:makeup=5,afade=t=in:d=0.03,afade=t=out:st={max(0, dg['dur'] - 0.06):.3f}:d=0.06,volume={dg.get('gain', 1.7)},adelay={ms}|{ms},apad=whole_dur={total:.3f}[d{j}]")
        dlabs.append(f"[d{j}]"); k += 1
    sfxw = os.path.join(tmp, "sfx.wav"); build_sfx(events, spec.get("sfx_extra", []), shots, bounds, total, sfxw, sr)
    inputs += ["-i", sfxw]; sfx_lab = f"[{k}:a]"; k += 1
    mix = []
    if dlabs:
        filt.append("".join(dlabs) + (f"amix=inputs={len(dlabs)}:normalize=0," if len(dlabs) > 1 else "") + "asplit=2[dk][dm]")
        filt.append(f"[m][dk]sidechaincompress=threshold=0.02:ratio={spec.get('duck_ratio', 6)}:attack=10:release=300[mm]")
        mix = ["[mm]", "[dm]", sfx_lab]
    else:
        mix = ["[m]", sfx_lab]
    filt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0,atrim={a0:.3f}:{a0 + dur_out:.3f},asetpts=PTS-STARTPTS,loudnorm=I=-13:TP=-1.2:LRA=9[a]")
    sh(["ffmpeg", "-v", "error", "-y", *inputs, "-i", vout, "-filter_complex", ";".join(filt),
        "-map", f"{k}:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out])
    print("->", out, round(total, 2), "s", flush=True)


def load_wav(p, sr):
    a = subprocess.check_output(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"])
    return np.frombuffer(a, np.float32)


def build_sfx(events, extra, shots, bounds, total, path, sr):
    lib = os.path.join(HERE, "sfx"); out = np.zeros(int((total + 3) * sr), np.float32)
    def pick(kind, i):
        fs = sorted(glob.glob(os.path.join(lib, kind, "*")))
        return load_wav(fs[i % len(fs)], sr) if fs else None
    def put(s, t, g, align_peak=False):
        if s is None: return
        a = int(t * sr) - (int(np.argmax(np.abs(s))) if align_peak else 0)
        if a < 0: s = s[-a:]; a = 0
        n = min(len(s), len(out) - a); out[a:a + n] += s[:n] * g
    for i, (t, fx) in enumerate(events):
        if not fx or fx == "none" or t <= 0: continue
        if fx == "flash": put(pick("impact", i), t, 0.4)
        elif fx in ("whip", "glitch", "zoomblur"): put(pick("whoosh", i), t, 0.16, True)
    for i, (s, (a, b)) in enumerate(zip(shots, bounds)):
        for pp in s.get("punch", []): put(pick("hit", i), a + pp, 0.3)
    for e in extra: put(pick(e["kind"], e.get("i", 0)), e["at"], e.get("gain", 0.4), e.get("peak", False))
    w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(out[:int(total * sr)], -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); args = sys.argv
    tf = float(args[args.index("--from") + 1]) if "--from" in args else None
    tt = float(args[args.index("--to") + 1]) if "--to" in args else None
    render(spec, sys.argv[2], "--preview" in args, tf, tt)
