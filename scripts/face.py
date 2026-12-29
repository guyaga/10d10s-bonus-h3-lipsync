"""Make the face reference for a talking video with Nano Banana 3 (needs GEMINI_API_KEY).

  python face.py face.png "a woman in her 40s, short grey curls, green apron over a white shirt, small cafe behind her"
  python face.py face.png "..." --sheet                 three panels: full body, face, side profile (best for longer takes)
  python face.py face.png "..." --ref my_photo.jpg      keep a real person's face (only with that person's OK)
  python face.py face.png "..." --vertical              9:16 instead of 16:9

The face rules that make lip-sync work are built into the prompt: face large and facing the camera, mouth relaxed and
slightly open (never a fixed grin), no moustache covering the lips, hands below the chin, no text in the picture.
Model name comes from references/models.json (image -> nano-banana-3). One 2K image costs a few cents."""
import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = json.load(open(os.path.join(HERE, "..", "references", "models.json"), encoding="utf-8"))

PORTRAIT = ("Photoreal film still of {t}. Head and shoulders, the face large in the upper half of the frame, looking straight "
            "into the camera, mouth relaxed and slightly open as if about to speak, natural expression, no grin. Lips fully "
            "visible, no moustache over the lips, hands below the chin or out of frame. Soft natural light, shallow depth of "
            "field. No text, no logos, no watermark.")
SHEET = ("Character reference sheet in three equal vertical panels separated by thin white lines: left full body standing "
         "facing the camera, feet visible; centre a large head and shoulders portrait facing the camera, mouth relaxed and "
         "slightly open; right a large head and shoulders side profile facing right. The same person in every panel: {t}. "
         "Identical outfit in all panels. Plain light grey studio background, the same soft light. Photoreal. No text.")
KEEP = (" Exactly the real person in the reference photo: same face shape, nose, eyes, skin and hair. Do not beautify, slim "
        "or make younger.")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("text")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--vertical", action="store_true")
    a = ap.parse_args()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("Set GEMINI_API_KEY (free key at https://aistudio.google.com/apikey), or use your own photo as the face.")
    model = MODELS["image"]["nano-banana-3"]["model"]
    prompt = (SHEET if a.sheet else PORTRAIT).format(t=a.text) + (KEEP if a.ref else "")
    parts = [{"inline_data": {"mime_type": mimetypes.guess_type(r)[0] or "image/jpeg",
                              "data": base64.b64encode(open(r, "rb").read()).decode()}} for r in a.ref]
    parts.append({"text": prompt})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"],
                                 "imageConfig": {"aspectRatio": "9:16" if a.vertical else "16:9", "imageSize": "2K"}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
    for attempt in range(3):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=240))
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:300]
            if attempt == 2:
                sys.exit(f"Gemini refused: {e.code} {msg}")
            continue
        imgs = [p for p in r.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                if p.get("inlineData") and not p.get("thought")]
        if imgs:
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            open(a.out, "wb").write(base64.b64decode(imgs[-1]["inlineData"]["data"]))
            print(f"saved {a.out} with {model}. Look at it full size: big face, open relaxed mouth, lips visible.")
            return
        print("no image returned, retrying")
    sys.exit("No image after 3 tries. Change the description (moderation) and run it again.")


if __name__ == "__main__":
    main()
