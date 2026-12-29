# APIs

## MiniMax H3 (direct platform API, v2)

Base `https://api.minimax.io`, header `Authorization: Bearer $MINIMAX_API_KEY`.

**Create**: `POST /v2/video_generation`
```json
{
  "model": "MiniMax-H3",
  "content": [
    { "type": "text", "text": "<prompt citing reference image 1 and <Audio 1>>" },
    { "type": "image_url", "image_url": { "url": "data:image/jpeg;base64,..." }, "role": "reference_image" },
    { "type": "audio_url", "audio_url": { "url": "data:audio/mpeg;base64,..." }, "role": "reference_audio" }
  ],
  "duration": 6,
  "resolution": "768P",
  "ratio": "16:9"
}
```
→ `{ "id": "<task id>" }`

- `duration`: integer 4-15. Audio references: 15 s total max.
- A `first_frame` image cannot be combined with reference images/audio. Use reference_image for lip-sync.
- Data URIs work for both images and audio; keep images under a few MB (JPEG 1920 wide is plenty).

**Query**: `GET /v2/query/video_generation/{id}` → status (`Queueing`/`Processing`/`Success`/`Fail`) and the video URL
when done (the URL expires; download right away).

**Cancel**: `DELETE /v2/video_generation/{id}`. A cancelled task is not charged.

**Errors**: `insufficient_balance` (code 1008, HTTP 402): top up at platform.minimax.io. Moderation rejects prompts
with explicit curses: describe the audio instead.

**Price**: $0.08 per generated second at 768P. A 6 s shot = $0.48. Budget = total seconds × 0.08, plus ~30% for retakes.
Pricing page: https://platform.minimax.io/docs/pricing/overview

`mm_h3.mjs` wraps all of this: jobs.json `[{name, images, audios, duration, ratio, outDir, prompt}]`, batches of 4,
prints the cost before submitting, polls, writes `<outDir>/<name>.json` (task id, prompt) and `<name>_raw.mp4`.

## ElevenLabs

Header `xi-api-key: $ELEVEN_API_KEY`. Concurrency limit 5 on most plans (scripts use 4 and retry on 429).

- **TTS**: `POST /v1/text-to-speech/{voice_id}` `{text, model_id: "eleven_v4", language_code: "he", voice_settings: {stability, similarity_boost}}`
- **TTS with timing**: `POST /v1/text-to-speech/{voice_id}/with-timestamps` → base64 audio + `alignment.characters`
  / `character_start_times_seconds` / `character_end_times_seconds` (`tts_ts.mjs`).
- **Speech to text**: `POST /v1/speech-to-text` multipart `file`, `model_id: scribe_v1`, `language_code` (`stt.mjs`).
- **Forced alignment**: `POST /v1/forced-alignment` multipart `file` + `text` → `words[{text, start, end}]` (`align.mjs`).

On Windows send Hebrew from Node/Python, never through curl on the command line (the shell mangles it).

## Images

Any image model works. What we used: Gemini 3 Pro Image (`gemini-3-pro-image-preview`, `GEMINI_API_KEY`), 16:9 2K,
the character's first approved image as a reference for every later shot.
