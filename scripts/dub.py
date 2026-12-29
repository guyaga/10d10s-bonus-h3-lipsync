"""Fix wrong words after the render, without a new video: python dub.py dub.json
Use it when the lips are good but a word sounds wrong. The picture is copied untouched; only the voice is replaced.

dub.json:
  {"video": "takes/final.mp4", "out": "takes/final_fixed.mp4",
   "lines": [{"file": "voice/line1_fixed.wav", "room": "home", "on": [[0.54, 2.10]]},
             {"file": "voice/line2.wav", "room": "home", "split": [1, 3], "on": [[2.60, 2.95], [3.20, 4.40]]}]}

  file   the clean recording of the line (re-record or re-generate the wrong word in it)
  on     start/end seconds of each phrase ON THE LIPS in the video (check.py prints the word times of the take)
  split  how many words of the clean line belong to each phrase (leave out for one phrase)
  room   the same room you used in track.py

Replace every line in a scene, not only the bad one, or the voice changes mid-conversation.
How: the take's sound is split into voice and background (fal demucs, about a cent), each new phrase is fitted to its
lip window (0.88-1.18x speed), the old voice is muted there and the background (knocks, room sound) is kept.
Needs ELEVENLABS_API_KEY (word times of your recordings), FAL_KEY, numpy and ffmpeg. Run check.py on the result: the
words must sit at the same seconds as before, within about 0.1 s."""
import json
import os
import subprocess
import sys
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check import eleven_words  # noqa: E402
from track import ROOMS  # noqa: E402

SR = 48000
STEMS = ["vocals", "drums", "bass", "other"]


def pcm(f, af="anull"):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-af", af, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def fal(url, data=None):
    key = os.environ.get("FAL_KEY")
    if not key:
        sys.exit("dub.py needs FAL_KEY to split the take into voice and background.")
    h = {"Authorization": "Key " + key, "Content-Type": "application/json"}
    req = urllib.request.Request(url, json.dumps(data).encode() if data is not None else None, h)
    return json.load(urllib.request.urlopen(req, timeout=120))


def split_stems(video, workdir):
    if all(os.path.exists(f"{workdir}/{s}.wav") for s in STEMS):
        return
    wav = f"{workdir}/track.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ar", "44100", wav], check=True)
    up = fal("https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3", {"content_type": "audio/wav", "file_name": "track.wav"})
    urllib.request.urlopen(urllib.request.Request(up["upload_url"], open(wav, "rb").read(), {"Content-Type": "audio/wav"}, method="PUT"), timeout=180)
    q = fal("https://queue.fal.run/fal-ai/demucs", {"audio_url": up["file_url"], "model": "htdemucs", "stems": STEMS})
    while fal(q["status_url"])["status"] != "COMPLETED":
        time.sleep(3)
    r = fal(q["response_url"])
    for s in STEMS:
        urllib.request.urlretrieve(r[s]["url"], f"{workdir}/{s}.wav")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    j = json.load(open(sys.argv[1], encoding="utf-8"))
    V = j["video"]
    W = os.path.splitext(V)[0] + "_stems"
    os.makedirs(W, exist_ok=True)
    split_stems(V, W)
    D = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", V],
                             capture_output=True, text=True).stdout)
    L = int(D * SR)
    speech, gate = np.zeros(L, np.float32), np.ones(L, np.float32)
    for ln in j["lines"]:
        tmp = os.path.join(W, "_line.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ln["file"], "-ac", "1", "-ar", "16000", tmp], check=True)
        words = eleven_words(tmp, j.get("lang", "he"))
        if words is None:
            sys.exit("Set ELEVENLABS_API_KEY: dub.py needs the word times of your recording.")
        counts = ln.get("split") or [len(words)]
        if sum(counts) != len(words) or len(counts) != len(ln["on"]):
            sys.exit(f"{ln['file']}: heard {[w[0] for w in words]}; 'split' and 'on' must cover these words")
        n = len(pcm(ln["file"])) / SR
        k, spans = 0, []
        for c in counts:
            spans.append((words[k][1], words[k + c - 1][2]))
            k += c
        for i, ((s, e), (ts, te)) in enumerate(zip(spans, ln["on"])):
            a = 0 if i == 0 else (spans[i - 1][1] + s) / 2
            z = n if i == len(spans) - 1 else (e + spans[i + 1][0]) / 2
            v = min(1.18, max(.88, (e - s) / (te - ts)))
            at = max(0, ts - (s - a) / v + ((te - ts) - (e - s) / v) / 2)
            x = pcm(ln["file"], f"atrim={a:.3f}:{z:.3f},asetpts=PTS-STARTPTS,atempo={v:.4f},apad=pad_dur=0.35,{ROOMS[ln.get('room', 'home')]}")
            x[:500] *= np.linspace(0, 1, 500)
            x[-2000:] *= np.linspace(1, 0, 2000)
            p = int(at * SR)
            m = min(len(x), L - p)
            speech[p:p + m] += x[:m]
            gate[max(0, int((ts - .14) * SR)):int((te + .24) * SR)] = 0
            print(f"{ln['file']} phrase {i + 1} at {at:.2f}s, speed {v:.2f}")
    gate = np.convolve(gate, np.ones(1440) / 1440, "same")
    fit = lambda x: np.pad(x, (0, max(0, L - len(x))))[:L]  # noqa: E731
    bg = sum(fit(pcm(f"{W}/{s}.wav")) for s in STEMS[1:])
    rms = lambda x: np.sqrt(np.mean(x ** 2)) + 1e-9  # noqa: E731
    duck = np.ones(L, np.float32)
    for ln in j["lines"]:  # the background often keeps traces of the old voice: hold it well under the new one
        for ts, te in ln["on"]:
            a, b = max(0, int((ts - .14) * SR)), int((te + .24) * SR)
            duck[a:b] = np.minimum(duck[a:b], min(1, max(.12, rms(speech[a:b]) * .08 / rms(bg[a:b]))))
    duck = np.convolve(duck, np.ones(4800) / 4800, "same")
    mix = speech * .95 + fit(pcm(f"{W}/vocals.wav")) * gate + bg * duck
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", V, "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84:level=false", "-ar", "48000", "-ac", "2",
                    "-c:a", "aac", "-b:a", "256k", j["out"]], input=mix.astype(np.float32).tobytes(), check=True)
    print("wrote", j["out"], "- now run check.py on it: the words must still sit at the same seconds")


if __name__ == "__main__":
    main()
