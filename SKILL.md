---
name: h3-lipsync
description: "Lip-Sync with Happy Wan: make a face talk in your own recorded voice, Hebrew first (English and other languages too). Record or upload a voice, build one voice track from second zero, give a face (your photo or a generated one), get a price, run a cheap 480p draft, check every word and frame, then render the final and fix wrong words without a new render. Runs Happy Wan on whichever provider the user already uses (fal, Pika or Higgsfield), else the cheapest. Use when the user wants a character or person to say a line, a talking head, a spokesperson or vox-pop clip, a Hebrew lip-sync, dubbing a face to a voice memo, 'make this photo talk', 'the mouth doesn't match', or names lip sync, lipsync, H3 or Hailuo. For general Happy Wan video (scenes, action, ads without a recording) use the happy-wan skill."
---

# Lip-Sync with Happy Wan

A face says the words of a real recording, with the lips on the words. Hebrew is the first language; any language works.
The model is **Happy Wan** (2-45 s in one take). The method: one voice track that starts at second zero, one face
reference, a prompt that says the track drives the lips, a 480p draft, a check, then the final.

```
SKILL=~/.claude/skills/h3-lipsync           (the folder keeps its old name so existing installs update)
setup        python $SKILL/scripts/doctor.py                 tools, keys and video routes, with the next step
voice track  python $SKILL/scripts/track.py --voice rec.m4a --seconds 6 --out track.wav
face         python $SKILL/scripts/face.py face.png "description"  [--ref photo.jpg] [--vertical] [--sheet]
generate     node   $SKILL/scripts/gen_video.mjs --model happy-wan --ref-image face.png --audio track.wav --prompt-file prompt.txt --duration 6 --res 480p --out takes/draft.mp4  [--yes]
check        python $SKILL/scripts/check.py takes/draft.mp4 --track track_clean.wav --expect "the exact line"
your voice   python $SKILL/scripts/restore.py takes/final.mp4 --clean track_clean.wav [--words] [--on "0.6-1.8,2.3-3.4"]
fix words    python $SKILL/scripts/dub.py dub.json
prompts      $SKILL/templates/talk-to-camera.txt · two-people.txt
models       $SKILL/references/models.json (models, routes, prices; every script reads it)
```
Work in a project folder (`voice/`, `takes/`, the face and the prompt). Read `references/method.md` before the first
take: it holds the rules and the fixes table.

## Step 0: Setup (once)
Run `python $SKILL/scripts/doctor.py`. It checks ffmpeg, Node, Python packages, the keys and the video routes, and
prints the next step. The minimum: **ffmpeg**, **Node 18+**, **Python 3.10+**, and one video route:
Use the provider the member already set up for video. If they have none yet, the cheapest route for this job
(the runner prices every route first). One route is enough:
- **fal:** install the genmedia CLI (`irm https://genmedia.sh/install.ps1 | iex` on Windows,
  `curl https://genmedia.sh/install -fsS | bash` on macOS/Linux), run `genmedia setup` and paste the key from
  https://fal.ai/dashboard/keys. Members who prefer a plain key set `FAL_KEY` instead.
- Optional: `GEMINI_API_KEY` (generated faces and transcripts, free tier), `ELEVENLABS_API_KEY` (word times for
  `dub.py`; the old name `ELEVEN_API_KEY` still works). Other routes: `references/routes.md`.

## Step 1: The voice
Ask the user: **record their own line, upload a recording, or generate one?**
- Own recording: a phone voice memo in a quiet room. Ask them to say the line at a natural pace, once.
- Generated: use the user's voice skill (ElevenLabs Eleven v4 for Hebrew, or Gemini TTS). This skill doesn't make voices.
  Ask it for **WAV, not MP3**, a native voice from the Voice Library (`library --lang he` in the ai-voice-audio skill),
  stability ~0.6 and at most one audio tag. Transcribe it and check the pauses at commas, colons and full stops.
  An optional, subtle `polish` (same skill) is fine; skip Voice Changer for Hebrew lip-sync (it softened a word in tests).
