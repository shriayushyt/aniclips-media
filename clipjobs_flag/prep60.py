"""60 fps + HDR prep. For each shot: native-fps frames -> inpaint burned captions -> HDR grade (local contrast, vibrance, crisp sharpen)
-> motion-interpolate to true 60 fps (minterpolate mci) -> remo/public/shots/NN.mp4 with a 0.15 s tail for smooth cut blends.
usage: prep60.py [shot indices...]"""
import json, subprocess, sys, os, numpy as np, cv2
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, 'plan.json')))
OUT = '/home/user/remo/public/shots'; os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920; FPS = 60; TAIL = 0.15
SAT = float(os.environ.get('SAT', '0.78')); LOC = float(os.environ.get('LOC', '0.55')); SHP = float(os.environ.get('SHP', '0.45'))

def native_fps(src):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip()
    a, b = r.split('/'); return float(a) / float(b)

def read(src, t, dur):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-t', str(dur), '-i', src, '-vf', f'scale={W}:{H}:flags=lanczos',
                          '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
    n = len(raw) // (W * H * 3); return np.frombuffer(raw[:n * W * H * 3], np.uint8).reshape(n, H, W, 3)

_LAMA = None
def lama():
    global _LAMA
    if _LAMA is None:
        import torch; torch.set_num_threads(int(os.environ.get('TT', '1')))
        from simple_lama_inpainting import SimpleLama; _LAMA = SimpleLama()
    return _LAMA

def cover(f, band, box=None, smk=None):
    from PIL import Image
    y0, y1 = int(band[0] * H), int(band[1] * H)
    b = f[y0:y1].copy(); bg = cv2.medianBlur(b, 21)
    diff = np.abs(b.astype(np.int16) - bg.astype(np.int16)).max(2)
    mk = (diff > 22).astype(np.uint8) * 255
    mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((15, 31), np.uint8)); mk = cv2.dilate(mk, np.ones((17, 17), np.uint8))
    if smk is not None:  # per-shot static-glyph mask: only the caption letters, not the moving action around them
        mk = smk.copy()
    elif box:  # fixed caption box (catches faint fading subtitles the detector misses)
        bx0, by0, bx1, by1 = box; mk[int(by0 * H) - y0:int(by1 * H) - y0, int(bx0 * W):int(bx1 * W)] = 255
    if mk.max() == 0: return f
    hb = cv2.resize(b, (W // 2, (y1 - y0) // 2), interpolation=cv2.INTER_AREA); hm = cv2.resize(mk, (W // 2, (y1 - y0) // 2), interpolation=cv2.INTER_NEAREST)
    r = np.array(lama()(Image.fromarray(hb[..., ::-1].copy()), Image.fromarray(hm)))[:hb.shape[0], :hb.shape[1], ::-1]
    r = cv2.resize(r, (W, y1 - y0), interpolation=cv2.INTER_CUBIC)
    a = cv2.GaussianBlur(mk.astype(np.float32) / 255, (0, 0), 3)[..., None]
    f[y0:y1] = (b * (1 - a) + r * a).astype(np.uint8)
    return f

def cover_old(f, band):
    y0, y1 = int(band[0] * H), int(band[1] * H)
    b = f[y0:y1].copy(); bg = cv2.medianBlur(b, 21)
    diff = np.abs(b.astype(np.int16) - bg.astype(np.int16)).max(2)
    mk = (diff > 22).astype(np.uint8) * 255
    mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((15, 31), np.uint8)); mk = cv2.dilate(mk, np.ones((21, 21), np.uint8))
    fx = cv2.inpaint(b, mk, 9, cv2.INPAINT_TELEA)
    g = np.ones((y1 - y0, 1, 1), np.float32); r = max(1, int((y1 - y0) * 0.3)); g[:r, 0, 0] = np.linspace(0, 1, r); g[-r:, 0, 0] = np.linspace(1, 0, r)
    f[y0:y1] = (b * (1 - g) + fx * g).astype(np.uint8)
    return f

def hdr(f):
    x = f.astype(np.float32) / 255
    l = x @ np.array([0.114, 0.587, 0.299], np.float32)
    base = cv2.GaussianBlur(l, (0, 0), 28)
    l2 = np.clip(l + LOC * (l - base), 0, 1)                     # local contrast ("HDR" clarity)
    x = x * ((l2 + 1e-3) / (l + 1e-3))[..., None]
    l = x @ np.array([0.114, 0.587, 0.299], np.float32)
    s = np.abs(x - l[..., None]).max(2, keepdims=True)
    vib = SAT + (1 - SAT) * 0.0 + 0.25 * (1 - np.clip(s * 3, 0, 1))  # vibrance: lift dull colours more than loud ones
    x = l[..., None] + (x - l[..., None]) * vib
    x = np.clip(x, 0, 1); x = x * x * (3 - 2 * x) * 0.3 + x * 0.7  # filmic s-curve, deep blacks
    bl = cv2.GaussianBlur(x, (0, 0), 1.1); x = x + SHP * (x - bl)  # crisp sharpen
    return np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8)

