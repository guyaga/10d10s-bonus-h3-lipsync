"""Build the titles with the ai-video-titles kit and render ONLY the overlay as a PNG sequence, with 1 Chrome worker and
a memory guard (stops the render if free RAM drops below the threshold, so the PC never freezes).
usage: python render_guarded.py <titlesRoot> <NAME> [min_free_gb=1.5]
Needs the ai-video-titles skill (~/.claude/skills/ai-video-titles) and assemble.mjs output in <titlesRoot>.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil  # installed by setup.py

root, name = Path(sys.argv[1]).resolve(), sys.argv[2]
min_free = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
kit = Path.home() / ".claude" / "skills" / "ai-video-titles" / "scripts" / "run_ad.py"
env = dict(os.environ, PYTHONIOENCODING="utf-8", TITLES_ROOT=str(root))

# 1) build the HyperFrames project from the spec (no render)
b = subprocess.run([sys.executable, str(kit), name, "--spec", str(root / "specs" / f"{name}.py")], env=env, cwd=root,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
print((b.stdout + b.stderr).strip().splitlines()[-1] if (b.stdout + b.stderr).strip() else "build: no output")
project = root / "videos" / name.lower().replace("_", "-")
if not (project / "index.html").exists():
    sys.exit(f"build failed, no {project / 'index.html'}")

# 2) overlay-only render, 1 worker, guarded
frames = root / "renders" / f"{name}_frames"
frames.mkdir(parents=True, exist_ok=True)
log = open(root / "renders" / f"{name}_render.log", "w", encoding="utf-8")
cmd = f'npx -y hyperframes@0.8.84 render --fps 24 --workers 1 --format png-sequence -o "{frames}"'
p = subprocess.Popen(cmd, cwd=project, shell=True, stdout=log, stderr=subprocess.STDOUT)
lowest, killed = 99.0, False
while p.poll() is None:
    time.sleep(5)
    free = psutil.virtual_memory().available / 2**30
    lowest = min(lowest, free)
    if free < min_free:
        for c in psutil.Process(p.pid).children(recursive=True):
            c.kill()
        p.kill()
        killed = True
        break
n = len(list(frames.glob("*.png")))
print(f"render {'STOPPED by memory guard' if killed else 'done'}: {n} frames, lowest free RAM {lowest:.1f} GB")
if killed:
    sys.exit("free memory went below the guard: close other apps/sessions and run again")
