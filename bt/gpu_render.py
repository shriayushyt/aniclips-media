"""The Block Thief - GPU render of every frame NOT already in frames_full (bt/done_full.txt).
Usage:  python gpu_render.py colab   (frames go straight to Google Drive, resumable; renders from the END of the video backwards)
        python gpu_render.py kaggle  (renders from the START forwards; private Kaggle dataset checkpoint every 20 min)
Both platforms walk toward each other, so together they cover the whole list without a fixed split; if one dies the other keeps going.
1080x1920, 48 samples, 60 fps, every frame."""
import os, sys, subprocess, time, glob
PLAT = sys.argv[1] if len(sys.argv) > 1 else "colab"
REF = os.environ.get("BT_REF", "claude/project-thread-sghy0j")
RAW = f"https://raw.githubusercontent.com/shriayushyt/aniclips-media/{REF}/bt"
sh = lambda c: subprocess.run(c, shell=True, check=False)
if PLAT == "colab":
    W = "/content"; FR = "/content/drive/MyDrive/huss_render/blockthief/frames_gpu"
else:
    W = "/kaggle/working"; FR = W + "/frames"
os.makedirs(FR, exist_ok=True)
sh(f"wget -q -O /tmp/bt.zip {RAW}/bt_code.zip && unzip -qo /tmp/bt.zip -d {W}/src")
P = W + "/src/blockthief"
sh(f"test -x {W}/blender/blender || (wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz -O /tmp/b.tar.xz && tar -xf /tmp/b.tar.xz -C {W} && mv {W}/blender-4.2.3-linux-x64 {W}/blender && rm /tmp/b.tar.xz)")
sh("nvidia-smi -L")
sh(f"test -d {W}/mc_tex || python {P}/colab_mc_assets.py {W}/mc_tex")
B = W + "/blender/blender"
done = set(subprocess.run(f"wget -q -O - {RAW}/done_full.txt", shell=True, capture_output=True, text=True).stdout.split())
print("frames already done on the cloud CPU:", len(done), flush=True)
N = {'b01': 75, 'b02': 78, 'b03': 45, 'b04': 96, 'b05': 48, 'b06': 72, 'b07': 54, 'b08': 84, 'b09': 102, 'b10': 42, 'b11': 48, 'b12': 30, 'b13': 84, 'b14': 126, 'b15': 78, 'b16': 108, 'b17': 78, 'b18': 126, 'b19': 66, 'b20': 114, 'b21': 54, 'b22': 42, 'b23': 84, 'b24': 120, 'b25': 57, 'b26': 81, 'b27': 36, 'b28': 36, 'b29': 54, 'b30': 60, 'b31': 42, 'b32': 48, 'b33': 60, 'b34': 60, 'b35': 72, 'b36': 144, 'b37': 84, 'b38': 102, 'b39': 42, 'b40': 48, 'b41': 54, 'b42': 54, 'b43': 114, 'b44': 66, 'b45': 72, 'b46': 60, 'b47': 108}
def ok(f):  # complete JPEG (a frame cut off by a dead session is dropped and re-rendered)
    try:
        if os.path.getsize(f) < 1000: return False
        with open(f, "rb") as h: h.seek(-2, 2); return h.read() == b"\xff\xd9"
    except OSError: return False
for f in glob.glob(FR + "/*/*.jpg"):
    if not ok(f): os.remove(f)
# HARD SPLIT, no overlap: Kaggle (2 GPUs) owns b01-b35, Colab (1 GPU) owns b36-b47. CPU frames in done_full.txt are skipped by both.
SPLIT = os.environ.get("BT_SPLIT", "b36")
# Dec 5: Kaggle kills Blender sessions, so Colab owns everything (b47 backwards); set BT_SPLIT only if Kaggle works again.
order = [s for s in N if s < SPLIT] if PLAT == "kaggle" else [s for s in N if s >= os.environ.get("BT_COLAB_FROM", "b01")][::-1]
STEP = int(os.environ.get("BT_STEP", "2"))  # Dec 5 user: 30fps first (odd frames 1,3,5..), then STEP=1 fills in 60fps
miss = {s: [i for i in range(1, N[s] + 1, STEP) if f"{s}/{i:04d}.jpg" not in done and not os.path.exists(f"{FR}/{s}/{i:04d}.jpg")] for s in order}
miss = {s: m for s, m in miss.items() if m}
tot = sum(len(m) for m in miss.values())
print(PLAT, "| frames to render here:", tot, flush=True)
ngpu = max(1, int(subprocess.run("nvidia-smi -L | wc -l", shell=True, capture_output=True, text=True).stdout.strip() or 1))
NP = ngpu * 2  # 2 Blender processes per GPU keeps the GPU busy while the other one builds/denoises
procs = []
for k in range(NP):
    cmds = [f'{B} -b -P {P}/blender/render.py -- --shots {s} --out {FR} --res 1080x1920 --samples 48 --frames {",".join(map(str, m[k::NP]))}'
            for s, m in miss.items() if m[k::NP]]
    env = dict(os.environ, MC_TEX=W + "/mc_tex", CUDA_VISIBLE_DEVICES=str(k % ngpu))
    procs.append(subprocess.Popen(" ; ".join(cmds) or "true", shell=True, env=env, stdout=open(f"{W}/proc{k}.log", "w"), stderr=subprocess.STDOUT))
    time.sleep(20)
saved, ck, last, t0 = set(), [0], time.time(), time.time()
def checkpoint():
    if PLAT != "kaggle": return  # Colab writes straight into Drive: already safe
    new = [f for f in glob.glob(FR + "/*/*.jpg") if f not in saved and ok(f)]
    if not new: return
    ck[0] += 1; d = f"/tmp/ck{ck[0]:02d}"; os.makedirs(d, exist_ok=True)
    open("/tmp/list.txt", "w").write("\n".join(os.path.relpath(f, W) for f in new))
    sh(f"cd {W} && zip -q0 {d}/frames.zip -@ < /tmp/list.txt")
    try:
        import kagglehub
        kagglehub.dataset_upload(f"shriayu/bt-gpu-ck{ck[0]:02d}", d, version_notes="block thief frames checkpoint")
        saved.update(new); print(time.strftime("%H:%M"), f"CHECKPOINT {ck[0]:02d} saved {len(new)} frames (total {len(saved)})", flush=True)
    except Exception as e:
        ck[0] -= 1; print("CHECKPOINT FAILED (frames NOT backed up):", repr(e)[:300], flush=True)
    sh(f"rm -rf {d}")
while any(p.poll() is None for p in procs):
    time.sleep(120)
    if time.time() - last > 1200: last = time.time(); checkpoint()
    n = sum(1 for f in glob.glob(FR + "/*/*.jpg") if os.path.getsize(f) > 1000)
    h = (time.time() - t0) / 3600
    print(f"{time.strftime('%H:%M')} {h:.2f} h | {n} frames in {FR} | ~{n / max(h, 0.01):.0f}/h", flush=True)
checkpoint()
print("ALL DONE", flush=True)