def static_mask(fr, band, box):
    y0, y1 = int(band[0] * H), int(band[1] * H)
    bx0, by0, bx1, by1 = box; ry0, ry1, rx0, rx1 = int(by0 * H), int(by1 * H), int(bx0 * W), int(bx1 * W)
    st = np.stack([cv2.cvtColor(x[ry0:ry1, rx0:rx1], cv2.COLOR_BGR2GRAY).astype(np.float32) for x in fr])
    sd, md = st.std(0), np.median(st, 0)
    m = ((sd < 14) & (md > 120)).astype(np.uint8) * 255          # bright + still = burned-in letters
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))                  # include the dark letter shadow
    out = np.zeros((y1 - y0, W), np.uint8); out[ry0 - y0:ry1 - y0, rx0:rx1] = m
    return out

def deline(f, bands):
    mk = np.zeros(f.shape[:2], np.uint8); x = f.astype(np.int16)
    gold = ((x[..., 2] > 90) & (x[..., 1] > 60) & (x[..., 2] > x[..., 0] + 35)).astype(np.uint8)
    for y0, y1 in bands: mk[y0:y1] = gold[y0:y1]
    mk = cv2.dilate(mk * 255, np.ones((5, 5), np.uint8))
    return cv2.inpaint(f, mk, 4, cv2.INPAINT_TELEA)

def job(i):
    s = P['shots'][i]; nf = native_fps(s['src'])
    fr = read(s['src'], s['t'], s['dur'] + TAIL + 0.25)
    n60 = int(round((s['dur'] + TAIL) * FPS))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(nf), '-i', '-',
                          '-vf', ('fps=60' if s.get('interp') == 'dup' else 'minterpolate=fps=60:mi_mode=blend' if s.get('interp') == 'blend' else 'minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'), '-frames:v', str(n60),
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '11', '-pix_fmt', 'yuv420p', f'{OUT}/{i:02d}.mp4'], stdin=subprocess.PIPE)
    smk = static_mask(fr, s['cover'], s['box']) if s.get('box') and s.get('cover') else None
    for f in fr:
        f = f.copy()
        if s.get('cover'): f = cover(f, s['cover'], s.get('box'), smk)
        if s.get('lines'): f = deline(f, s['lines'])
        try: p.stdin.write(hdr(f).tobytes())
        except BrokenPipeError: break
    try: p.stdin.close()
    except BrokenPipeError: pass
    p.wait()
    return i

if __name__ == '__main__':
    idx = [int(a) for a in sys.argv[1:]] or list(range(len(P['shots'])))
    with Pool(int(os.environ.get('JOBS', '4'))) as pool:
        for i in pool.imap_unordered(job, idx): print('done', i, flush=True)
