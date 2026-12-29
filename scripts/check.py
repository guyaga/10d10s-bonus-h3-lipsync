"""Check a take before anyone watches it: python check.py take.mp4 [--track track.wav] [--expect "the exact line"] [--lang he]

What it does:
  1. Hard cuts: lists every jump cut it finds (a talking take should have none).
  2. Frame sheets: take_sheet.jpg (24 frames over the whole take) and take_mouth.jpg (the middle of the speech, 12 frames,
     cropped to the face area). LOOK AT BOTH full size: face like the reference, mouth moving, no hand over the mouth.
  3. Sound: the take has an audio track, how long and how loud it is, where the speech starts and ends, and with
     --track, the same for your voice track so you can see whether the speech landed at the same seconds.
  4. Words: Gemini Helium transcribes the take's sound (GEMINI_API_KEY); with ELEVENLABS_API_KEY also ElevenLabs Scribe
     with a time for every word (dub.py needs those times). With --expect it lists words that are missing or extra.

Transcribers can't hear stress or accent, and nobody can judge lip-sync from numbers: listen to it and say so.
Model names come from references/models.json. Needs ffmpeg."""
import argparse
import base64
import difflib
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = json.load(open(os.path.join(HERE, "..", "references", "models.json"), encoding="utf-8"))


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def duration(f, stream=None):
    cmd = ["ffprobe", "-v", "error"] + (["-select_streams", stream] if stream else []) + \
          ["-show_entries", "stream=duration" if stream else "format=duration", "-of", "csv=p=0", f]
    try:
        return float(sh(cmd).stdout.split()[0])
    except (ValueError, IndexError):
        return None


def speech_span(f):
    """First and last second with sound above -38 dB, and the integrated loudness."""
    e = sh(["ffmpeg", "-i", f, "-vn", "-af", "silencedetect=n=-38dB:d=0.25,ebur128", "-f", "null", "-"]).stderr
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", e)]
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", e)]
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    d = duration(f)
    first = ends[0] if starts and starts[0] < 0.05 and ends else 0.0
    last = starts[-1] if starts and (not ends or starts[-1] > ends[-1]) else d
    return first, last, float(lufs[-1]) if lufs else None


def sheet(video, out, times, crop=None, cols=6):
    tmp = os.path.splitext(out)[0] + "_tmp"
    os.makedirs(tmp, exist_ok=True)
    for i, t in enumerate(times):
        vf = (crop + "," if crop else "") + "scale=360:-2,drawtext=text='%.1f':x=8:y=8:fontsize=26:fontcolor=yellow" % t
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", vf, f"{tmp}/{i:03d}.png"])
    rows = -(-len(times) // cols)
    sh(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/%03d.png", "-vf", f"tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", out])
    for x in os.listdir(tmp):
        os.remove(os.path.join(tmp, x))
    os.rmdir(tmp)
    print("look at", out)


def gemini_words(wav, lang):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    model = MODELS["defaults"]["vision"]
    ask = ("Transcribe all speech verbatim in its original language (%s), including wrong or invented words. "
           'JSON: {"text": "", "start": seconds, "end": seconds, "mispronounced": [], "other_sounds": "", "music": true/false}' % lang)
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(open(wav, "rb").read()).decode()}},
                                    {"text": ask}]}], "generationConfig": {"responseMimeType": "application/json"}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
    r = json.load(urllib.request.urlopen(req, timeout=180))
    return json.loads(r["candidates"][0]["content"]["parts"][-1]["text"])


