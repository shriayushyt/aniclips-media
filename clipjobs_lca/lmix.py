"""LCA audio: the trend song at full, steady level + Doom's original voice lines on top (louder than the music, MCOC rule)
+ a few real SFX on the visual events. Writes /home/user/lca/public/mix.wav"""
import json, subprocess, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, os.environ.get('PLAN', 'plan.json'))))
SR = 48000; N = int(P['end'] * SR)
def load(src, t, dur):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(max(0, t)), '-t', str(dur), '-i', src, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
def fade(x, a=0.04, b=0.12):
    n = len(x); fa = int(a * SR); fb = int(b * SR)
    x[:fa] *= np.linspace(0, 1, fa)[:, None]; x[n - fb:] *= np.linspace(1, 0, fb)[:, None]; return x
ST = '/mnt/project-files/clipjobs/mcoc/flag/stems'
vo = np.zeros((N, 2), np.float32); env = np.zeros(N, np.float32)
VOG = float(os.environ.get('VOG', '1.6'))
for a, b, at in P['vo']:
    x = load(f'{ST}/trail_voc.flac', a - 18.3, b - a)
    x = fade(x) * VOG
    s = int(at * SR); e = min(N, s + len(x)); vo[s:e] += x[:e - s]; env[s:e] = 1
song = load(P['song'], 0, P['end'])[:N]; song = np.pad(song, ((0, N - len(song)), (0, 0)))
t = np.arange(N) / SR
k = int(0.5 * SR); c = np.concatenate([[0], np.cumsum(env)]); idx = np.arange(N)
envs = (c[np.clip(idx + k // 2, 0, N)] - c[np.clip(idx - k // 2, 0, N)]) / k
BED = float(os.environ.get('BED', '0.55'))
g = BED * (1 - float(os.environ.get('DUCK', '0.45')) * envs)       # slow, gentle dip under the voice only
mix = vo + song * g[:, None]
SFX = '/mnt/project-files/clipper/sfx/'
for f, at, gain in P.get('sfx', []):
    x = load(SFX + f, 0, 6) * gain; s = int(at * SR); e = min(N, s + len(x)); mix[s:e] += x[:e - s]
for a, b, at in P['vo']:
    s, e = int(at * SR), int((at + b - a) * SR)
    rv = np.sqrt((vo[s:e] ** 2).mean()); rm = np.sqrt(((song * g[:, None])[s:e] ** 2).mean())
    print('VO@%.2f voice/music %.1f dB' % (at, 20 * np.log10(rv / rm)))
tmp = '/tmp/lca_mix.f32'; mix.astype(np.float32).tofile(tmp)
args = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', tmp]
r = subprocess.run(['ffmpeg', '-v', 'info', *args, '-af', 'loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
js = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.2:LRA=20:linear=true:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
      f":measured_thresh={js['input_thresh']}:offset={js['target_offset']},alimiter=limit=0.93:level=false")
subprocess.run(['ffmpeg', '-v', 'error', '-y', *args, '-af', af, '-ar', str(SR), '/home/user/lca/public/' + P.get('mix', 'mix.wav')], check=True)
print('mix ok, input I', js['input_i'])
