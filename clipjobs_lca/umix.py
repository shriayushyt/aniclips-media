"""Audio: Alvida slowed+reverb as a STEADY bed (song_t0 -> drop on DOOM) + Doom's real voice lines on top (louder than music, MCOC rule) + few SFX.
VO comes from voice_full.flac (separated trailer voice, AnniversaryTrailer timeline)."""
import json, subprocess, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, os.environ.get('PLAN', 'plan.json'))))
SR = 48000; N = int(P['end'] * SR)
def load(src, t, dur):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(max(0, t)), '-t', str(dur), '-i', src, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
def fade(x, a=0.03, b=0.10):
    n = len(x); fa = min(n, int(a * SR)); fb = min(n, int(b * SR))
    x[:fa] *= np.linspace(0, 1, fa)[:, None]; x[n - fb:] *= np.linspace(1, 0, fb)[:, None]; return x
VOF = P.get('vof', os.path.join(HERE, 'voice_full.flac'))
vo = np.zeros((N, 2), np.float32); env = np.zeros(N, np.float32)
VOG = float(os.environ.get('VOG', str(P.get('vog', 1.5))))
for v in P['vo']:
    a, b, at = v[:3]
    x = fade(load(v[3] if len(v) > 3 else VOF, a, b - a)) * VOG
    s = int(at * SR); e = min(N, s + len(x)); vo[s:e] += x[:e - s]; env[s:e] = 1
song = load(P['song'], P['song_t0'], P['end'] + 0.5)
if P['song_t0'] < 0: song = np.concatenate([np.zeros((int(-P['song_t0'] * SR), 2), np.float32), song])
song = song[:N]; song = np.pad(song, ((0, max(0, N - len(song))), (0, 0)))
k = int(0.6 * SR); c = np.concatenate([[0], np.cumsum(env)]); idx = np.arange(N)
envs = (c[np.clip(idx + k // 2, 0, N)] - c[np.clip(idx - k // 2, 0, N)]) / k
BED = float(os.environ.get('BED', '0.65'))
g = BED * (1 - float(os.environ.get('DUCK', '0.30')) * envs)
g[:int(0.25 * SR)] *= np.linspace(0.6, 1, int(0.25 * SR))
mix = vo + song * g[:, None]
SFX = '/mnt/project-files/clipper/sfx/'
for f, at, gain in P.get('sfx', []):
    x = load(SFX + f, 0, 6) * gain; s = int(at * SR); e = min(N, s + len(x)); mix[s:e] += x[:e - s]
fo = int(0.5 * SR); mix[N - fo:] *= np.linspace(1, 0, fo)[:, None]
for v in P['vo']:
    a, b, at = v[:3]
    s, e = int(at * SR), int((at + b - a) * SR)
    rv = np.sqrt((vo[s:e] ** 2).mean()); rm = np.sqrt(((song * g[:, None])[s:e] ** 2).mean())
    print('VO@%.2f voice/music %.1f dB' % (at, 20 * np.log10(rv / rm)))
tmp = '/tmp/u_mix.f32'; mix.astype(np.float32).tofile(tmp)
args = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', tmp]
r = subprocess.run(['ffmpeg', '-v', 'info', *args, '-af', 'loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
js = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.2:LRA=20:linear=true:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
      f":measured_thresh={js['input_thresh']}:offset={js['target_offset']},alimiter=limit=0.93:level=false")
subprocess.run(['ffmpeg', '-v', 'error', '-y', *args, '-af', af, '-ar', str(SR), '/home/user/lca/public/' + P['mix']], check=True)
print('mix ok', P['mix'])
