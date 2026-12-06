"""Cut + clean + grade every shot of plan.json into remo/public/shots/NN.mp4 (1080x1920, 30 fps).
- cover: inpaint burned-in captions in that y band (no crop / zoom)
- grade: pull saturation toward refs (~0.36-0.42), gentle filmic contrast"""
import json, subprocess, sys, os, numpy as np, cv2
P = json.load(open(os.path.join(os.path.dirname(__file__), 'plan.json')))
OUT = '/home/user/remo/public/shots'; os.makedirs(OUT, exist_ok=True)
W, H, FPS = P['W'], P['H'], P['fps']
SAT = float(os.environ.get('SAT', '0.72')); CON = float(os.environ.get('CON', '1.04'))

def read(src, t, dur):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(t), '-t', str(dur + 0.2), '-i', src, '-vf', f'fps={FPS},scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (W * H * 3)
    return np.frombuffer(raw[:n * W * H * 3], np.uint8).reshape(n, H, W, 3)

def cover(f, band):
    y0, y1 = int(band[0] * H), int(band[1] * H)
    b = f[y0:y1].copy(); bg = cv2.medianBlur(b, 21)
    diff = np.abs(b.astype(np.int16) - bg.astype(np.int16)).max(2)
    mk = (diff > 24).astype(np.uint8) * 255
    mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((15, 31), np.uint8)); mk = cv2.dilate(mk, np.ones((19, 19), np.uint8))
    fx = cv2.inpaint(b, mk, 9, cv2.INPAINT_TELEA)
    g = np.ones((y1 - y0, 1, 1), np.float32); r = max(1, int((y1 - y0) * 0.3)); g[:r, 0, 0] = np.linspace(0, 1, r); g[-r:, 0, 0] = np.linspace(1, 0, r)
    f[y0:y1] = (b * (1 - g) + fx * g).astype(np.uint8)
    return f

def grade(f):
    x = f.astype(np.float32) / 255
    l = x @ np.array([0.114, 0.587, 0.299], np.float32)
    x = l[..., None] + (x - l[..., None]) * SAT          # desaturate toward luma
    x = 0.5 + (x - 0.5) * CON                             # gentle contrast
    x = np.clip(x, 0, 1); x = x * x * (3 - 2 * x) * 0.25 + x * 0.75  # soft s-curve
    return np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8)

only = set(int(a) for a in sys.argv[1:])
for i, s in enumerate(P['shots']):
    if only and i not in only: continue
    n = int(round(s['dur'] * FPS)) + 2
    fr = read(s['src'], s['t'], n / FPS)
    if len(fr) < n: fr = np.concatenate([fr, np.repeat(fr[-1:], n - len(fr), 0)])
    fr = fr[:n]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', f'{OUT}/{i:02d}.mp4'], stdin=subprocess.PIPE)
    for f in fr:
        f = f.copy()
        if s.get('cover'): f = cover(f, s['cover'])
        p.stdin.write(grade(f).tobytes())
    p.stdin.close(); p.wait()
    hs = cv2.cvtColor(grade(fr[len(fr)//2].copy()), cv2.COLOR_BGR2HSV)[..., 1].mean() / 255
    print(i, s['src'].split('/')[-1][:12], s['t'], s['dur'], 'sat %.3f' % hs, flush=True)
