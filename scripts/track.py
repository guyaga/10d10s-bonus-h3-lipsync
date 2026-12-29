"""Build the voice track Happy Wan lip-syncs to: ONE audio file as long as the video, starting at second zero,
with each line at the second its beat names. This is what keeps Hebrew lips in sync.

One recording (the common case):
  python track.py --voice my_line.m4a --seconds 6 --out track.wav [--at 0.3] [--speed 1.1] [--room home]

Several lines or speakers (a dialogue):
  python track.py lines.json
  {"out": "track.wav", "seconds": 20, "speed": 1.1,
   "lines": [{"file": "v/01.wav", "at": 0.4, "room": "home"}, {"file": "v/02.wav", "at": 4.2, "room": "home"}]}

  --at      where the speech starts, in seconds (default 0.3: a short breath before the first word)
  --speed   1.1 by default: the video model plays a recording slightly slow, so we speed it up first (1.0 = off)
  --room    dry lab street sun bath car hall flat garage home: the same room for everyone in a scene, so
            voices don't sound pasted on (default home). A little quiet background noise is always added.
  --trim    cut silence at the start and end of each recording first (default on; --no-trim turns it off)

Also writes <out>_clean.wav: the same lines at the same seconds and speed, with no room and no noise. That is
the audio to lay back over the finished take (restore.py), because Happy Wan re-voices the track in its own voice.

Prints where every line starts and ends, the free time after it, and OVERLAP when two lines collide.
Needs ffmpeg and ffprobe on PATH. Any input format ffmpeg reads works (wav, mp3, m4a from a phone, ogg)."""
import argparse
import json
import os
import subprocess
import sys

ROOMS = {
    "dry": "anull",
    "lab": "aecho=0.9:0.4:28|52:0.12|0.07,lowpass=f=10500",
    "street": "aecho=0.9:0.35:70|130:0.10|0.05,lowpass=f=10500",
    "sun": "lowpass=f=13000",
    "bath": "aecho=0.9:0.5:22|41|70:0.20|0.13|0.07,lowpass=f=11000",
    "car": "aecho=0.9:0.3:8:0.10,lowpass=f=8500",
    "hall": "aecho=0.9:0.5:50|95|160:0.20|0.13|0.08,lowpass=f=9500",
    "flat": "aecho=0.9:0.35:18|33:0.09|0.05,lowpass=f=12000",
    "garage": "aecho=0.9:0.5:45|90|150:0.16|0.10|0.06,lowpass=f=9500",
    "home": "aecho=0.9:0.4:18|33:0.12|0.07,lowpass=f=11000",
}
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
        "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")
MAX_SECONDS = 45  # Happy Wan takes audio references up to 45 s in total


def seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout)
    except ValueError:
        sys.exit(f"Cannot read {path}. Is it an audio file, and is ffmpeg installed?")


def prepared(path, speed, trim, workdir, i):
    """Trim silence and speed one recording up, so we know its real length before placing it."""
    chain = [TRIM] if trim else []
    if abs(speed - 1) > 1e-3:
        chain.append(f"atempo={speed:.4f}")
    out = os.path.join(workdir, f"_line{i:02d}.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", ",".join(chain) or "anull",
                    "-ar", "48000", "-ac", "1", out], check=True)
    return out


def build(job):
    lines, total = job["lines"], float(job["seconds"])
    if total > MAX_SECONDS:
        sys.exit(f"The video can be at most {MAX_SECONDS} s.")
    end = total - 0.1
    workdir = os.path.dirname(os.path.abspath(job["out"])) or "."
    os.makedirs(workdir, exist_ok=True)
    inputs, filters = [], []
    for i, ln in enumerate(lines):
        if not os.path.exists(ln["file"]):
            sys.exit(f"missing {ln['file']}")
        f = prepared(ln["file"], float(ln.get("speed", job.get("speed", 1.1))), job.get("trim", True), workdir, i)
        room = ln.get("room", job.get("room", "home"))
        if room not in ROOMS:
            sys.exit(f"room must be one of: {' '.join(ROOMS)}")
        inputs += ["-i", f]
        filters.append(f"[{i}:a]{ROOMS[room]},adelay={int(float(ln['at']) * 1000)}:all=1[a{i}]")
        start, stop = float(ln["at"]), float(ln["at"]) + seconds(f)
        nxt = float(lines[i + 1]["at"]) if i + 1 < len(lines) else end
        flag = "  OVERLAP: move the next line later" if nxt < stop else ""
        flag += "  ENDS AFTER THE VIDEO: give more seconds or record it shorter" if stop > end else ""
        print(f"{os.path.basename(ln['file'])}: {start:.2f}-{stop:.2f} s, free after it {nxt - stop:.2f} s{flag}")
    n = len(lines)
    clean = os.path.splitext(job["out"])[0] + "_clean.wav"
    dry = [f"[{i}:a]adelay={int(float(ln['at']) * 1000)}:all=1[c{i}]" for i, ln in enumerate(lines)]
    dry.append("".join(f"[c{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0:duration=longest,apad=whole_dur={total},atrim=0:{total}[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(dry),
                    "-map", "[o]", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le", clean], check=True)
    filters.append(f"anoisesrc=d={end}:c=brown:a=0.012:r=48000,lowpass=f=500[n]")
    filters.append("".join(f"[a{i}]" for i in range(n)) +
                   f"[n]amix=inputs={n + 1}:normalize=0:duration=longest,atrim=0:{end},alimiter=limit=0.85:level=false[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters),
                    "-map", "[o]", "-ar", "48000", "-ac", "1", job["out"]], check=True)
    for i in range(n):
        try:
            os.remove(os.path.join(workdir, f"_line{i:02d}.wav"))
        except OSError:
            pass
    print(f"wrote {job['out']} ({seconds(job['out']):.2f} s, starts at zero). Use it as the only audio reference.")
    print(f"wrote {clean} (the same voice with no room or noise): lay it back over the take with restore.py")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("lines_json", nargs="?")
    ap.add_argument("--voice")
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--out", default="track.wav")
    ap.add_argument("--at", type=float, default=0.3)
    ap.add_argument("--speed", type=float, default=1.1)
    ap.add_argument("--room", default="home")
    ap.add_argument("--no-trim", action="store_true")
    a = ap.parse_args()
    if a.lines_json:
        job = json.load(open(a.lines_json, encoding="utf-8"))
    elif a.voice and a.seconds:
        job = {"out": a.out, "seconds": a.seconds, "speed": a.speed, "room": a.room,
               "lines": [{"file": a.voice, "at": a.at}]}
    else:
        ap.error("give lines.json, or --voice <recording> --seconds <video length>")
    job["trim"] = not a.no_trim and job.get("trim", True)
    build(job)


if __name__ == "__main__":
    main()
