---
name: h3-lipsync
description: Make lip-synced AI videos with MiniMax H3, where characters talk, argue, teach or sing and every word lands on their lips. Covers the whole pipeline - script rules that H3 can actually sync, character images, ElevenLabs voices with per-syllable timing, H3 reference-to-video with an audio reference, an objective SyncNet + MediaPipe + forced-alignment gate on every shot, fixes for each failure type, a low-memory edit and karaoke titles. Hebrew-first (works for any language). Use it whenever the user wants a talking-head, dialogue, sketch, lesson, vox-pop, musical or any AI video where a person speaks to camera and the mouth must match the audio, mentions MiniMax H3, Hailuo, lip sync, lipsync, "the mouth doesn't match", dubbing a character, or making an AI character talk in Hebrew - even if they don't say "lip sync" explicitly.
---

# H3 Lip-Sync

A proven method for lip-synced AI video with **MiniMax H3**. It was built across four productions (a Hebrew remake of
an H3 test, a street vox-pop, a musical and a two-episode comedy series) and it encodes every failure we hit and how
we fixed it. The core idea: **H3 does good lip-sync only for lines it can perform, and you only know a shot is good
after you measure it.** So the method is: write for H3, generate, measure every shot objectively, fix the cause.

```
script (H3 rules) → voices (ElevenLabs v4, char timing, real pauses) → images (face rules)
  → H3 reference-to-video (<Audio 1> + timed prompt) → GATE (SyncNet + H3-audio transcript + frames)
  → fix the cause → edit (offset / warp / trim) → titles (karaoke, overlay render) → deliver
```

`SKILL=~/.claude/skills/h3-lipsync`. Work in a project folder; scripts take paths as arguments.

## Step 0: Setup (once per machine)

```bash
python $SKILL/scripts/setup.py          # venv + SyncNet + MediaPipe model in ~/.h3-lipsync; checks keys and ffmpeg
```
Keys (env vars or a `.env` in the project folder): `MINIMAX_API_KEY` (MiniMax platform, pay-as-you-go),
`ELEVEN_API_KEY` (voices, transcription, forced alignment), `GEMINI_API_KEY` (images via the image skill of your choice).
Tools: ffmpeg, Node 18+, Python 3.10+. Cost: H3 is **$0.08 per second** of 768P video; audio references are free.

## Step 1: Write for H3 (the most important step)

Most failures are decided here, before anything is generated. Read `references/method.md` for the full rules and the
reasons; the short version:

- **One shot = one speaker, ≤ 7 s of speech, one breath.** Short, moderate-pace sentences.
- **Never the same word twice in a row** ("כפרה! כפרה עליך" → "כפרה עליך, אחי!"). H3 merges or garbles repeats.
- **No line that ends after a pause** (a farewell, a punchline after a beat). H3 stops articulating after a late
  pause. Put farewells on an end card as voice-over, or make them flow straight from the sentence.
- **Slow syllable-by-syllable only on simple open syllables** (בֶּן·זוֹ·נָה, כַּ·פָּ·רָה). Clusters (תִּזְ·דַּיֵּן) and
  sibilant-heavy phrases (זיון שכל) fail when slowed: teach those word by word or at normal pace.
- Vowel marks (nikud) on every word whose pronunciation matters.
- Comedy formats that sync well: teacher → student mistake → correction → real-life use; street interviews; one-liners
  to camera. Two people in one frame works only with one audio track and per-line timing in the prompt.

## Step 2: Voices

```bash
node $SKILL/scripts/tts.mjs jobs.json                       # batch: [{voice, text, out, lang?, stability?}]
node $SKILL/scripts/tts_ts.mjs <voiceId> "<text>" out.mp3   # + out.align.json: start time of EVERY character
node $SKILL/scripts/insert_gaps.mjs in.mp3 out.mp3 "2.88:0.4,3.70:0.4"   # real pauses at syllable boundaries
node $SKILL/scripts/stt.mjs out.mp3                         # read it back: is the Hebrew right?
```
- ElevenLabs **Eleven v4**, Hebrew with `language_code: he`. Audio tags (`[slowly]`, `[furious]`) steer delivery.
- For syllable lessons: get character timing, then insert **0.4–0.8 s** silences at each boundary (TTS "..." gives only
  0.2–0.3 s). Verify with `ffmpeg -af silencedetect=n=-38dB:d=0.25`.
- A foreign character (a tourist) = an English voice reading a transliteration with `lang: en`.

## Step 3: Character images

Generate with any image skill (Nano Banana / gpt-image), using the main character's first image as the identity reference.
The face rules (each one cost a re-roll): **face large in the upper half of the frame** (wide shots make H3 shrink the
face) · **facing the camera** · **mouth open in a neutral speaking shape, never a fixed grin** (the grin sticks) · **no
mustache** on anyone who speaks (it hides the lips) · **hands below the chin** · no readable text in frame. A shot that
is too wide can be fixed by cropping the reference image tighter before generation.

## Step 4: Generate with H3

