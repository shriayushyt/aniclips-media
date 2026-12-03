"""Block Thief checkpoint daemon: every 30 min, upload frames finished since the last checkpoint as a new PRIVATE Kaggle dataset
(shriayu/bt-frames-ckNN). Run beside the render: nohup python -u kaggle_ck.py > /kaggle/working/ck.log 2>&1 &"""
import os, glob, subprocess, time, sys
W = "/kaggle/working"; FR = W + "/frames"
EVERY = float(sys.argv[1]) if len(sys.argv) > 1 else 1800
saved, ck = set(), 0
import kagglehub
while True:
    time.sleep(EVERY)
    new = [f for f in glob.glob(FR + "/*/*.jpg") if f not in saved and os.path.getsize(f) > 0 and time.time() - os.path.getmtime(f) > 20]
    if new:
        ck += 1; d = f"/tmp/ck{ck:02d}"; os.makedirs(d, exist_ok=True)
        open("/tmp/list.txt", "w").write("\n".join(os.path.relpath(f, W) for f in new))
        subprocess.run(f"cd {W} && zip -q0 {d}/frames.zip -@ < /tmp/list.txt", shell=True)
        try:
            kagglehub.dataset_upload(f"shriayu/bt-frames-ck{ck:02d}", d, version_notes="block thief frames checkpoint")
            saved.update(new); print(time.strftime("%H:%M"), f"CHECKPOINT {ck:02d}: {len(new)} frames saved (total {len(saved)})", flush=True)
        except Exception as e:
            ck -= 1; print(time.strftime("%H:%M"), "CHECKPOINT FAILED:", repr(e)[:400], flush=True)
        subprocess.run(f"rm -rf {d}", shell=True)
    if os.path.exists(W + "/bt_kaggle_all.zip"):
        print("render finished; final checkpoint done", flush=True); break
