"""Check this machine for Lip-Sync with Happy Wan and say what to do next.  python doctor.py
No paid calls. Also runs gen_video.mjs --doctor for the video routes (fal, Pika, Higgsfield) and the Codex check."""
import importlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def line(ok, name, nxt=""):
    print(f"  [{'OK  ' if ok else '----'}] {name}" + ("" if ok else f"  ->  {nxt}"))


print("Lip-Sync with Happy Wan: setup check\n\nTools")
v = sys.version_info
line(v >= (3, 10), f"python {v.major}.{v.minor}", "install Python 3.10 or newer")
ff = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
line(ff, "ffmpeg + ffprobe", "install ffmpeg (https://ffmpeg.org/download.html; Windows: winget install ffmpeg) and reopen the terminal")
node = shutil.which("node")
line(bool(node), "node", "install Node.js 18 or newer from https://nodejs.org")
try:
    importlib.import_module("numpy")
    line(True, "numpy (for dub.py)")
except ImportError:
    line(False, "numpy (for dub.py)", "pip install numpy")

print("\nKeys (env vars)")
line(bool(os.environ.get("GEMINI_API_KEY")), "GEMINI_API_KEY: generated faces (face.py) and transcripts (check.py)",
     "optional, free key at https://aistudio.google.com/apikey; without it use your own photo and listen yourself")
el = os.environ.get("ELEVENLABS_API_KEY") or os.environ.get("ELEVEN_API_KEY")
line(bool(el), "ELEVENLABS_API_KEY: word times for check.py and dub.py", "optional, https://elevenlabs.io/app/settings/api-keys")
print()
sys.stdout.flush()
if node:
    subprocess.run([node, os.path.join(HERE, "gen_video.mjs"), "--doctor"])
print("\nNext: record or pick a voice (WAV is best), then  python track.py --voice <recording> --seconds <length> --out track.wav")
