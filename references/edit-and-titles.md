# Edit and titles

## build.mjs (the edit)

```
node scripts/build.mjs timeline.json out.mp4
```
timeline.json: `{ "segments": [ {...}, ... ] }`. Each segment becomes `_segments/NN.mp4` next to the timeline file,
then all are joined with the concat demuxer. 1920×1080, 24 fps, AAC 48 k, loudnorm per segment.

| key | meaning |
|---|---|
| `v` | video file |
| `a` | audio file (the clip itself for H3's own audio, or our voice) |
| `mode` | `"full"` (audio as is) or `"split"` |
| `dur` / `tail` | segment length in source seconds / extra seconds after the audio |
| `ss` | start offset into the source |
| `vdelay` | delay the video by X s, holding the first frame (fixes a negative SyncNet offset) |
| `crop` | `"w:h:x:y"` before scaling to fill (punch in on a small face) |
| `hold` | hold the last frame for X s |
| `speed` | e.g. 1.1: video and audio together (setpts + atempo); `dur` stays in source seconds |
| `fadeOut` | audio+video fade at the end, seconds |
| `noNorm` | skip loudnorm (required for a silent segment: loudnorm returns NaN on silence) |
| `over` | `[{png, from, until, static}]` image overlays (slide-up + fade unless `static`) |

After building, re-measure each `_segments/NN.mp4` with syncmeasure.py against its own audio.

## Shot timing alignment

`warp_anchors.mjs in.mp4 out.mp4 "a:lag,..."` stretches the video between anchors (time:lag in seconds from SyncNet
windows). Keep every local speed in 0.8-1.25×; the last anchor is pinned to the end. Use only when the offset drifts
across windows and trimming is not possible.

## Titles: assemble → overlay render → composite

Needs the **ai-video-titles** skill (adkit, style #07 KINETIC-KARAOKE).

1. **shots.json** (one entry per shot, in order):
```json
[
 {"id": 1, "kind": "card", "video": "intro.mp4", "dur": 3.2, "noNorm": true,
  "card": {"words": [{"w": "אולפן", "t": 0.3}, {"w": "ערסית", "t": 0.8, "big": true}], "tape": "פרק 2", "tapeAt": 1.2}},
 {"id": 2, "kind": "teach", "video": "teach1.mp4", "align": "teach1.align.json", "dur": 5.4, "vdelay": 0.04,
  "label": ["מילה 1", "בֶּן זוֹנָה"], "full": {"text": "בן זונה", "t": 3.6}},
 {"id": 3, "kind": "student", "video": "steve1.mp4", "align": "steve1.align.json", "dur": 3.0, "x": 1.8},
 {"id": 4, "kind": "correct", "video": "fix1.mp4", "align": "fix1.align.json", "dur": 3.4, "ok": 2.2},
 {"id": 5, "kind": "field", "video": "field1.mp4", "align": "field1.align.json", "dur": 4.0, "tag": ["בשוק", "שימוש נכון"]}
]
```
   `align` = forced alignment of the audio that actually plays in that shot, times relative to the shot.
   Optional per shot: `fieldLabel`, `xLabel`, `okLabel` (stamp captions).

2. `node scripts/assemble.mjs <titlesRoot> <NAME> shots.json`
   Builds the plate (`clips/<NAME>.mp4`) with build.mjs, global caption times, `specs/<NAME>.py` (karaoke captions,
   tape labels, kinetic full-word slams, ✗/✓ stamps, cards), `<NAME>_punch.json` (zoom hits) and an empty
   `tracks/<NAME>_vtrack.json`. The spec hides the plate so the render is the overlay only.

3. `<venv python> scripts/render_guarded.py <titlesRoot> <NAME> [min_free_gb]`
   Builds the HyperFrames project with run_ad.py and renders a transparent PNG sequence with **one** Chrome worker,
   checking free RAM every 5 s and stopping the render below the threshold (default 1.5 GB). It never touches other
   processes. If it stops, close apps and rerun.

4. `node scripts/composite.mjs <titlesRoot> <NAME> final.mp4`
   ffmpeg: plate + punch zooms (8%, 0.35 s) + overlay + loudnorm -16 LUFS, then `final_phone.mp4` (~3 Mbps).

### Gotchas

- adkit names elements `e1..eN` in order and caption groups `e{N}g{i}`. assemble.mjs computes the captions id; a
  Latin word inside Hebrew captions gets `direction:ltr` on its group (otherwise "!olleH").
- run_ad expects `tracks/<NAME>_vtrack.json` even with no tracking (assemble writes an empty one).
- Watch the composite once at phone size: a stamp over the mouth or a label over the face means moving it (x/y in the
  spec), not shrinking the face.

## Delivery checklist

- 1920×1080, 24 fps, -16 LUFS; phone copy < 25 MB.
- Per-shot table: shot, audio used (ours / H3's), offset frames, confidence, worst window.
- Cost: total generated seconds × $0.08 (cancelled tasks are free).
