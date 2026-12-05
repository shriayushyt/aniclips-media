#!/usr/bin/env python3
"""AniClips clipper v2 — cinematic "heavy" edit.
  python3 clip2.py render <work> <clips.json> [--fps 30] [--music bed.mp3] [--only 1,2] [--preview]
(fetch / transcribe / import live in clip.py; same work dir layout)

clips.json entry (all optional except segments):
 {"id":1, "segments":[[s,e],...],            # cold-open payoff first, then setup
  "hook":"HE LOST *EVERYTHING*",             # huge kinetic words BEHIND the speaker, first ~2.6 s
  "keywords":["money","never"],              # caption words -> gold serif italic glow + soft hit
  "big":{"12.4":"MILLION"},                  # output-time -> giant word behind speaker (1.3 s) + boom
  "cards":[{"t":20.1,"text":"RULE *ONE*","dur":0.8}],   # full-screen kinetic cutaway (audio keeps running)
  "layout":"auto|face|split|fit", "grade":"warm|teal|mono|none", "accent":"gold|red|green",
  "cta":"FOLLOW FOR PART 2"}
"""
import sys, os, json, re, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import clip as base

W, H = 1080, 1920
F = lambda n: os.path.join(HERE, "fonts", n)
ACCENTS = {"gold": (255, 200, 70), "red": (255, 52, 52), "green": (90, 255, 140), "white": (255, 255, 255)}
rng = np.random.default_rng(11)


def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_io(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)


# ================================================================ text sprites
_font_cache = {}
def font(name, size):
    k = (name, size)
    if k not in _font_cache: _font_cache[k] = ImageFont.truetype(F(name), size)
    return _font_cache[k]


def script_font(text, latin):
    if any("ঀ" <= c <= "৿" for c in text): return "NotoSansBengali.ttf"
    if any("ऀ" <= c <= "ॿ" for c in text): return "NotoSansDevanagari.ttf"
    return latin


_spr = {}
def sprite(text, fname, size, color, glow=0, glow_col=None, shadow=True, track=0, stroke=0):
    """RGBA float32 premultiplied sprite (h,w,4) 0..1 with optional glow + soft shadow."""
    k = (text, fname, size, color, glow, glow_col, shadow, track, stroke)
    if k in _spr: return _spr[k]
    fname = script_font(text, fname); f = font(fname, size)
    if track:
        widths = [f.getbbox(c)[2] - f.getbbox(c)[0] if c.strip() else size * 0.3 for c in text]
        tw = int(sum(widths) + track * (len(text) - 1))
    else:
        bb = f.getbbox(text); tw = bb[2] - bb[0]
    pad = int(size * 0.6 + glow * 2)
    th = int(size * 1.45)
    im = Image.new("L", (tw + 2 * pad, th + 2 * pad), 0); d = ImageDraw.Draw(im)
    if track:
        x = pad
        for c, wd in zip(text, widths):
            d.text((x - f.getbbox(c)[0] if c.strip() else x, pad), c, font=f, fill=255, stroke_width=stroke, stroke_fill=255); x += wd + track
    else:
        d.text((pad - f.getbbox(text)[0], pad), text, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    a = np.asarray(im, np.float32) / 255
    out = np.zeros(a.shape + (4,), np.float32)
    if shadow:
        sh = cv2.GaussianBlur(a, (0, 0), size * 0.08 + 2); sh = np.roll(sh, int(size * 0.05), axis=0) * 0.75
        out[..., 3] = sh
    if glow:
        g = cv2.GaussianBlur(a, (0, 0), glow) * 0.9; gc = np.array(glow_col or color, np.float32) / 255
        g = np.clip(g, 0, 1)
        out[..., :3] = out[..., :3] * (1 - g[..., None]) + gc * g[..., None]
        out[..., 3] = out[..., 3] + g * (1 - out[..., 3])
    c = np.array(color, np.float32) / 255
    out[..., :3] = out[..., :3] * (1 - a[..., None]) + c * a[..., None]
    out[..., 3] = a + out[..., 3] * (1 - a)
    out[..., :3] *= 1  # stored straight-colour rgb + alpha; composite handles it
    _spr[k] = out
    return out


def blit(dst, spr, cx, cy, scale=1.0, alpha=1.0, blur=0.0, rot=0.0):
    """alpha-composite sprite centred at (cx,cy) onto float32 RGB dst (0..1)."""
    if alpha <= 0.01: return
    s = spr
    if abs(scale - 1) > 1e-3 or rot:
        h, w = s.shape[:2]
        if rot:
            M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale); s = cv2.warpAffine(s, M, (w, h), flags=cv2.INTER_LINEAR)
        else:
            s = cv2.resize(s, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_LINEAR)
    if blur > 0.3: s = cv2.GaussianBlur(s, (0, 0), blur)
    h, w = s.shape[:2]; x0 = int(cx - w / 2); y0 = int(cy - h / 2)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(dst.shape[1], x0 + w), min(dst.shape[0], y0 + h)
    if xa >= xb or ya >= yb: return
    sp = s[ya - y0:yb - y0, xa - x0:xb - x0]; a = sp[..., 3:4] * alpha
    dst[ya:yb, xa:xb] = dst[ya:yb, xa:xb] * (1 - a) + sp[..., :3] * a


