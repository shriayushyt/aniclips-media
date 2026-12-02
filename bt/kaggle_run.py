"""The Block Thief - Kaggle half (shots b01-b33) on both T4 GPUs. Output: /kaggle/working/bt_kaggle_clips.zip"""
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
IDS = ["b%02d" % i for i in range(1, 34)]
FR = W + "/frames"
NG = max(1, subprocess.run("nvidia-smi -L", shell=True, capture_output=True, text=True).stdout.count("GPU "))
print("GPUs:", NG, flush=True)
procs = []
for g in range(NG):
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(g))
    procs.append(subprocess.Popen([B, "-b", "-P", f"{P}/blender/render.py", "--", "--shots", ",".join(IDS[g::NG]), "--out", FR,
                                   "--res", "1080x1920", "--samples", os.environ.get("SAMPLES", "32")],
                                  env=env, stdout=open(f"{W}/gpu{g}.log", "w"), stderr=subprocess.STDOUT))
t0 = time.time()
while any(p.poll() is None for p in procs):
    time.sleep(300)
    print(f"{(time.time() - t0) / 3600:.2f} h: {len(glob.glob(FR + '/*/*.jpg'))} / 2328 frames", flush=True)
print("render done", [p.returncode for p in procs], flush=True)
sh(f"tail -3 {W}/gpu0.log {W}/gpu1.log")
C = W + "/clips"
os.makedirs(C, exist_ok=True)
for s in IDS:
    d = f"{FR}/{s}"
    if os.path.isdir(d):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "60", "-start_number", "1", "-i", f"{d}/%04d.jpg", "-c:v", "libx264",
                        "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", f"{C}/{s}.mp4"])
sh(f"cd {C} && zip -q0 {W}/bt_kaggle_clips.zip *.mp4")
for d in ("frames", "blender", "src", "mc_tex", "clips"):
    shutil.rmtree(f"{W}/{d}", ignore_errors=True)
sh(f"ls -la {W}")