```bash
node $SKILL/scripts/mm_h3.mjs jobs.json        # [{name, images:[jpg], audios:[mp3], duration, ratio:"16:9", outDir, prompt}]
node $SKILL/scripts/mm_fetch.mjs outDir name=taskId ...      # download finished tasks (if the poller was stopped)
node $SKILL/scripts/mm_fetch.mjs --cancel taskId ...         # cancel a running task (DELETE) - no charge
```
- Use **reference-to-video**: the image as `reference_image`, the voice as `reference_audio`, cited in the prompt as
  `<Audio 1>`. A first-frame image cannot be combined with references. Audio references total ≤ 15 s; duration is an
  integer ≤ 15 = ceil(audio + 0.4).
- Prompt templates are in `references/prompts.md`: keep the character/scene "exactly as in reference image 1", give the
  **timing of each syllable and every silent window** ("the audio is SILENT from 2.9s to 3.3s and his mouth is fully
  closed and still"), "never repeats a word", "faces the camera the whole time", "articulating right through the last word".
- **Never write curses in the prompt** (moderation). Say "the expression in <Audio 1>" and give timings instead.
- Write prompts out in full in a script. A regex edit that broke on "1.7s" once sent two jobs with the wrong prompt.

## Step 5: The gate (every shot, before the edit)

```bash
~/.h3-lipsync/venv/bin/python $SKILL/scripts/syncmeasure.py clip.mp4 voice.mp3 report.json   # Windows: ~/.h3-lipsync/venv/Scripts/python.exe
node $SKILL/scripts/gate.mjs clip.mp4 voice.mp3 "<exact text>"     # runs everything below and prints PASS / fix
```
Read `references/qc.md` for how to read the numbers. In short:
- **SyncNet** (calibrated: shifting a clip 240 ms moves the reading exactly 6 frames). Whole-clip offset in frames
  (1 frame = 40 ms; positive = mouth after sound) and confidence, plus 2-second sliding windows. **Pass: |offset| ≤ 1–2
  frames and every window with confidence ≥ ~2.** Confidence below ~2 means "no match" (the mouth is not saying it).
- **Transcript of H3's own audio track**: catches added, repeated or garbled words ("ביי כפ-- ביי כפרות").
- **Frames**: a strip at the syllable pauses, plus a contact sheet. You catch what no metric sees: a hand over the
  mouth, the character turning away, a held grin. **Do not trust Gemini/VLM lip-sync scores**: they failed in both directions.

## Step 6: Fix the cause, not the seed

| Symptom | Cause | Fix |
|---|---|---|
| Confidence < 2 only with our audio, but ≥ 4 with H3's own audio | H3 re-performed the line at its own pace (often starts ~1 s late, ~20% slower) | **Use H3's own audio** (it is synced by definition), trim to the speech start |
| Low confidence even with H3's audio, in one region | that part is unsayable for H3 (slow clusters, repeats, end-after-pause) | Trim at a clean word boundary (forced alignment), or rewrite the line and regenerate |
| Character turns away / hand over mouth | prompt asked for an action toward something | "faces the camera the whole time", "points with the thumb over the shoulder", hands below chin |
| Steady offset of 1–3 frames | normal H3 drift | `vdelay` in the edit (hold the first frame): mouth ahead of sound → delay the video |
| Offset that grows along the shot | rhythm drift | `warp_anchors.mjs` (stretch the video between SyncNet window anchors, 0.8–1.25×) |
| Face too small | wide framing | Crop the reference tighter and regenerate, or punch in (`crop`) in the edit |

Check a correction's **direction** by re-measuring the final segment. A correction applied backwards made a whole cut "completely unsynced" once.

## Step 7: Edit and titles

```bash
node $SKILL/scripts/build.mjs timeline.json out.mp4     # per shot: dur, tail, ss, vdelay, crop, hold, speed, fadeOut, noNorm
```
- Lay the clean voice on the clip at the offset measured by `find_offset.mjs` (normally 0). Put the music, if any, under it.
- `speed: 1.1` on a shot speeds video and audio together and keeps sync (good for slow talkers).
- Titles: the **ai-video-titles** skill (#07 KINETIC-KARAOKE). The pill lands on each word at its forced-alignment time,
  plus stamps and tape strips. See `references/edit-and-titles.md` for the low-memory way:
  `scripts/assemble.mjs` builds the plate, the global word timing and the spec, then you render **only the overlay** as a PNG
  sequence (`render_guarded.py`, 1 worker, memory guard), and `composite.mjs` lays it over the plate with ffmpeg.
- English lines inside Hebrew captions need LTR groups (assemble.mjs does it).

## Deliver
Final MP4 (1920×1080, -16 LUFS), a phone copy under ~25 MB, and a per-shot sync table (offset, confidence) in your
message. Note the cost: total H3 seconds × $0.08.

## Reference files
- `references/method.md`: all rules with the reasons and the production history behind them. Read before writing a script.
- `references/prompts.md`: prompt templates (talk to camera, syllable lesson, word-by-word, correction, foreign student,
  two-person, field scene, singing).
- `references/qc.md`: SyncNet/MediaPipe/alignment: setup, calibration, thresholds, reading windows, the decision tree.
- `references/api.md`: MiniMax v2 API (content array, roles, limits, cancel, pricing), ElevenLabs endpoints.
- `references/edit-and-titles.md`: build.mjs keys, assembling with titles, overlay-only render, memory guard.
