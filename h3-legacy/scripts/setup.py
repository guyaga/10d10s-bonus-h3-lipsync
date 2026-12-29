"""One-time setup for h3-lipsync: a venv in ~/.h3-lipsync with SyncNet + MediaPipe + psutil, the SyncNet model and the
MediaPipe face model, then a check of ffmpeg, Node and the API keys.
usage: python setup.py          (safe to run again; skips what is already there)
"""
import os
import shutil
import subprocess
import sys
import urllib.request
import venv
from pathlib import Path

HOME = Path(os.environ.get("H3LS_HOME", Path.home() / ".h3-lipsync"))
VENV = HOME / "venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
SYNC = HOME / "syncnet_python"
MODELS = HOME / "models"


def step(msg):
    print(f"\n== {msg}")


HOME.mkdir(parents=True, exist_ok=True)
step("python venv")
if not PY.exists():
    venv.create(VENV, with_pip=True)
subprocess.run([str(PY), "-m", "pip", "install", "--quiet", "--upgrade", "pip"], check=True)
subprocess.run([str(PY), "-m", "pip", "install", "--quiet", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True)
subprocess.run([str(PY), "-m", "pip", "install", "--quiet", "mediapipe", "opencv-python", "python_speech_features", "scipy", "numpy", "psutil"], check=True)
print("ok", PY)

step("SyncNet (joonson/syncnet_python) + model")
if not SYNC.exists():
    subprocess.run(["git", "clone", "--depth", "1", "https://github.com/joonson/syncnet_python.git", str(SYNC)], check=True)
(SYNC / "data").mkdir(exist_ok=True)
model = SYNC / "data" / "syncnet_v2.model"
if not model.exists():
    urllib.request.urlretrieve("https://www.robots.ox.ac.uk/~vgg/software/lipsync/data/syncnet_v2.model", model)
print("ok", model, f"{model.stat().st_size / 2**20:.0f} MB")

step("MediaPipe face landmarker")
MODELS.mkdir(exist_ok=True)
fl = MODELS / "face_landmarker.task"
if not fl.exists():
    urllib.request.urlretrieve("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task", fl)
print("ok", fl)

step("tools and keys")
for tool in ("ffmpeg", "ffprobe", "node", "npx", "git"):
    print(f"{tool:8s}", "ok" if shutil.which(tool) else "MISSING")
envs = {}
for f in (Path.cwd() / ".env", HOME / ".env"):
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                envs.setdefault(k.strip(), v.strip())
for k in ("MINIMAX_API_KEY", "ELEVEN_API_KEY", "GEMINI_API_KEY"):
    print(f"{k:16s}", "ok" if (os.environ.get(k) or envs.get(k)) else "missing (env var or ~/.h3-lipsync/.env)")
titles = Path.home() / ".claude" / "skills" / "ai-video-titles"
print("ai-video-titles ", "ok" if titles.exists() else "not installed (needed only for karaoke titles)")
print(f"\nDone. SyncNet runs with: {PY} <skill>/scripts/syncmeasure.py clip.mp4 voice.mp3 report.json")