# ================================================================ grade
GRAIN = [cv2.resize(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)[..., None]
         for _ in range(6)]
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.32 * (((XX - W / 2) / (W * 0.8)) ** 2 + ((YY - H * 0.45) / (H * 0.65)) ** 2)).clip(0.55, 1)[..., None].astype(np.float32)
del YY, XX


def _lut(mode):
    x = np.linspace(0, 1, 256, dtype=np.float32)
    s = x * x * (3 - 2 * x); y = s * 0.55 + x * 0.45          # gentle S-curve
    y = 0.025 + y * 0.965                                        # lifted blacks, soft whites
    r, g, b = y.copy(), y.copy(), y.copy()
    if mode == "warm":   # split tone: teal-ish shadows, warm highlights (subtle)
        r = r + 0.05 * (x - 0.4); b = b - 0.045 * (x - 0.4); g = g + 0.01 * (x - 0.4)
    elif mode == "teal":
        r = r + 0.06 * (x - 0.5); b = b - 0.06 * (x - 0.5) + 0.02
    return [np.clip(c, 0, 1).astype(np.float32) for c in (r, g, b)]
_LUTS = {}


def grade(img, mode, i):
    """img float32 RGB 0..1 -> filmic grade + bloom + vignette + grain (cv2-only, fast)"""
    if mode == "none": return img
    if mode not in _LUTS: _LUTS[mode] = _lut(mode)
    L = _LUTS[mode]
    u = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    ch = cv2.split(u)
    x = cv2.merge([cv2.LUT(ch[k], (L[k] * 255).astype(np.uint8)) for k in range(3)]).astype(np.float32) * (1 / 255)
    if mode == "mono":
        g = cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)[..., None]; x = cv2.addWeighted(x, 0.15, np.repeat(g, 3, 2), 0.85, 0)
    else:
        g = cv2.cvtColor(x, cv2.COLOR_RGB2GRAY); x = cv2.addWeighted(x, 1.1, cv2.merge([g, g, g]), -0.1, 0)
    small = cv2.resize(x, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    hi = cv2.GaussianBlur(np.clip(small - 0.7, 0, 1), (0, 0), 6)
    x = x + cv2.resize(hi, (W, H)) * np.array([0.55, 0.42, 0.32], np.float32)
    x = x * VIG + GRAIN[i % 6] * 0.016
    return x


# ================================================================ matting (RVM)
class Matte:
    def __init__(self):
        import onnxruntime as ort
        so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count()
        self.s = ort.InferenceSession(os.path.join(HERE, "models", "rvm.onnx"), so, providers=["CPUExecutionProvider"])
        self.reset()
    def reset(self):
        z = np.zeros((1, 1, 1, 1), np.float32); self.r = [z, z, z, z]
    def __call__(self, rgb):  # rgb float32 HxWx3 0..1 at W,H
        x = cv2.resize(rgb, (288, 512), interpolation=cv2.INTER_AREA).transpose(2, 0, 1)[None]
        o = self.s.run(None, {"src": x, "r1i": self.r[0], "r2i": self.r[1], "r3i": self.r[2], "r4i": self.r[3],
                              "downsample_ratio": np.array([0.5], np.float32)})
        self.r = o[2:]
        a = cv2.resize(o[1][0, 0], (W, H), interpolation=cv2.INTER_LINEAR)
        return cv2.GaussianBlur(a, (0, 0), 1.2)[..., None]


# ================================================================ face tracks
def face_samples(src, keep, step=0.2):
    det = cv2.FaceDetectorYN.create(os.path.join(HERE, "models", "yunet.onnx"), "", (320, 320), 0.6)
    cap = cv2.VideoCapture(src); sw, sh = cap.get(3), cap.get(4); sc = 640 / sw
    det.setInputSize((640, int(sh * sc))); out = []
    for a, b in keep:
        t = a
        while t < b:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
            if not ok: break
            _, f = det.detect(cv2.resize(fr, (640, int(sh * sc))))
            fs = [] if f is None else [((r[0] + r[2] / 2) / 640, (r[1] + r[3] / 2) / (sh * sc), r[3] / (sh * sc)) for r in f]
            out.append((t, fs)); t += step
    return out, sw, sh


class Spring:  # critically damped follow — smooth, no jitter
    def __init__(self, x, k=6.0): self.x, self.v, self.k = x, 0.0, k
    def step(self, target, dt):
        w = self.k; a = w * w * (target - self.x) - 2 * w * self.v
        self.v += a * dt; self.x += self.v * dt; return self.x


# ================================================================ render one clip
def render_clip(src, words, c, od, fps=30, music=None, preview=False):
    cid = f"clip{c['id']:02d}"; print("==", cid, c.get("hook", ""), flush=True)
    keep, outw, dur = base.build_timeline(words, c["segments"], c.get("jumpcut", True))
    accent = ACCENTS.get(c.get("accent", "gold"), ACCENTS["gold"]); gmode = c.get("grade", "warm")
    kws = {k.lower() for k in c.get("keywords", [])}
    sw_, sh_, fps_src, _ = base.probe(src); vertical = sh_ > sw_
    samples, sw, sh = face_samples(src, keep)
    nf = [len(f) for _, f in samples]; has = sum(1 for n in nf if n) / max(1, len(nf))
    two = sum(1 for n in nf if n >= 2) / max(1, len(nf))
    layout = c.get("layout", "auto")
    if layout == "auto":
        layout = "face" if vertical else ("split" if two > 0.6 else ("face" if has > 0.4 else "fit"))
    print("  layout", layout, f"faces {has:.0%} two {two:.0%}", flush=True)

    # --- events in output time
    seg_bounds, t = [], 0.0
    for a, b in keep: t += b - a; seg_bounds.append(t)
    seg_starts = [0.0] + seg_bounds[:-1]
    # source-segment joins (cold open -> setup): find big jumps between consecutive keep intervals
    major = [seg_starts[i] for i in range(1, len(keep)) if abs(keep[i][0] - keep[i - 1][1]) > 2.0]
    jumps = [s for s in seg_starts[1:] if s not in major]
    cards = c.get("cards", [])
    big = sorted((float(k), v) for k, v in c.get("big", {}).items())
    hook = c.get("hook")
    hook_words = re.findall(r"\*?[^\s*]+\*?", hook) if hook else []
    hook_dur = min(2.8, dur * 0.3) if hook else 0

    # zoom plan: base zoom alternates at every jump-cut, slow push otherwise; punch on big words
    zplan = []  # (t, base)
    z = 1.0
    for s in sorted(jumps + major):
        z = 1.13 if z < 1.05 else 1.0; zplan.append((s, z))
    # sentence-level alternation for long uncut stretches
    last = 0.0
    for w in outw:
        if re.search(r"[.?!]$", w["w"]) and w["e"] - last > 4.5:
            zplan.append((w["e"] + 0.02, None)); last = w["e"]
    zplan.sort(key=lambda x: x[0])

    def zoom_at(t):
        base_z, t0 = 1.0, 0.0; cur = 1.0
        for tt, zz in zplan:
            if t < tt: break
            cur = (1.12 if cur < 1.05 else 1.0) if zz is None else zz; t0 = tt
        push = 1 + 0.035 * min(1, (t - t0) / 5)          # slow creep between cuts
        p = 0
        for bt, _ in big:
            if bt - 0.05 <= t < bt + 1.3: p = 0.07 * ease_out((t - bt) / 0.12)
        return cur * push + p

    def shake_at(t):
        s = 0
        for bt, _ in big:
            if 0 <= t - bt < 0.35: s = max(s, (1 - (t - bt) / 0.35) * 14)
        for m in major:
            if 0 <= t - m < 0.25: s = max(s, (1 - (t - m) / 0.25) * 10)
        return s

    # --- caption chunks (1-3 words, words reveal one by one)
    chunks, cur = [], []
    for i, w in enumerate(outw):
        cur.append(w); nx = outw[i + 1] if i + 1 < len(outw) else None
        txt = " ".join(x["w"] for x in cur)
        if nx is None or len(cur) >= 3 or len(txt) > 16 or re.search(r"[.?!,:]$", w["w"]) or (nx["s"] - w["e"] > 0.35):
            chunks.append(cur); cur = []
    if hook: chunks = [ch for ch in chunks if ch[-1]["e"] > hook_dur * 0.9]

    def clean(w): return re.sub(r"[^\w$%'’ऀ-৿-]", "", w)

    # --- sfx events
    sfx = []
    if hook:
        for j in range(len(hook_words)): sfx.append((0.08 + j * (hook_dur * 0.55 / max(1, len(hook_words))), "hit"))
        sfx.append((hook_dur - 1.0, "riser")); sfx.append((hook_dur, "whoosh"))
    for m in major: sfx += [(m - 0.9, "riser"), (m, "impact")]
    for s in jumps: sfx.append((s, "tick"))
    for bt, _ in big: sfx += [(bt - 0.25, "whoosh"), (bt, "boom")]
    for cd in cards: sfx += [(cd["t"] - 0.2, "whoosh"), (cd["t"], "hit"), (cd["t"] + cd.get("dur", 0.8), "whoosh")]
    for ch in chunks:
        for w in ch:
            if clean(w["w"]).lower() in kws: sfx.append((w["s"], "shimmer"))

    # --- video loop
    matte = Matte(); cap = cv2.VideoCapture(src)
    tv = os.path.join(od, f"{cid}.v.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                            "-i", "-", "-c:v", "libx264", "-preset", "medium" if not preview else "ultrafast", "-crf", "15",
                            "-pix_fmt", "yuv420p", tv], stdin=subprocess.PIPE)
    cams = [Spring(0.5), Spring(0.5)]; camy = Spring(0.4); inited = False
    t_out, fi = 0.0, 0
    s_idx = 0
    cap_y = c.get("caption_y", 0.5 if layout == "split" else 0.67) * H
    for ki, (a, b) in enumerate(keep):
        n = int(round((b - a) * fps)); cap.set(cv2.CAP_PROP_POS_MSEC, a * 1000)
        if ki and abs(a - keep[ki - 1][1]) > 2.0: matte.reset()
        pos = a; fr = None
        for i in range(n):
            ts = a + i / fps
            while pos < ts - 0.5 / fps_src or fr is None:
                ok, f2 = cap.read()
                if not ok: break
                fr = f2; pos = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if fr is None: break
            # faces near ts
            while s_idx + 1 < len(samples) and samples[s_idx + 1][0] <= ts: s_idx += 1
            fs = samples[s_idx][1] if samples else []
            z = zoom_at(t_out); dt = 1 / fps
            rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
            if layout == "split" and len(fs) >= 1:
                fl = sorted(fs, key=lambda q: q[0])
                tl, tr = (fl[0][0], fl[-1][0]) if len(fl) >= 2 else (cams[0].x, cams[1].x)
                if not inited: cams[0].x, cams[1].x, inited = tl, tr, True
                xs = [cams[0].step(tl, dt), cams[1].step(tr, dt)]
                halves = []
                ys = [fl[0][1], fl[-1][1]] if len(fl) >= 2 else [0.4, 0.4]
                for k in range(2):
                    ch_ = sh * 0.62 / z; cw = ch_ * W / (H / 2)
                    cx = np.clip(xs[k] * sw, cw / 2, sw - cw / 2); cy = np.clip(ys[k] * sh + ch_ * 0.12, ch_ / 2, sh - ch_ / 2)
                    crop = rgb[int(cy - ch_ / 2):int(cy + ch_ / 2), int(cx - cw / 2):int(cx + cw / 2)]
                    halves.append(cv2.resize(crop, (W, H // 2), interpolation=cv2.INTER_CUBIC))
                img = np.concatenate(halves, 0); img[H // 2 - 3:H // 2 + 3] = 0.02
            elif layout in ("face", "split") and not vertical:
                tx = max(fs, key=lambda q: q[2])[0] if fs else cams[0].x
                ty = max(fs, key=lambda q: q[2])[1] if fs else camy.x
                if not inited: cams[0].x, camy.x, inited = tx, ty, True
                cx = cams[0].step(tx if abs(tx - cams[0].x) > 0.04 else cams[0].x, dt) * sw
                cy = camy.step(ty, dt) * sh
                ch_ = sh / z; cw = ch_ * W / H
                x0 = np.clip(cx - cw / 2, 0, sw - cw); y0 = np.clip(cy - ch_ * 0.36, 0, sh - ch_)
                M = np.float32([[W / cw, 0, -x0 * W / cw], [0, H / ch_, -y0 * H / ch_]])
                img = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            elif vertical:
                cx = (max(fs, key=lambda q: q[2])[0] if fs else 0.5)
                if not inited: cams[0].x, inited = cx, True
                cx = cams[0].step(cx, dt)
                s = max(W / sw, H / sh) * z; M = np.float32([[s, 0, W / 2 - cx * sw * s * 0.3 - sw * s * 0.35 + (1 - 0) * 0], [0, s, H / 2 - sh * s / 2]])
                M[0, 2] = W / 2 - (0.5 * 0.6 + cx * 0.4) * sw * s
                img = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            else:  # fit
                bg = cv2.resize(rgb, (int(H * sw / sh), H)); bx = (bg.shape[1] - W) // 2
                bg = cv2.GaussianBlur(cv2.resize(bg[:, bx:bx + W], (W // 10, H // 10)), (0, 0), 2.5)
                img = cv2.resize(bg, (W, H)) * 0.4
                fw = int(W * 1.0 * z); fh = int(fw * sh / sw); fg = cv2.resize(rgb, (fw, fh), interpolation=cv2.INTER_CUBIC)
                cxx = (fw - W) // 2; fg = fg[:, cxx:cxx + W]; y = (H - fh) // 2 - 80; img[y:y + fh] = fg
            # shake
            sk = shake_at(t_out)
            if sk > 0.3:
                img = cv2.warpAffine(img, np.float32([[1, 0, rng.uniform(-sk, sk)], [0, 1, rng.uniform(-sk, sk)]]), (W, H), borderMode=cv2.BORDER_REFLECT)
            alpha = matte(img) if layout != "fit" else np.zeros((H, W, 1), np.float32)
            img = grade(img, gmode, fi)
            person = img.copy()
            # subject separation: dim + soften background slightly
            bgimg = img * 0.88
            # ---- layer BEHIND subject: hook words & big words
            behind = bgimg.copy()
            if hook and t_out < hook_dur + 0.25:
                draw_hook(behind, hook_words, t_out, hook_dur, accent)
            for bt, word in big:
                if bt - 0.05 <= t_out < bt + 1.35:
                    draw_big(behind, word, t_out - bt, accent)
            comp = behind * (1 - alpha) + person * alpha
            # ---- front layers: captions
            if not (hook and t_out < hook_dur):
                draw_caps(comp, chunks, t_out, cap_y, kws, accent, clean)
            # cutaway cards
            for cd in cards:
                if cd["t"] <= t_out < cd["t"] + cd.get("dur", 0.8):
                    comp = draw_card(comp, cd, t_out - cd["t"], accent)
            # flash on major transitions
            for m in major + ([hook_dur] if hook else []):
                if 0 <= t_out - m < 0.1: comp = comp + (1 - comp) * (1 - (t_out - m) / 0.1) * 0.85
            # CTA
            if c.get("cta") and t_out > dur - 1.6:
                draw_cta(comp, c["cta"], t_out - (dur - 1.6), accent)
            # progress bar
            pw = int(W * t_out / dur); comp[H - 14:H - 8, :pw] = np.array(accent, np.float32) / 255
            out = (np.clip(comp, 0, 1) * 255).astype(np.uint8)
            enc.stdin.write(out.tobytes()); t_out += 1 / fps; fi += 1
            if fi % 150 == 0: print(f"  {t_out:.1f}/{dur:.1f}s", flush=True)
    enc.stdin.close(); enc.wait()
    return keep, dur, sfx, tv


# ---------------------------------------------------------------- layers
def parse_star(w):
    return (w.strip("*"), w.startswith("*") or w.endswith("*"))


def draw_hook(dst, words, t, hd, accent):
    """huge stacked words slam in one by one behind the speaker"""
    n = len(words); per = hd * 0.55 / max(1, n)
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if len(" ".join(x.strip("*") for x in cur)) > 9: lines.append(cur); cur = []
    if cur: lines.append(cur)
    y = H * 0.25 - (len(lines) - 1) * 120; k = 0
    out_a = 1 - ease_io((t - hd) / 0.25) if t > hd else 1
    for ln in lines:
        for wd in ln:
            txt, acc = parse_star(wd)
            st = 0.08 + k * per; k += 1
            if t < st: continue
            p = (t - st) / 0.16
            col = accent if acc else (245, 240, 232)
            spr = sprite(txt.upper(), "Anton-Regular.ttf", 250, col, glow=18 if acc else 0, glow_col=accent, shadow=False)
            scale = 1.6 - 0.6 * ease_out(p)
            blit(dst, spr, W / 2 + 0, y, scale=min(scale, 1.6) * min(1.0, (W * 0.92) / spr.shape[1]),
                 alpha=min(1, p * 2) * out_a, blur=max(0, (1 - p) * 8))
            y += 230


def draw_big(dst, word, t, accent):
    p = t / 0.14; out = 1 - ease_io((t - 1.05) / 0.3) if t > 1.05 else 1
    spr = sprite(word.upper(), "Anton-Regular.ttf", 420, (250, 246, 238), glow=26, glow_col=accent, shadow=False, track=6)
    fit = min(1.0, W * 0.98 / spr.shape[1])
    blit(dst, spr, W / 2, H * 0.30, scale=fit * (1.25 - 0.25 * ease_out(p) + 0.03 * t), alpha=min(1, p * 1.5) * out,
         blur=max(0, (1 - p) * 10))


def draw_caps(dst, chunks, t, cy, kws, accent, clean):
    for ch in chunks:
        if not (ch[0]["s"] - 0.05 <= t < ch[-1]["e"] + 0.18): continue
        if any(o is not ch and o[0]["s"] - 0.05 <= t and o[0]["s"] > ch[0]["s"] for o in chunks): continue
        sprs = []
        for w in ch:
            wd = re.sub(r"[.,;:]$", "", w["w"]); key = clean(wd).lower() in kws
            if key:
                s = sprite(wd.lower(), "InstrumentSerif-Italic.ttf", 150, accent, glow=14, glow_col=accent)
            else:
                s = sprite(wd.upper(), "Inter-ExtraBold.otf", 96, (255, 255, 255))
            sprs.append((w, s, key))
        pad = -int(96 * 0.95)  # sprites carry padding; overlap it
        tot = sum(s.shape[1] for _, s, _ in sprs) + pad * (len(sprs) - 1)
        fitk = min(1.0, (W * 0.9) / max(1, tot)); tot *= fitk
        x = W / 2 - tot / 2
        fade_out = 1 - min(1, max(0, (t - ch[-1]["e"] - 0.05) / 0.13))
        for w, s, key in sprs:
            cx = x + s.shape[1] * fitk / 2; x += (s.shape[1] + pad) * fitk
            if t < w["s"] - 0.04: continue
            p = (t - w["s"] + 0.04) / 0.14
            active = w["s"] - 0.04 <= t < w["e"] + 0.05
            sc = (1.18 - 0.18 * ease_out(p)) * (1.04 if active and not key else 1.0) * fitk
            blit(dst, s, cx, cy + (1 - ease_out(p)) * 26 + (-6 if key else 0), scale=sc,
                 alpha=min(1, p * 1.8) * fade_out * (1.0 if active or key else 0.88), blur=max(0, (1 - p) * 5))


def draw_card(img, cd, t, accent):
    d = cd.get("dur", 0.8); bg = np.zeros_like(img); bg[:] = 0.03
    # card fades in fast with zoom-blur feel, old frame shows through edges
    words = cd["text"].split(); y = H / 2 - (len(words) - 1) * 125
    for j, wd in enumerate(words):
        txt, acc = parse_star(wd); st = j * 0.07
        if t < st: continue
        p = (t - st) / 0.12
        spr = sprite(txt.upper(), "Anton-Regular.ttf", 230, accent if acc else (245, 240, 232), glow=20 if acc else 0, glow_col=accent, shadow=False)
        blit(bg, spr, W / 2, y, scale=min(1.0, W * 0.9 / spr.shape[1]) * (1.4 - 0.4 * ease_out(p) + 0.05 * t), alpha=min(1, p * 2), blur=max(0, (1 - p) * 6))
        y += 250
    k = min(1, t / 0.06) * (1 - max(0, (t - d + 0.08) / 0.08))
    return img * (1 - k) + bg * k


def draw_cta(dst, text, t, accent):
    p = t / 0.25
    spr = sprite(text.upper(), "Inter-ExtraBold.otf", 64, (255, 255, 255), track=4)
    blit(dst, spr, W / 2, H * 0.12, alpha=min(1, p), scale=1.1 - 0.1 * ease_out(p))


# ================================================================ sound design
def build_sfx(events, dur, path, sr=48000):
    buf = np.zeros(int((dur + 2) * sr), np.float32); r = np.random.default_rng(5)
    def add(x, t, g):
        i = int(t * sr)
        if i < 0: x = x[-i:]; i = 0
        j = min(len(buf), i + len(x));
        if i < len(buf): buf[i:j] += x[:j - i] * g
    def env(n, a, d): tt = np.arange(n) / sr; return np.minimum(1, tt / max(a, 1e-4)) * np.exp(-tt / d)
    def lp(x, k): return np.convolve(x, np.ones(k) / k, "same")
    def noise(n): return r.standard_normal(n).astype(np.float32)
    def boom():
        n = int(1.6 * sr); tt = np.arange(n) / sr
        return np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-tt * 14)) / sr) * np.exp(-tt * 2.6)) * 0.9 + lp(noise(n), 30) * env(n, 0.002, 0.08) * 0.5
    def impact():
        n = int(1.2 * sr); return boom()[:n] * 0.8 + lp(noise(n), 4) * env(n, 0.001, 0.05) * 0.7
    def hit():
        n = int(0.5 * sr); tt = np.arange(n) / sr
        return np.sin(2 * np.pi * np.cumsum(60 + 200 * np.exp(-tt * 30)) / sr) * np.exp(-tt * 9) * 0.8 + lp(noise(n), 3) * env(n, 0.001, 0.03) * 0.6
    def whoosh():
        n = int(0.45 * sr); tt = np.arange(n) / sr; x = noise(n)
        out = np.zeros(n, np.float32); k = 2
        for i0 in range(0, n, 512):   # sweeping band-pass approx: varying moving-average length
            ph = i0 / n; k = int(2 + 28 * abs(ph - 0.75) * 2); out[i0:i0 + 512] = lp(x[max(0, i0 - 64):i0 + 576], k)[64 if i0 else 0:][:len(out[i0:i0 + 512])]
        e = (tt / 0.45) ** 2.2 * np.exp(-((tt / 0.45 - 0.82) ** 2) * 22)
        return out * e * 1.4
    def riser():
        n = int(1.0 * sr); tt = np.arange(n) / sr
        f = 200 * np.exp(tt * 2.2); s = np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.25 + lp(noise(n), 3) * 0.5
        return s * (tt / 1.0) ** 2.5 * 0.7
    def tick():
        n = int(0.06 * sr); return lp(noise(n), 2) * env(n, 0.0005, 0.008) * 0.6
    def shimmer():
        n = int(0.7 * sr); tt = np.arange(n) / sr
        return sum(np.sin(2 * np.pi * f * tt) for f in (1760, 2637, 3520)) / 3 * env(n, 0.005, 0.18) * 0.25
    lib = {"boom": (boom, 0.55), "impact": (impact, 0.6), "hit": (hit, 0.45), "whoosh": (whoosh, 0.35), "riser": (riser, 0.35),
           "tick": (tick, 0.25), "shimmer": (shimmer, 0.18)}
    cache = {}
    for t, k in events:
        if k not in cache: cache[k] = lib[k][0]().astype(np.float32)
        add(cache[k], t, lib[k][1])
    pcm = (np.clip(buf[:int(dur * sr)], -1, 1) * 32767).astype(np.int16)
    base.sh(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-", path], input=pcm.tobytes())


def finish(src, keep, dur, sfx, tv, out, music=None):
    od = os.path.dirname(out); ta = tv.replace(".v.mp4", ".a.wav"); ts = tv.replace(".v.mp4", ".sfx.wav")
    sel = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in keep)
    # broadcast voice chain: denoise, HPF, presence, de-ess-ish, compression
    base.sh(["ffmpeg", "-y", "-v", "error", "-i", src, "-af",
             f"aselect='{sel}',asetpts=N/SR/TB,afftdn=nf=-25,highpass=f=80,equalizer=f=200:t=q:w=1:g=-2,"
             "equalizer=f=3200:t=q:w=1.2:g=3,equalizer=f=7500:t=q:w=2:g=-2,"
             "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=90:makeup=4,alimiter=limit=0.9",
             "-ar", "48000", "-ac", "2", ta])
    build_sfx(sfx, dur, ts)
    inputs = ["-i", tv, "-i", ta, "-i", ts]
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        filt = ("[1:a]asplit=2[v1][v2];[3:a]volume=0.16,afade=t=in:d=0.6,afade=t=out:st=%f:d=1.2[m];"
                "[m][v2]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=350[md];"
                "[v1][2:a][md]amix=inputs=3:normalize=0[mx];" % max(0, dur - 1.2))
    else:
        filt = "[1:a][2:a]amix=inputs=2:normalize=0[mx];"
    filt += "[mx]loudnorm=I=-14:TP=-1.0:LRA=8[a]"
    base.sh(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", filt, "-map", "0:v", "-map", "[a]", "-t", f"{dur:.3f}",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out])
    for f in (ta, ts, tv): os.remove(f)


def render(work, clips_path, fps=30, music=None, only=None, preview=False):
    src = os.path.join(work, "source.mp4"); words = json.load(open(os.path.join(work, "words.json")))["words"]
    od = os.path.join(work, "out"); os.makedirs(od, exist_ok=True)
    for c in json.load(open(clips_path)):
        if only and c["id"] not in only: continue
        keep, dur, sfx, tv = render_clip(src, words, c, od, fps, music, preview)
        out = os.path.join(od, f"clip{c['id']:02d}.mp4"); finish(src, keep, dur, sfx, tv, out, c.get("music", music))
        print("  ->", out, f"{dur:.1f}s", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
    if a[0] == "render":
        only = [int(x) for x in opt("--only").split(",")] if opt("--only") else None
        render(a[1], a[2], int(opt("--fps", 30)), opt("--music"), only, "--preview" in a)
    else:
        print(__doc__)
