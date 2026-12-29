"""Put your own voice back over the take, measure the drift, and fit it line by line: 
python restore.py take.mp4 --clean track_clean.wav [--words] [--shift 0.2] [--on "0.6-1.8,2.4-3.4,3.9-6.1"] [--start 1.9]

Happy Wan re-voices the track: the words stay, the voice is its own version (often with music it was told not to add).
This lays the clean voice (track_clean.wav, written by track.py next to track.wav) back over the picture. Do it on
every take: it is the normal last step.

  --words      compare every word time of the take's own audio with your track (ElevenLabs Scribe, ELEVENLABS_API_KEY,
               about a cent) and list EXTRA or MISSING words in order
  --shift S    move your voice S seconds later (negative = earlier). Default 0.
  --on WINDOWS line-by-line stretch: where each phrase is ON THE LIPS ("start-end" per phrase, in take seconds; read them
               from the mouth strip <take>_lips.jpg this script writes). Your voice is split at its pauses into the
               same number of phrases and each one is placed and stretched (0.85-1.18x) to fit its window.
  --start T    cut the first T seconds of the picture (a take that mouths extra words before the line). Windows stay
               in the original take's seconds.
  --room 0.0   keep some of the take's own sound under your voice (0 = only your voice)
  --lufs -16   loudness of the result      --out final.mp4 (default <take>_voice.mp4)

Tested lesson (Dec 2026): the LIPS follow your track more closely than the take's own re-voiced audio, which can run
up to ~0.4 s late against its own mouth. So never shift by the take audio's timing alone; look at the mouth strip:
bilabials (m, b, p) close the lips, "o"/"u" round them. Under ~0.08 s nobody sees it; above ~0.15 s use --on.
Needs ffmpeg and numpy."""
import argparse
import difflib
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SR = 16000
HOP = 160  # 10 ms


def pcm(f, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def envelope(x):
    n = len(x) // HOP
    e = np.sqrt(np.mean(x[:n * HOP].reshape(n, HOP) ** 2, axis=1)) + 1e-6
    e = 20 * np.log10(e)
    e = np.clip(e - np.percentile(e, 95) + 40, 0, 40)  # top 40 dB, so room noise counts as silence
    return e - e.mean()


def offset(take, ref, max_s=1.0):
    a, b = envelope(take), envelope(ref)
    n = max(len(a), len(b))
    a, b = np.pad(a, (0, n - len(a))), np.pad(b, (0, n - len(b)))
    m = int(max_s * SR / HOP)
    scores = [(np.dot(a[max(0, k):n + min(0, k)], b[max(0, -k):n - max(0, k)]), k) for k in range(-m, m + 1)]
    best = max(scores)
    return best[1] * HOP / SR, best[0] / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)


def words_compare(take_wav, clean_wav, shift, lang):
    from check import eleven_words, skel  # noqa: E402
    t, c = eleven_words(take_wav, lang), eleven_words(clean_wav, lang)
    if t is None or c is None:
        print("words: skipped (set ELEVENLABS_API_KEY)")
        return None
    sm = difflib.SequenceMatcher(a=[skel(w[0]) for w in c], b=[skel(w[0]) for w in t], autojunk=False)
    rows = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            rows += [(c[i][0], c[i][1], c[i][2], t[j][1] - shift, t[j][2] - shift) for i, j in zip(range(i1, i2), range(j1, j2))]
        elif op in ("insert", "replace") and j2 > j1:
            print(f"  EXTRA in the take at {t[j1][1]:.2f}-{t[j2 - 1][2]:.2f} s: {' '.join(w[0] for w in t[j1:j2])}")
        if op in ("delete", "replace") and i2 > i1:
            print(f"  MISSING from the take: {' '.join(w[0] for w in c[i1:i2])}")
    if not rows:
        print("words: no word of your track was found in the take")
        return None
    print("word          track      take(-offset)  drift")
    for w, s, e, ts, te in rows:
        print(f"  {w:<12} {s:5.2f}-{e:5.2f}  {ts:5.2f}-{te:5.2f}   {ts - s:+.2f}")
    d = [abs(r[3] - r[1]) for r in rows]
    print(f"drift: mean {np.mean(d):.3f} s, max {max(d):.3f} s over {len(rows)} of {len(c)} words")
    return rows


def voice_phrases(x, sr=SR, gap=0.25):
    """Speech runs in the clean voice: start/end seconds, split where it is quiet for more than `gap` seconds."""
    n = len(x) // HOP
    lv = 20 * np.log10(np.sqrt(np.mean(x[:n * HOP].reshape(n, HOP) ** 2, axis=1)) + 1e-7)
    on = lv > np.percentile(lv, 98) - 30
    runs, s = [], None
    for i, v in enumerate(list(on) + [False]):
        if v and s is None:
            s = i
        elif not v and s is not None:
            runs.append([s * HOP / sr, i * HOP / sr])
            s = None
    out = []
    for r in runs:
        if out and r[0] - out[-1][1] < gap:
            out[-1][1] = r[1]
        elif r[1] - r[0] > 0.06:
            out.append(r)
    return out


