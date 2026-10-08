"""Mouth-opening curve from face landmarks (MediaPipe Face Landmarker).
usage: python lips.py <video> <out.csv> [face_index_from_left=0]
Writes time_s, aperture (inner-lip gap / face height), width (mouth corner distance / face width).
"""
import csv
import sys

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

import os
from pathlib import Path

MODEL = str(Path(os.environ.get("H3LS_HOME", Path.home() / ".h3-lipsync")) / "models" / "face_landmarker.task")
video, out = sys.argv[1], sys.argv[2]
which = int(sys.argv[3]) if len(sys.argv) > 3 else 0

opts = vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=MODEL),
    running_mode=vision.RunningMode.VIDEO,
    num_faces=3,
)
lm = vision.FaceLandmarker.create_from_options(opts)
cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
rows, i = [], 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    t_ms = int(i * 1000 / fps)
    res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), t_ms)
    ap = wd = ""
    if res.face_landmarks:
        faces = sorted(res.face_landmarks, key=lambda f: f[1].x)  # left to right by nose tip
        f = faces[min(which, len(faces) - 1)]
        face_h = abs(f[152].y - f[10].y) or 1e-6      # chin to forehead
        face_w = abs(f[454].x - f[234].x) or 1e-6     # cheek to cheek
        ap = abs(f[14].y - f[13].y) / face_h           # inner lips: lower 14, upper 13
        wd = abs(f[291].x - f[61].x) / face_w          # mouth corners
    rows.append((round(i / fps, 4), ap, wd))
    i += 1
with open(out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["t", "aperture", "width"])
    w.writerows(rows)
found = sum(1 for r in rows if r[1] != "")
print(f"frames {len(rows)} fps {fps:.2f} face found in {found}")
