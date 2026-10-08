# H3 Lip-Sync: a Claude Code skill

**AI characters that talk, teach, argue and sing, with every word on their lips. Made with MiniMax H3, measured shot by shot.**

![cover](assets/cover.jpg)

H3 makes great lip-sync, but only for lines it can perform, and you only know a shot is good after you measure it.
This skill packs the method from four productions (a Hebrew remake of an H3 test, a street vox-pop, a musical and a
two-episode comedy series) into one pipeline:

1. **Write for H3**: one speaker per shot, up to 7 s, no word twice in a row, no line that ends after a pause
2. **Voices** with ElevenLabs Eleven v4, timing for every letter, real pauses between syllables
3. **Character images** by the face rules (large face, facing the camera, no fixed grin, no mustache)
4. **Generate** with H3 reference-to-video: the image plus the voice as `<Audio 1>` and a prompt with exact timings
5. **The gate**: SyncNet + MediaPipe measure the sync of every shot (offset in frames, confidence, 2 s windows),
   speech-to-text reads what H3 actually said, and the gate prints PASS or the fix
6. **Fix the cause**: H3's own audio when it re-paced the line, a frame offset, a warp, a trim or a rewrite
7. **Edit and titles**: karaoke titles (ai-video-titles #07), rendered as an overlay only so the PC never runs out of memory

> דמויות AI שמדברות, מלמדות, מתווכחות ושרות, וכל מילה יושבת על השפתיים. הסקיל כותב תסריט ש-H3 יודע לסנכרן, מייצר קולות
> ב-ElevenLabs, תמונות דמות לפי חוקי פנים, ומייצר ב-MiniMax H3. כל שוט נמדד ב-SyncNet לפני העריכה, ומה שלא עבר מקבל
> תיקון לפי הסיבה. בסוף עריכה וכתוביות קריוקי בעברית.

## Install

```
Install the h3-lipsync skill from https://github.com/guyaga/10d10s-bonus-h3-lipsync by cloning it to
~/.claude/skills/h3-lipsync, then run python ~/.claude/skills/h3-lipsync/scripts/setup.py (it builds a venv in
~/.h3-lipsync with SyncNet and MediaPipe and downloads the two models) and show me its report: which tools and
which of MINIMAX_API_KEY, ELEVEN_API_KEY and GEMINI_API_KEY I have.
```

Keys (env vars, or a `.env` in the project folder or in `~/.h3-lipsync`):
- `MINIMAX_API_KEY`: MiniMax platform (platform.minimax.io), pay as you go. **$0.08 per second** of 768P video
- `ELEVEN_API_KEY`: voices, speech-to-text, forced alignment
- `GEMINI_API_KEY`: character images (or any image skill)

Tools: ffmpeg, Node 18+, Python 3.10+, git. Titles also need
[ai-video-titles](https://github.com/guyaga/10d10s-bonus-ai-video-titles).

## What it costs

A 60-second episode of 12 shots is about 70-90 generated seconds = **$6-8** in H3, plus retakes (a cancelled task is
free). Voices and transcription are a few cents.

## The scripts

| Script | What it does |
|---|---|
| `setup.py` | one-time venv + SyncNet + MediaPipe + checks |
| `tts.mjs`, `tts_ts.mjs` | ElevenLabs v4 voices, batch and with per-letter timing |
| `insert_gaps.mjs` | real silences between syllables |
| `stt.mjs`, `align.mjs` | what was said, and when each word starts |
| `mm_h3.mjs`, `mm_fetch.mjs` | H3 jobs in batches of 4 with a cost line; download; cancel |
| `syncmeasure.py` | SyncNet offset + confidence + 2 s windows |
| `gate.mjs` | the per-shot verdict and fix |
| `find_offset.mjs`, `warp_anchors.mjs`, `lips.py` | where the voice sits, rhythm fixes, mouth aperture curve |
| `build.mjs` | the edit: vdelay, crop, speed, hold, fades, overlays |
| `assemble.mjs`, `render_guarded.py`, `composite.mjs` | karaoke titles, overlay-only render with a memory guard, final mix |

Full rules and reasons: `references/method.md`. Prompt templates: `references/prompts.md`. How to read the sync
numbers: `references/qc.md`.

Course bonus for 10 Days 10 Skills · Sparta by Guyaga.