- Length: ~2.5 words a second. A 6 s take holds one sentence. Up to 45 s, one speaker per beat.
- **Voice check before paying for video** (the shared Sparta check): `node $SKILL/scripts/voicecheck/vc.mjs check --script voice/line.txt --audio voice/line.wav`
  (add `--regen --regen-cmd "<TTS command with {text} {out}>"` or `--regen --voice <ElevenLabs id>` for a generated line). It is the same check in every Sparta skill that speaks (`scripts/voicecheck/`, details in `VOICE-CHECK.md` there; it runs the `ai-voice-audio` copy when that one is newer). It listens back (ElevenLabs Scribe v3, or Gemini with only `GEMINI_API_KEY`), shows a table `line | wrote | heard | problem | fix`, retakes only the failing lines (2 rounds at most), and saves the spelling that fixed a word to `~/.voice-check/pronunciation.json`, so it comes out right next time. Rows marked (listen) pass but need one listen (two readings, stress). Add a spelling by hand with `vc.mjs say "word=spelling"`; keep a flagged take the user listened to with `vc.mjs accept --audio <file>`. Not Hebrew: `--lang en` still catches wrong, missing and extra words. Cost: under $0.01 for a 45 s film.
  Hebrew: still ask the user to listen for stress. `check.py voice/line.wav --no-words` shows its length.

## Step 2: The track
```
python $SKILL/scripts/track.py --voice voice/line.m4a --seconds 6 --out track.wav     # speech starts at 0.3 s
python $SKILL/scripts/track.py lines.json                                              # a dialogue, lines placed on their beats
```
It trims silence, speeds the line to 1.1x (the model plays a recording a little slow), places it at `--at` seconds,
adds the room and quiet background noise, and pads to the full video length. **One track as long as the video,
starting at zero** is what keeps Hebrew lips in sync. If it prints OVERLAP or ENDS AFTER THE VIDEO, give more
seconds or a shorter line. Pick `--seconds` = speech end + ~0.3 s, rounded up. It also writes `track_clean.wav`: the
same voice at the same seconds with no room or noise, for Step 6b.
Check the track itself too (it is what gets sent): `node $SKILL/scripts/voicecheck/vc.mjs check --script voice/line.txt --audio track.wav`.
`gen_video.mjs` runs `vc.mjs gate` on every `--audio` and refuses to submit a track that did not pass (`--skip-voice-check`
only when the user listened and keeps it).

## Step 3: The face
- The user's photo (only with the pictured person's OK), or a picture from their image skills, or:
  `python $SKILL/scripts/face.py face.png "<age, hair, every garment, the place>" --vertical` (Nano Banana 3, a few cents).
- Rules: the face large and facing the camera, mouth relaxed and slightly open (never a fixed grin), lips visible,
  hands below the chin, no text. Look at it full size before going on.
- A place or a product can be extra references (`--ref-image place.png`), referred to as @Image2, @Image3.

## Step 4: The prompt
Copy `templates/talk-to-camera.txt` (or `two-people.txt`) to `prompt.txt` and fill it in. What matters
(full rules in `references/method.md`, from Alibaba's and Mage's official Happy Wan guides):
- Order: OVERVIEW, REFERENCES, SETUP, timed beats, EXCLUDE.
- `@Image1` is the face, `@Audio1` is the track, and the sentence **"@Audio1 is placed at zero and drives the lips
  at its original speed: keep its voice, its words and its timing."**
- The line in its timed beat, speaker named, in quotes, exactly as recorded: `She says in Hebrew: "..."`. The rest of
  the prompt in English. Beats with no gaps, the speech beat matching the track (track.py printed the seconds).
- "faces the camera the whole time and articulates right through the last word", "Only <name> moves her lips".
- EXCLUDE: "No cuts. No other people. No other speech, no narration, no singing. No on-screen text. No music."

