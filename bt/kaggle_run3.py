"""The Block Thief - Kaggle FULL-QUALITY back half (shots b25-b47, 48 spp, every frame) on both T4 GPUs. Output: /kaggle/working/bt_kaggle_b25_b47.zip"""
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
IDS = os.environ.get("IDS", ",".join("b%02d" % i for i in range(25, 48))).split(",")
FR = W + "/frames"
NG = max(1, subprocess.run("nvidia-smi -L", shell=True, capture_output=True, text=True).stdout.count("GPU "))
print("GPUs:", NG, flush=True)
procs = []
PER = int(os.environ.get("PER_GPU", "2"))  # 2 Blender processes per GPU: one renders while the other does CPU prep/save
NP = NG * PER
for k in range(NP):
    g = k % NG
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(g))
    procs.append(subprocess.Popen([B, "-b", "-P", f"{P}/blender/render.py", "--", "--shots", ",".join(IDS[k::NP]), "--out", FR,
                                   "--res", "1080x1920", "--samples", os.environ.get("SAMPLES", "48"), "--step", "1"],
                                  env=env, stdout=open(f"{W}/gpu{g}_{k}.log", "w"), stderr=subprocess.STDOUT))
t0 = time.time()
LIMIT = float(os.environ.get("LIMIT_H", "10.8")) * 3600  # stop before Kaggle's 12 h cap so the zip is saved
while any(p.poll() is None for p in procs):
    time.sleep(300)
    if time.time() - t0 > LIMIT:
        print("time box hit: stopping renders, saving what is done", flush=True)
        for p in procs: p.kill()
        break
    print(f"{(time.time() - t0) / 3600:.2f} h: {len(glob.glob(FR + '/*/*.jpg'))} / 2328 frames", flush=True)
print("render done", [p.returncode for p in procs], flush=True)
sh(f"tail -n 3 {W}/gpu*.log")
sh(f"cd {W} && zip -qr0 {W}/bt_kaggle_b25_b47.zip frames")
for d in ("frames", "blender", "src", "mc_tex", "clips"):
    shutil.rmtree(f"{W}/{d}", ignore_errors=True)
sh(f"ls -la {W}")
