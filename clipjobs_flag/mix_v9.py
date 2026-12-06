"""Audio: original VO lines (loud, the star) + Red Sex (Re-Strung) bed that ducks under VO and slams at the drop.
Writes remo/public/mix.wav"""
import json, subprocess, os, numpy as np
P = json.load(open(os.path.join(os.path.dirname(__file__), 'plan.json')))
SR = 48000; N = int(P['end'] * SR)
def load(src, t, dur):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-t', str(dur), '-i', src, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
def fade(x, a=0.03, b=0.08):
    n = len(x); fa = int(a * SR); fb = int(b * SR)
    x[:fa] *= np.linspace(0, 1, fa)[:, None]; x[n-fb:] *= np.linspace(1, 0, fb)[:, None]; return x
vo = np.zeros((N, 2), np.float32); env = np.zeros(N, np.float32)
G = dict(json.loads(os.environ.get('VOG', '{"0": 1.5, "1": 1.4, "2": 1.15, "5": 1.5, "6": 1.4}')))
ST = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stems')
STEM = {'AnniversaryTrailer': ('trail', 18.3), 'Livestream_MCUDoomReveal': ('host', 36.0)}
INS = float(os.environ.get('INS', '0.12'))
for i, (src, a, b, at) in enumerate(P['vo']):
    key = os.path.basename(src).split('.')[0]
    if key in STEM:
        nm, o = STEM[key]
        x = load(f'{ST}/{nm}_voc.flac', a - o, b - a)
        y = load(f'{ST}/{nm}_ins.flac', a - o, b - a); n = min(len(x), len(y)); x = x[:n] + INS * y[:n]
    else:
        x = load(src, a, b - a)
    x = fade(x) * float(G.get(str(i), 1.0))
    s = int(at * SR); e = min(N, s + len(x)); vo[s:e] += x[:e-s]; env[s:e] = 1
# song: drop of song lands on drop_out
S0 = P['song_drop'] - P['drop_out']
song = load(P['song'], S0, P['end'])[:N]
song = np.pad(song, ((0, N - len(song)), (0, 0)))
# filtered (lowpass) music under the dialogue intro, opens fully on the action peak and at the drop (fedgratis-style)
from scipy.signal import butter, sosfiltfilt
lp = sosfiltfilt(butter(4, 1000, 'low', fs=SR, output='sos'), song, axis=0).astype(np.float32) * 1.25
t_ = np.arange(N) / SR
opn = np.zeros(N, np.float32)
for a, b in P.get('open', [[0, 1.8], [15.4, 18.1], [23.0, 99]]): opn[(t_ >= a) & (t_ < b)] = 1
opn = np.convolve(opn, np.ones(int(0.08 * SR)) / int(0.08 * SR), mode='same')
song = song * opn[:, None] + lp * (1 - opn[:, None])
# duck envelope: under VO -> low, else bed; before drop the bed sits lower (dialogue intro), after drop full
t = np.arange(N) / SR
k = int(0.12 * SR); envs = np.convolve(env, np.ones(k) / k, mode='same')
SEG = P.get('music_gain', [[0, 1.8, 0.8], [1.8, 15.4, 0.5], [15.4, 18.1, 1.45], [18.1, 23.0, 0.5], [23.0, 99, 0.85]])
base = np.zeros(N, np.float32)
for a, b, v in SEG: base[(t >= a) & (t < b)] = v
base = np.convolve(base, np.ones(int(0.15 * SR)) / int(0.15 * SR), mode='same')
duck = np.where(t < P['drop_out'], 0.17, 0.30)
g = base * (1 - envs) + duck * envs
# silence gap 0.25 s right before the drop (tension), then slam
for a, b in P.get('gaps', []) + [[P['drop_out'] - 0.28, P['drop_out']]]:
    gap = (t > a) & (t < b); g[gap] *= 0.05   # hard audio cut (silence) before a hit
# fade out song at end
g *= np.clip((P['end'] - t) / 1.4, 0, 1)
mix = vo * 1.0 + song * g[:, None]
SFX = '/mnt/project-files/clipper/sfx/'
for f, at, gain in P.get('sfx', []):
    x = load(SFX + f, 0, 6) * gain; s = int(at * SR); e = min(N, s + len(x)); mix[s:e] += x[:e-s]
for i, (src, a, b, at) in enumerate(P['vo']):
    s, e = int(at * SR), int((at + b - a) * SR)
    rv = np.sqrt((vo[s:e] ** 2).mean()); rm = np.sqrt(((song * g[:, None])[s:e] ** 2).mean())
    print('VO%d voice/music %.1f dB' % (i, 20 * np.log10(rv / rm)))
os.makedirs('/home/user/remo/public', exist_ok=True)
tmp = '/tmp/mix_raw.f32'; mix.astype(np.float32).tofile(tmp)
# 2-pass linear loudnorm to -14 LUFS
args = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', tmp]
r = subprocess.run(['ffmpeg', '-v', 'info', *args, '-af', 'loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
js = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = f"loudnorm=I=-14:TP=-1.2:LRA=20:linear=true:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']},alimiter=limit=0.93:level=false"
subprocess.run(['ffmpeg', '-v', 'error', '-y', *args, '-af', af, '-ar', str(SR), '/home/user/remo/public/mix.wav'], check=True)
print('mix ok, input I', js['input_i'])
