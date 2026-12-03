"""(run6: + 30-min checkpoints to private Kaggle datasets) The Block Thief - Kaggle FULL render of every frame not done on the CPU, split frame-by-frame across both T4s (2 procs per GPU) so both GPUs finish together. Output: /kaggle/working/bt_kaggle_all.zip"""
import os, subprocess, time, glob, shutil
W = "/kaggle/working"
sh = lambda c: subprocess.run(c, shell=True, check=False)
sh(f"wget -q -O /tmp/bt.zip https://raw.githubusercontent.com/shriayushyt/aniclips-media/main/bt/bt_code.zip && unzip -qo /tmp/bt.zip -d {W}/src")
P = W + "/src/blockthief"
sh(f"test -d {W}/blender || (wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz -O /tmp/b.tar.xz && tar -xf /tmp/b.tar.xz -C {W} && mv {W}/blender-4.2.3-linux-x64 {W}/blender && rm /tmp/b.tar.xz)")
sh("nvidia-smi -L")
sh(f"python {P}/colab_mc_assets.py {W}/mc_tex")
os.environ["MC_TEX"] = W + "/mc_tex"
B = W + "/blender/blender"
FR = W + "/frames"
# placeholders for frames already done elsewhere (render.py skips existing files); excluded from the zip
sh(f"wget -q -O {W}/done.txt https://raw.githubusercontent.com/shriayushyt/aniclips-media/main/bt/done_b01_b24.txt")
for ln in open(f"{W}/done.txt").read().split():
    os.makedirs(os.path.dirname(f"{FR}/{ln}"), exist_ok=True); open(f"{FR}/{ln}", "a").close()
N = {'b01': 75, 'b02': 78, 'b03': 45, 'b04': 96, 'b05': 48, 'b06': 72, 'b07': 54, 'b08': 84, 'b09': 102, 'b10': 42, 'b11': 48, 'b12': 30, 'b13': 84, 'b14': 126, 'b15': 78, 'b16': 108, 'b17': 78, 'b18': 126, 'b19': 66, 'b20': 114, 'b21': 54, 'b22': 42, 'b23': 84, 'b24': 120, 'b25': 57, 'b26': 81, 'b27': 36, 'b28': 36, 'b29': 54, 'b30': 60, 'b31': 42, 'b32': 48, 'b33': 60, 'b34': 60, 'b35': 72, 'b36': 144, 'b37': 84, 'b38': 102, 'b39': 42, 'b40': 48, 'b41': 54, 'b42': 54, 'b43': 114, 'b44': 66, 'b45': 72, 'b46': 60, 'b47': 108}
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
saved = set(); ck = [0]; last = time.time()
def checkpoint():
    """upload frames finished since the last checkpoint as a new private Kaggle dataset (survives a dead session)"""
    new = [f for f in glob.glob(FR + "/*/*.jpg") if os.path.getsize(f) > 0 and f not in saved]
    if not new: return
    ck[0] += 1; d = f"/tmp/ck{ck[0]:02d}"; os.makedirs(d, exist_ok=True)
    lst = d + "/list.txt"; open(lst, "w").write("\n".join(os.path.relpath(f, W) for f in new))
    subprocess.run(f"cd {W} && zip -q0 {d}/frames.zip -@ < {lst}", shell=True)
    try:
        import kagglehub
        kagglehub.dataset_upload(f"shriayu/bt-frames-ck{ck[0]:02d}", d, version_notes="block thief frames checkpoint")
        saved.update(new); print(f"CHECKPOINT {ck[0]:02d}: saved {len(new)} frames to private dataset bt-frames-ck{ck[0]:02d}", flush=True)
    except Exception as e:
        ck[0] -= 1; print("CHECKPOINT FAILED:", repr(e)[:300], flush=True)
    subprocess.run(f"rm -rf {d}", shell=True)
while any(p.poll() is None for p in procs):
    time.sleep(300)
    if time.time() - last > 1800:
        last = time.time(); checkpoint()
    d = sum(os.path.getsize(f) > 0 for f in glob.glob(FR + "/*/*.jpg")) - done0
    print(f"{(time.time() - t0) / 3600:.2f} h: {d} / {tot} remaining frames done", flush=True)
print("render done", flush=True)
checkpoint()
subprocess.run(f"cd {W} && rm -f bt_kaggle_b01_b24.zip && find frames -type f -size +0 | zip -q0 {W}/bt_kaggle_all.zip -@ && ls -la {W}", shell=True)
