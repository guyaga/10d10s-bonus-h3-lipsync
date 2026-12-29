# QC: measuring lip-sync objectively

## Tools (installed by setup.py into ~/.h3-lipsync)

- **SyncNet** (joonson/syncnet_python, `syncnet_v2.model`): audio-visual sync network. Given a mouth crop sequence
  and an audio track it returns the offset where they match best and a confidence.
- **MediaPipe FaceLandmarker** (`face_landmarker.task`): finds the face each frame to crop the mouth region for SyncNet.
- **ElevenLabs Scribe** (`stt.mjs`): what was actually said in H3's own audio track.
- **ElevenLabs forced alignment** (`align.mjs`): word start/end times for a known text, for trims and captions.
- **find_offset.mjs**: cross-correlates our voice against H3's audio track to find where our line sits in it.

## syncmeasure.py

```
<venv python> scripts/syncmeasure.py clip.mp4 audio.(mp3|wav) report.json
→ {"whole_offset_frames": -1, "whole_conf": 5.2, "min_window_conf": 3.4, "windows": [{"t": 0, "offset": -1, "conf": 5.6}, ...]}
```
- Frames are at 25 fps: 1 frame = 40 ms.
- **Offset sign: positive = mouth comes after the sound.** Negative = mouth ahead of sound.
- Calibration done on our clips: shifting the video 240 ms moved the reading by exactly 6 frames, in the expected
  direction. The tool is right; mistakes came from applying corrections.
- Windows: 2 s sliding windows. One low window locates the bad region.

## Thresholds

| Reading | Meaning |
|---|---|
| \|offset\| ≤ 1-2, conf ≥ 3, every window ≥ 2 | synced. Ship. |
| conf 2-3 | weak; look at the frames of that region |
| conf < ~2 | no match: the mouth is not saying this audio there |
| steady offset 2-4 | fix with vdelay (below) |
| offset changing across windows | rhythm drift: warp_anchors.mjs, or trim |

## gate.mjs decision tree

1. SyncNet with **our** voice. Pass (|off| ≤ 2, conf ≥ 2.5, min window ≥ 2.0) and our voice found in H3's track
   (score ≥ 0.8) → **PASS (our voice)**; apply `vdelay` if offset ≠ 0.
2. Else SyncNet with **H3's own audio**. Pass → **PASS with H3's own audio**: H3 re-paced. Use its audio, trimmed to the
   speech start (`find_offset` gives where the line begins).
3. Else **FAIL**: the low windows show where. Trim at a clean word boundary before the region (forced alignment), or
   rewrite the line and regenerate.

Also read `h3_said` vs `expected`: an added or repeated word fails the shot even when SyncNet is happy.

## Applying an offset

- Offset −N frames (mouth ahead of the sound): delay the video by N × 0.04 s → build.mjs `vdelay: N*0.04` (holds the
  first frame).
- Offset +N (mouth after sound): trim the start of the video by N × 0.04 s (`ss`) or delay the audio.
- **Always re-measure the final segment** (`_segments/NN.mp4` from build.mjs) against its own audio. If the offset grew
  instead of shrinking, the correction went the wrong way.

## Frames: what no metric sees

```
ffmpeg -i clip.mp4 -vf "fps=2,scale=480:-1,tile=6x3" -frames:v 1 sheet.jpg
ffmpeg -ss 2.9 -i clip.mp4 -frames:v 1 pause.jpg        # at each SILENT window: is the mouth closed?
```
Look for: a hand over the mouth, the character turning away, a held grin, a second person talking, text in frame,
identity drift.

## What not to use

Gemini / VLM "is this lip-synced?" scores. In our tests they rated a clearly broken shot 8/10 and a clean shot 4/10.
Use them for content (who is in frame, what happens), not for sync.

## lips.py (optional)

Mouth aperture per frame from MediaPipe. Plotting it against the audio envelope shows syllable timing at a glance
(useful when a syllable lesson looks off but SyncNet is borderline).
