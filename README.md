# Lip-Sync with Happy Wan: a Claude Code skill

**A face says your recorded words, with the lips on every word. Hebrew first, any language works.**

![cover](assets/cover.jpg)

## At a glance

- **What it makes:** a 2-45 second talking video (MP4) where a face you choose (your photo or a generated one) says a line you recorded or generated, lip-synced word by word.
- **Good for:** making your photo say a Hebrew line from a voice memo; a short spokesperson or café-owner invite for social; a two-person exchange, one line each; fixing one wrong word later without a new render.
- **Models and tools:** Happy Wan on fal, Pika or Higgsfield, ffmpeg. Optional: Nano Banana 3 and Gemini for generated faces and transcripts, ElevenLabs for word timings, the Codex CLI (GPT-6.3 Astra) for title-overlay code.
- **What you need:** ffmpeg, Node.js 18+, Python 3.10+ (`pip install numpy` for word fixes), and one video provider. For fal, the CLI first: `irm https://genmedia.sh/install.ps1 | iex` (Windows) or `curl https://genmedia.sh/install -fsS | bash` (macOS/Linux), then `genmedia setup`; or set `FAL_KEY`. Other routes: `PIKA_API_KEY`, or the Higgsfield CLI. Optional `GEMINI_API_KEY` (free tier) and `ELEVENLABS_API_KEY`. `python scripts/doctor.py` says what is ready.
- **Cost:** a 6 s draft at 480p is about $0.30 on fal ($0.05 a second); 720p is $0.10 a second and 1080p $0.20 a second. A generated face is a few cents. Every run shows the price first and waits for your yes.
- **Time:** 2-5 minutes for a 6-10 s take; a 45 s take takes about 16 minutes.
- **Works with:** happy-wan, ai-voice-audio, gemini-tts, cartesia-hebrew-tts, nano-banano-pro, ai-video-titles.
- **Voice check:** before the voice track is sent to Happy Wan, the voice is heard back and compared with the script (the shared Sparta voice check): a table of written / heard / fix, retakes of only the failing lines, and fixes saved to your pronunciation list for next time. Uses your ElevenLabs key (Scribe) or your Gemini key, under $0.01 a film.
- **Install:** Members: copy the install prompt from the skill's page at guyaga.club. Or by hand: `git clone https://github.com/guyaga/10d10s-bonus-h3-lipsync ~/.claude/skills/h3-lipsync`

## What it makes
A 2-45 second talking video: one person (or two, taking turns) speaking a line you recorded or generated, in a face
you choose, your photo or a generated one. The skill builds the voice track, writes the prompt, shows the price, runs a
cheap 480p draft, checks every word and frame, renders the final, and can swap a wrong word later without a new render.

## What you need
- **Claude Code**, **ffmpeg**, **Node.js 18+**, **Python 3.10+** (`pip install numpy` for word fixes).
- **One video provider account**, the one you already use: fal, Pika or Higgsfield. For fal, install the genmedia CLI and connect it once, or set `FAL_KEY`.
  - Windows (PowerShell): `irm https://genmedia.sh/install.ps1 | iex`, then `genmedia setup`
  - macOS / Linux: `curl https://genmedia.sh/install -fsS | bash`, then `genmedia setup`
  - Key and credit: https://fal.ai/dashboard/keys
- Optional: `GEMINI_API_KEY` (free tier: generated faces and transcripts), `ELEVENLABS_API_KEY` (word times for fixes),
  `PIKA_API_KEY` or the Higgsfield CLI as other video routes (`references/routes.md`).
- **Costs** (fal list prices, December 2026): Happy Wan 480p draft $0.05 a second (a 6 s draft = $0.30), 720p $0.10,
  1080p $0.20. A generated face is a few cents. Every run shows the price first and waits for your yes.

## Install: paste this into Claude Code
```
Install the h3-lipsync skill from https://github.com/guyaga/10d10s-bonus-h3-lipsync by cloning it to
~/.claude/skills/h3-lipsync (or run git pull there if it already exists), then run
python ~/.claude/skills/h3-lipsync/scripts/doctor.py and tell me in plain words what is ready and what I still need.
```

## First requests to try
- "Make my photo say this line in Hebrew" (attach a photo of yourself and a voice memo)
- "Make a café owner invite people in, in Hebrew, 6 seconds, with a generated face and voice"
- "The third word in the take sounds wrong. Fix it without rendering again."
- "Two people talking in a kitchen, 10 seconds, one line each, from my recording"

## How it works
1. **Voice**: your recording (a phone memo is enough) or a generated line from your voice skill.
2. **Track**: `track.py` trims it, speeds it to 1.1x and places it at second zero as one track as long as the video.
3. **Face**: your photo or `face.py` (Nano Banana 3), face large, mouth relaxed.
4. **Prompt**: a template from `templates/`, written to the official Happy Wan guides: `@Image1` is the face,
   `@Audio1` "is placed at zero and drives the lips at its original speed", the line quoted in its timed beat.
5. **Price, then a 480p draft** with `gen_video.mjs`; **check** with `check.py` (cuts, words, timing, frame sheets).
6. **Final** at 720p or 1080p after your OK. `restore.py` lays your own voice back (the model re-voices it) and
   fits it phrase by phrase if the lips drift; `dub.py` replaces a wrong word and keeps the picture.

Models, endpoints and prices live in one file, `references/models.json`. General Happy Wan video (scenes, action, ads
without a recording) is the separate **happy-wan** skill. The older MiniMax H3 method is kept in `h3-legacy/`.

Optional: if you have the Codex CLI and are logged in, Claude can hand title-overlay code to GPT-6.3 Astra and check it
(`references/codex-route.md`). Everything works without it.

---

Made by Guy Aga for **Sparta by Guyaga**, the Hebrew-first AI club at https://guyaga.club. Members get the step-by-step video for this skill, the courses, hourly AI news and the community.