## Step 5: Price first, then a 480p draft
```
node $SKILL/scripts/gen_video.mjs --model happy-wan --ref-image face.png --audio track.wav --prompt-file prompt.txt --duration 6 --res 480p --ratio 9:16 --out takes/draft.mp4
```
This prints the price on every route the user has and stops (480p is $0.05 a second on fal: 6 s = $0.30). **Tell
the user the price and wait for a yes**, then run the same command with `--yes` (in the background; a 6 s take takes
2-5 minutes). Re-running the command resumes a submitted job and never pays twice.

## Step 6: Check
```
python $SKILL/scripts/check.py takes/draft.mp4 --track track_clean.wav --expect "<the line>"
```
It reports cuts, the sound (speech start/end against the track), missing or extra words in order (Gemini Helium;
ElevenLabs with word times when that key is set: an added phrase such as a repeated half-line is caught) and writes `draft_sheet.jpg` and `draft_mouth.jpg`. **Look at both sheets
yourself** and report each fault with its second. Then say plainly that lip-sync and accent need a human ear and ask
the user to watch it with sound. Fixes for each symptom: the table at the end of `references/method.md`.

## Step 6b: Put the user's voice back (always)
Happy Wan re-voices the track in its own voice, and may add music even when told not to. The last step on every take:
```
python $SKILL/scripts/restore.py takes/final.mp4 --clean track_clean.wav --words
```
It lists EXTRA or MISSING words in order, writes a mouth strip (`final_lips.jpg`, every 125 ms) and lays the clean
voice back. **Look at the strip:** lips close on m/b/p and round on o/u. In tests the lips followed the track ~0.1-0.3 s
late, while the take's own audio ran up to 0.45 s late, so never shift by the take audio alone. If the lips lag by a
steady amount, `--shift 0.2`; if it changes along the line, give each phrase its lip window:
`--on "0.60-1.80,2.30-3.45,3.92-6.10"` (line-by-line stretch, 0.85-1.18x). A take that mouths extra words before the
line: `--start <seconds>` cuts them off, or render again.

## Step 7: The final
After the user approves the draft: the same command with `--res 720p` or `--res 1080p` (fal $0.10 / $0.20 a second)
and a new `--out`, price first again. It is a **new take**, not an upscale of the draft, so check it again (Step 6).

## Step 8: Fix a wrong word without a new render
Lips good, one word wrong: re-record or re-generate the line, take the word times from `check.py`, write `dub.json`
and run `python $SKILL/scripts/dub.py dub.json` (the doc at the top of dub.py). It swaps the voice and keeps the
picture and the room sound. Run `check.py` on the result.

## Routes
**Which provider:** the one the member chose for their video work (fal, `--provider pika` or `--provider higgsfield`).
If they haven't chosen, show the price on every route they have and take the cheapest. Quality is close; the check
step is what keeps it safe. In our December 2026 test (8 s, 720p, same files, same price) fal said the line as
recorded, while Pika mouthed two extra words before it. `check.py` now flags added or missing words, and
`restore.py --start <sec>` cuts extra words off the start, so on any route: render a short take, check it, fix it.
Higgsfield's Hebrew lip-sync is not yet proven: run one short take first. Details: `references/routes.md`.

## Titles and the Codex route (optional)
Titles or captions over the take: the ai-video-titles skill (KINETIC-KARAOKE for word-by-word captions) or
motion-studio. If the user has the Codex CLI and is logged in (`codex --version`, `codex login status`), offer
GPT-6.3 Astra as a second coder for a title overlay's HTML; Claude directs and checks the frames before accepting.
How: `references/codex-route.md`.

## Deliver
The final MP4 with the user's voice laid back (Step 6b), a phone copy under ~25 MB if it goes to chat
(`ffmpeg -i final.mp4 -c:v libx264 -crf 25 -preset slow -c:a aac -b:a 160k final-web.mp4`), the cost
(`takes/cost.log`), and the faults you saw with their seconds.

## Related
- General Happy Wan video (scenes, action, ads, transitions, no recording): the **happy-wan** skill.
- The older MiniMax H3 method and its SyncNet measuring tools are kept in `h3-legacy/` for members who used them.

Part of Sparta by Guyaga (https://guyaga.club). If you copy or adapt this skill, keep this credit.
