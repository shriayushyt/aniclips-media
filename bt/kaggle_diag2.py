"""The Block Thief - Kaggle FULL render of every frame not done on the CPU, split frame-by-frame across both T4s (2 procs per GPU) so both GPUs finish together. Output: /kaggle/working/bt_kaggle_all.zip"""
import os, subprocess, time, glob, shutil
W = "/kaggle/working"
sh = lambda c: subprocess.run(c, shell=True, check=False)
sh(f"wget -q -O /tmp/bt.zip https://raw.githubusercontent.com/shriayushyt/aniclips-media/3831d089bdf94b70a2054ca94d59a92971828305/bt/bt_code.zip && unzip -qo /tmp/bt.zip -d {W}/src")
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

print("DIAG2: b08 frame 2 with memory monitor", flush=True)
import threading
def mon():
    while True:
        m = open("/proc/meminfo").read().split("\n"); av = [l for l in m if l.startswith("MemAvailable")][0]
        g = subprocess.run("nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.replace("\n", " | ")
        print("MON", time.strftime("%H:%M:%S"), av, g, flush=True); time.sleep(3)
threading.Thread(target=mon, daemon=True).start()
sh("free -g; nvidia-smi --query-gpu=index,memory.used --format=csv")
env = dict(os.environ, CUDA_VISIBLE_DEVICES="0", MC_TEX=W + "/mc_tex")
p = subprocess.Popen([B, "-b", "-P", f"{P}/blender/render.py", "--", "--shots", "b08", "--out", FR, "--res", "1080x1920", "--samples", "48", "--frames", "2"], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for ln in p.stdout:
    print(ln.rstrip()[:200], flush=True)
print("blender exit", p.wait(), flush=True)
sh("free -g; ls -la " + FR + "/b07 | head")
