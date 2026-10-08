"""SyncNet lip-sync measurement: whole clip + sliding windows. Run with the venv from setup.py.
usage: python syncmeasure.py <video> <audio> <out.json> [face_index_from_left=0] [win_s=2.0] [step_s=1.0]
Offset is in frames at 25 fps (40 ms each); positive = the mouth moves AFTER the sound. Confidence < ~2 = no match.
Calibrated: delaying the video by 240 ms moves the whole-clip offset by exactly +6 frames.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

HOME = Path(os.environ.get("H3LS_HOME", Path.home() / ".h3-lipsync"))
REPO = HOME / "syncnet_python"
MODEL = HOME / "models" / "face_landmarker.task"
sys.path.append(str(REPO))
from SyncNetInstance import SyncNetInstance  # noqa: E402

video, audio, out = sys.argv[1], sys.argv[2], sys.argv[3]
which = int(sys.argv[4]) if len(sys.argv) > 4 else 0
WIN = float(sys.argv[5]) if len(sys.argv) > 5 else 2.0
STEP = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
work = tempfile.mkdtemp(prefix="h3sync_")

# 1) face box per frame (MediaPipe), smoothed
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=str(MODEL)), running_mode=vision.RunningMode.VIDEO, num_faces=3))
cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
frames, boxes, i = [], [], 0
while True:
    ok, fr = cap.read()
    if not ok:
        break
    h, w = fr.shape[:2]
    res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(i * 1000 / fps))
    if res.face_landmarks:
        f = sorted(res.face_landmarks, key=lambda f: f[1].x)[min(which, len(res.face_landmarks) - 1)]
        xs = [p.x * w for p in f]; ys = [p.y * h for p in f]
        boxes.append([(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(max(xs) - min(xs), max(ys) - min(ys))])
    else:
        boxes.append(boxes[-1] if boxes else [w / 2, h / 2, min(w, h) / 2])
    frames.append(fr)
    i += 1
found = sum(1 for _ in boxes)
b = np.array(boxes)
k = 9
b = np.stack([np.convolve(np.pad(b[:, j], (k // 2, k // 2), mode="edge"), np.ones(k) / k, mode="valid") for j in range(3)], axis=1)

# 2) 224x224 face video at 25 fps + audio
crop_v = os.path.join(work, "crop.avi")
vw = cv2.VideoWriter(crop_v, cv2.VideoWriter_fourcc(*"MJPG"), 25.0, (224, 224))
n_out = int(round(len(frames) / fps * 25.0))
for j in range(n_out):
    src = min(len(frames) - 1, int(round(j / 25.0 * fps)))
    cx, cy, s = b[src]
    s *= 1.35
    fr = frames[src]
    H, W = fr.shape[:2]
    x0, y0, x1, y1 = int(max(0, cx - s / 2)), int(max(0, cy - s / 2)), int(min(W, cx + s / 2)), int(min(H, cy + s / 2))
    vw.write(cv2.resize(fr[y0:y1, x0:x1], (224, 224)))
vw.release()
crop = os.path.join(work, "crop_av.avi")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", crop_v, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-ac", "1", "-ar", "16000", "-shortest", crop], check=True)
dur = n_out / 25.0

# 3) SyncNet, whole clip and windows
net = SyncNetInstance()
net.loadParameters(str(REPO / "data" / "syncnet_v2.model"))
net.eval()


def measure(path, ref):
    opt = types.SimpleNamespace(tmp_dir=os.path.join(work, "tmp"), reference=ref, batch_size=20, vshift=15)
    off, conf, _ = net.evaluate(opt, videofile=path)
    return int(off), float(conf)


whole = measure(crop, "whole")
wins, t = [], 0.0
while t + WIN <= dur + 0.01:
    wf = os.path.join(work, f"w{int(t * 1000)}.avi")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-t", f"{WIN:.3f}", "-i", crop, "-c:v", "mjpeg", "-q:v", "2",
                    "-ac", "1", "-ar", "16000", wf], check=True)
    try:
        o, c = measure(wf, f"w{int(t * 1000)}")
        wins.append({"t": round(t, 2), "offset_frames": o, "conf": round(c, 2)})
    except Exception as e:  # noqa: BLE001
        wins.append({"t": round(t, 2), "error": str(e)[:80]})
    t += STEP
good = [w for w in wins if "conf" in w]
res = {"video": os.path.basename(video), "fps_in": fps, "whole_offset_frames": whole[0], "whole_conf": round(whole[1], 2),
       "min_window_conf": round(min((w["conf"] for w in good), default=0), 2), "windows": wins}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res))
shutil.rmtree(work, ignore_errors=True)
