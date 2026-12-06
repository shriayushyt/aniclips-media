"""Foreground (subject) layer with alpha for chosen shots -> remo/public/fg/NN.webm (VP9 alpha), so text can sit BEHIND the subject.
usage: matte.py 21 0 ..."""
import sys, os, subprocess, numpy as np, cv2
sys.path.insert(0, '/mnt/project-files/clipper')
from rembg import new_session, remove
from PIL import Image
SESS = new_session('birefnet-general-lite')
OUT = '/home/user/remo/public/fg'; os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920
for a in sys.argv[1:]:
    i = int(a); src = f'/home/user/remo/public/shots/{i:02d}.mp4'
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    prev = None
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                          '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '18', '-row-mt', '1', '-deadline', 'good', '-cpu-used', '4', f'{OUT}/{i:02d}.webm'], stdin=subprocess.PIPE)
    for k, f in enumerate(fr):
        al = np.asarray(remove(Image.fromarray(f), session=SESS, only_mask=True), np.float32) / 255
        if prev is not None: al = 0.6 * al + 0.4 * prev   # temporal smoothing (less flicker)
        prev = al
        if k == len(fr) // 2: cv2.imwrite(f'/tmp/matte_{i:02d}.jpg', (al * 255).astype(np.uint8)[::4, ::4])
        p.stdin.write(np.dstack([f, (al * 255).astype(np.uint8)]).tobytes())
    p.stdin.close(); p.wait(); print('fg', i, len(fr), flush=True)
