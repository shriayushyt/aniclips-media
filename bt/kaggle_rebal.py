"""Rebalance: split every remaining frame of The Block Thief across both T4s (2 procs per GPU), then zip."""
import os, glob, subprocess, time
W = "/kaggle/working"; P = W + "/src/blockthief"; FR = W + "/frames"; B = W + "/blender/blender"
N = {'b01': 75, 'b02': 78, 'b03': 45, 'b04': 96, 'b05': 48, 'b06': 72, 'b07': 54, 'b08': 84, 'b09': 102, 'b10': 42, 'b11': 48, 'b12': 30, 'b13': 84, 'b14': 126, 'b15': 78, 'b16': 108, 'b17': 78, 'b18': 126, 'b19': 66, 'b20': 114, 'b21': 54, 'b22': 42, 'b23': 84, 'b24': 120, 'b25': 57, 'b26': 81, 'b27': 36, 'b28': 36, 'b29': 54, 'b30': 60, 'b31': 42, 'b32': 48, 'b33': 60, 'b34': 60, 'b35': 72, 'b36': 144, 'b37': 84, 'b38': 102, 'b39': 42, 'b40': 48, 'b41': 54, 'b42': 54, 'b43': 114, 'b44': 66, 'b45': 72, 'b46': 60, 'b47': 108}
subprocess.run("pkill -f blender/render.py", shell=True)
bad = 0
for f in glob.glob(FR + "/*/*.jpg"):  # drop frames cut off by the interrupt
    s = os.path.getsize(f)
    if s > 0:
        with open(f, "rb") as h:
            h.seek(-2, 2)
            if h.read() != b"\xff\xd9": os.remove(f); bad += 1
miss = {s: [i for i in range(1, n + 1) if not os.path.exists(f"{FR}/{s}/{i:04d}.jpg")] for s, n in N.items()}
miss = {s: m for s, m in miss.items() if m}
tot = sum(len(m) for m in miss.values())
print("removed broken:", bad, "| remaining frames:", tot, {s: len(m) for s, m in miss.items()}, flush=True)
NP = 4; procs = []
for k in range(NP):
    cmds = []
    for s, m in miss.items():
        sub = m[k::NP]
        if sub:
            cmds.append(f'MC_TEX={W}/mc_tex CUDA_VISIBLE_DEVICES={k % 2} {B} -b -P {P}/blender/render.py -- --shots {s} --out {FR} --res 1080x1920 --samples 48 --frames {",".join(map(str, sub))}')
    procs.append(subprocess.Popen(" ; ".join(cmds) or "true", shell=True, stdout=open(f"{W}/rebal{k}.log", "w"), stderr=subprocess.STDOUT))
t0 = time.time()
done0 = sum(os.path.getsize(f) > 0 for f in glob.glob(FR + "/*/*.jpg"))
while any(p.poll() is None for p in procs):
    time.sleep(300)
    d = sum(os.path.getsize(f) > 0 for f in glob.glob(FR + "/*/*.jpg")) - done0
    print(f"{(time.time() - t0) / 3600:.2f} h: {d} / {tot} remaining frames done", flush=True)
print("render done", flush=True)
subprocess.run(f"cd {W} && rm -f bt_kaggle_b01_b24.zip && find frames -type f -size +0 | zip -q0 {W}/bt_kaggle_all.zip -@ && ls -la {W}", shell=True)
