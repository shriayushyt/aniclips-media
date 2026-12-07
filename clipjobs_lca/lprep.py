"""Footage prep for the LCA edit: native frames -> LaMa caption removal -> HDR -> GOLD grade -> 60 fps.
cards -> public/shots/cA.mp4.. (their own picture window, no zoom); montage -> public/shots/NN.mp4 (full 9:16 + 0.15 s tail).
usage: JOBS=3 TT=1 python3 lprep.py [ids...]   (ids: cA cB cC 0 1 2 ...)"""
import json, os, sys, subprocess, numpy as np, cv2
from multiprocessing import Pool
sys.path.insert(0, '/mnt/project-files/clipjobs/mcoc/flag')
import prep60 as p6
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, os.environ.get('PLAN', 'plan.json'))))
OUT = '/home/user/lca/public/' + P.get('dir', 'u_shots'); os.makedirs(OUT, exist_ok=True)
FPS = 60; TAIL = 0.15
GOLD = float(os.environ.get('GOLD', '0.80'))
TINT = np.array([0.34, 0.68, 1.0], np.float32)          # BGR amber

def gold(f):
    x = f.astype(np.float32) / 255
    l = x @ np.array([0.114, 0.587, 0.299], np.float32)
    t = np.clip(l * 1.08, 0, 1) ** 0.8          # v10: lifted shadows (mask detail)
    g = t[..., None] * TINT
    hi = np.clip((l - 0.62) / 0.38, 0, 1)[..., None]
    g = g + (np.array([0.80, 0.93, 1.0], np.float32) * t[..., None] - g) * hi * 0.45   # highlights -> warm cream
    y = x * (1 - GOLD) + g * GOLD
    y = np.clip(y, 0, 1); y = y * y * (3 - 2 * y) * 0.6 + y * 0.4                       # filmic contrast
    return np.clip(y * 255 + 0.5, 0, 255).astype(np.uint8)

def encode(frames, w, h, nf, n60, out, interp):
    vf = 'fps=60' if interp == 'dup' else 'minterpolate=fps=60:mi_mode=blend' if interp == 'blend' else \
        'minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1'
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(nf), '-i', '-',
                           '-vf', vf, '-frames:v', str(n60), '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', out],
                          stdin=subprocess.PIPE)
    for f in frames:
        try: pr.stdin.write(f.tobytes())
        except BrokenPipeError: break
    try: pr.stdin.close()
    except BrokenPipeError: pass
    pr.wait()

def job(key):
    if key in [a['id'] for a in P.get('alts', [])]:
        s = next(a for a in P['alts'] if a['id'] == key); dur = s['dur']; tail = 0
    elif key == 'g':
        s = P['green']; dur = s['dur']; tail = 0
    elif key.startswith('c'):
        s = next(c for c in P['cards'] if c['id'] == key)
        dur = s['dur']; tail = 0
    else:
        s = P['shots'][int(key)]; dur = s['dur']; tail = TAIL
    nf = p6.native_fps(s['src'])
    fr = p6.read(s['src'], s['t'], dur + tail + 0.25)
    n60 = int(round((dur + tail) * FPS))
    out = []
    for f in fr:
        f = f.copy()
        if s.get('cover') and s.get('white'):
            y0, y1 = int(s['cover'][0] * f.shape[0]), int(s['cover'][1] * f.shape[0]); band = f[y0:y1]
            mk = (band.min(2) > 200).astype(np.uint8) * 255
            mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)); mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
            mk = cv2.dilate(mk, np.ones((19, 19), np.uint8))
            f = p6.cover(f, s['cover'], None, mk)
        elif s.get('cover'): f = p6.cover(f, s['cover'], s.get('box'))
        f = p6.hdr(f) if s.get('nogold') else gold(p6.hdr(f))
        if s.get('crop'): y0, y1 = s['crop']; f = f[y0:y0 + ((y1 - y0) // 2) * 2]
        out.append(np.ascontiguousarray(f))
    h, w = out[0].shape[:2]
    name = key if key[0] in 'cg' else f'{int(key):02d}'
    encode(out, w, h, nf, n60, f'{OUT}/{name}.mp4', s.get('interp'))
    return key

if __name__ == '__main__':
    ids = sys.argv[1:] or [c['id'] for c in P['cards']] + [str(i) for i in range(len(P['shots']))]
    with Pool(int(os.environ.get('JOBS', '3'))) as pool:
        for k in pool.imap_unordered(job, ids): print('done', k, flush=True)