def eleven_words(wav, lang):
    key = os.environ.get("ELEVENLABS_API_KEY") or os.environ.get("ELEVEN_API_KEY")
    if not key:
        return None
    b = uuid.uuid4().hex
    body = b""
    for k, v in (("model_id", MODELS["defaults"]["stt"]), ("language_code", lang), ("timestamps_granularity", "word")):
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
    body += open(wav, "rb").read() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", body,
                                 {"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
    return [(w["text"], w["start"], w["end"]) for w in json.load(urllib.request.urlopen(req, timeout=200))["words"] if w["type"] == "word"]


def skel(w):
    """A loose spelling key: no nikud, no punctuation, no final letters, no vav/yod (full and short Hebrew spelling match)."""
    w = "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c))
    w = re.sub(r"[^\w]", "", w).translate(str.maketrans("ךםןףץ", "כמנפצ"))
    return re.sub(r"(?<=.)[וי]", "", w) or w


def norm(s):
    return [w for w in re.sub(r"[^\w\s]", " ", s or "").split() if w]


def word_diff(expect, heard):
    """Missing and extra words IN ORDER: a repeated or added phrase is caught, not only unknown words."""
    want, got = norm(expect), norm(heard)
    sm = difflib.SequenceMatcher(a=[skel(w) for w in want], b=[skel(w) for w in got], autojunk=False)
    missing, extra = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("delete", "replace"):
            missing.append(" ".join(want[i1:i2]))
        if op in ("insert", "replace"):
            extra.append(" ".join(got[j1:j2]) + f" (after word {i1})")
    return missing, extra


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--track")
    ap.add_argument("--expect")
    ap.add_argument("--lang", default="he")
    ap.add_argument("--no-words", action="store_true")
    a = ap.parse_args()
    V, base = a.video, os.path.splitext(a.video)[0]
    D = duration(V)
    if not D:
        sys.exit(f"Cannot read {V}")
    print(f"{V}: {D:.2f} s")

    if "Video:" in sh(["ffprobe", "-i", V]).stderr:
        e = sh(["ffmpeg", "-i", V, "-vf", "select='gt(scene,0.25)',showinfo", "-f", "null", "-"]).stderr
        cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", e)]
        print("hard cuts:", ", ".join(f"{c:.2f}s" for c in cuts) if cuts else "none")

    has_audio = duration(V, "a") is not None or "Audio:" in sh(["ffprobe", "-i", V]).stderr
    if not has_audio:
        print("SOUND: the take has NO audio track")
    else:
        f0, f1, lufs = speech_span(V)
        print(f"sound: speech {f0:.2f}-{f1:.2f} s, loudness {lufs} LUFS")
        if a.track:
            t0, t1, tl = speech_span(a.track)
            if f0 < 0.05 and f1 > D - 0.1:
                print("  the take has sound all the way through (often music the model added): use restore.py to put your voice back")
            print(f"track: speech {t0:.2f}-{t1:.2f} s, loudness {tl} LUFS  ->  start moved {f0 - t0:+.2f} s, end moved {f1 - t1:+.2f} s")
            if abs(f0 - t0) > 0.5 or abs(f1 - t1) > 0.6:
                print("  more than half a second off: lips may lead or lag. Check the mouth sheet, then fix with dub.py or a new take.")

    is_video = "Video:" in sh(["ffprobe", "-i", V]).stderr
    if is_video:
        sheet(V, base + "_sheet.jpg", [0.1 + i * (D - 0.2) / 23 for i in range(24)])
        mid = D / 2
        sheet(V, base + "_mouth.jpg", [max(0, mid - 1.1) + i * 0.2 for i in range(12)], crop="crop=iw*0.6:ih*0.45:iw*0.2:ih*0.15")

    if has_audio and not a.no_words:
        wav = base + "_a.wav"
        sh(["ffmpeg", "-v", "error", "-y", "-i", V, "-vn", "-ac", "1", "-ar", "16000", wav])
        try:
            g = gemini_words(wav, a.lang)
            if g:
                print("GEMINI:", json.dumps(g, ensure_ascii=False))
                if a.expect:
                    missing, extra = word_diff(a.expect, g.get("text", ""))
                    print("words missing:", " | ".join(missing) or "none", "|| extra:", " | ".join(extra) or "none")
            else:
                print("GEMINI: skipped (no GEMINI_API_KEY)")
        except Exception as ex:  # noqa: BLE001
            print("GEMINI: failed", str(ex)[:200])
        try:
            w = eleven_words(wav, a.lang)
            print("ELEVEN:", " ".join(f"{x[0]}[{x[1]:.2f}-{x[2]:.2f}]" for x in w) if w else "skipped (no ELEVENLABS_API_KEY)")
            if w and a.expect:
                missing, extra = word_diff(a.expect, " ".join(x[0] for x in w))
                print("ELEVEN words missing:", " | ".join(missing) or "none", "|| extra:", " | ".join(extra) or "none")
        except Exception as ex:  # noqa: BLE001
            print("ELEVEN: failed", str(ex)[:200])
        os.remove(wav)
    print("\nNow look at both sheets yourself, and ask the user to listen: numbers can't judge lip-sync or accent.")


if __name__ == "__main__":
    main()