def lips_strip(video, out, start, end, fps=8):
    vf = (f"trim={start:.2f}:{end:.2f},setpts=PTS-STARTPTS,fps={fps},crop=iw*0.30:ih*0.42:iw*0.35:ih*0.46,scale=160:-2,"
          f"drawtext=text='%{{eif\\:t*1000+{int(start * 1000)}\\:d}}':x=4:y=4:fontsize=18:fontcolor=yellow,tile=8x{int(-(-(end - start) * fps // 8))}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", vf, "-frames:v", "1", out])
    print(f"look at {out}: the mouth every {1000 // fps} ms (milliseconds in yellow). The crop assumes a centred face.")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--clean", required=True)
    ap.add_argument("--out")
    ap.add_argument("--words", action="store_true")
    ap.add_argument("--shift", type=float, default=0.0)
    ap.add_argument("--on")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--room", type=float, default=0.0)
    ap.add_argument("--lufs", type=float, default=-16)
    ap.add_argument("--lang", default="he")
    a = ap.parse_args()
    V, base = a.video, os.path.splitext(a.video)[0]
    out = a.out or base + "_voice.mp4"
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", V],
                             capture_output=True, text=True).stdout)
    take, clean = pcm(V), pcm(a.clean)
    off, score = offset(take, clean)
    print(f"take audio vs your track: {off:+.2f} s (match {score:.2f}; under 0.5 = other words or added music). "
          "This is the re-voiced audio, not the lips: check the mouth strip before shifting.")
    lips_strip(V, base + "_lips.jpg", 0, min(d, 8))
    if a.words:
        tw, cw = base + "_take16.wav", base + "_clean16.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", V, "-vn", "-ac", "1", "-ar", "16000", tw], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.clean, "-ac", "1", "-ar", "16000", cw], check=True)
        words_compare(tw, cw, 0.0, a.lang)
        for f in (tw, cw):
            os.remove(f)
    phrases = voice_phrases(clean)
    print("your phrases:", ", ".join(f"{p0:.2f}-{p1:.2f}" for p0, p1 in phrases))
    if a.on:
        wins = [[float(t) for t in w.split("-")] for w in a.on.split(",")]
        if len(wins) != len(phrases):
            sys.exit(f"--on has {len(wins)} windows but your voice has {len(phrases)} phrases (listed above)")
        parts, labels = [], []
        for i, ((p0, p1), (w0, w1)) in enumerate(zip(phrases, wins)):
            sp = min(1.18, max(0.85, (p1 - p0) / (w1 - w0)))
            at = max(0.0, w0 - a.start - 0.03 / sp)
            parts.append(f"[1:a]atrim={max(0, p0 - 0.03):.3f}:{p1 + 0.06:.3f},asetpts=PTS-STARTPTS,atempo={sp:.4f},adelay={int(at * 1000)}:all=1[p{i}]")
            labels.append(f"[p{i}]")
            print(f"  phrase {i + 1}: {p0:.2f}-{p1:.2f} -> {w0:.2f}-{w1:.2f} (speed {sp:.2f})")
        voice = ";".join(parts) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{d - a.start:.3f}[v]"
    else:
        sh = a.shift - a.start
        voice = f"[1:a]{'adelay=%d:all=1' % int(sh * 1000) if sh > 0 else 'atrim=start=%.3f,asetpts=PTS-STARTPTS' % -sh if sh < 0 else 'anull'},apad,atrim=0:{d - a.start:.3f}[v]"
    room = f"[0:a]atrim=start={a.start:.3f},asetpts=PTS-STARTPTS,volume={a.room}[r];[v][r]amix=inputs=2:normalize=0:duration=first[m]"
    mix = f"{voice};{room}" if a.room > 0 else voice.replace("[v]", "[m]")
    vid = ["-c:v", "copy"] if not a.start else ["-vf", f"trim=start={a.start:.3f},setpts=PTS-STARTPTS", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", V, "-i", a.clean, "-filter_complex",
                    f"{mix};[m]loudnorm=I={a.lufs}:TP=-1.5:LRA=11,aresample=48000[o]", "-map", "0:v", "-map", "[o]",
                    *vid, "-c:a", "aac", "-b:a", "256k", "-ac", "2", out], check=True)
    print(f"wrote {out}. Watch it with sound: only an ear can judge lip-sync.")


if __name__ == "__main__":
    main()
