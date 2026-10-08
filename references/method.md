# Method: rules and the reasons behind them

Each rule here comes from a shot that failed in production: a Hebrew remake of an H3 test, a street vox-pop, a musical,
and two comedy episodes ("Ars Hebrew class": a teacher, a tourist, curses). The reason is given so you can judge cases
the rules do not cover.

## How H3 actually does lip-sync

H3 reference-to-video does not paste a mouth onto your audio. It **re-performs** the line: it watches the audio
reference, then generates a person saying it at its own pace. With a line it finds natural (a short sentence at
moderate pace, in one breath) the performance matches the audio almost frame for frame. With a line it finds
unnatural, it drifts:

- it starts ~0.9-1.2 s late and talks ~20% slower (typical with a slow, foreign-sounding student);
- it merges or garbles a word repeated twice in a row;
- it stops articulating after a pause late in the line (farewells, a punchline after a beat);
- it fails slow syllable-by-syllable delivery on clusters and sibilants (תִּזְ·דַּיֵּן, זיון שכל);
- its own audio track (the clip comes with sound) is what the mouth follows. So when it re-paces, **its own audio is
  synced by definition**, and you can use it instead of yours.

So: write lines it can perform, measure every shot, and when it re-performed, use its audio.

## Script rules

1. **One shot = one speaker, ≤ 7 s of speech, one breath.** Longer lines drift; two speakers in one shot need one
   mixed audio track and per-line times in the prompt, and still fail more often.
2. **No word twice in a row.** "כפרה! כפרה עליך" came back as one merged word. Rewrite: "כפרה עליך, אחי!".
3. **No end-after-pause.** "...ביי. [beat] כפרות" failed four takes in a row. Farewells go on an end card as voice-over,
   or flow straight out of the sentence with no pause.
4. **Slow syllables only on simple open syllables.** בֶּן·זוֹ·נָה, כַּ·פָּ·רָה, סַח·תֵּין work. Clusters and sibilant runs fail when
   slowed: teach those word by word ("תִּזְדַּיֵּן ... יָא ... זִיּוּן שֵׂכֶל") or at normal pace.
5. **Nikud** on every word whose pronunciation is the point. ElevenLabs reads unvocalised slang wrong surprisingly often.
6. **Pace.** Speed of speech matters to the viewer: 1.1× (build.mjs `speed: 1.1`) on a slow talker keeps sync and reads
   livelier. Do not try to get speed from TTS tags alone.
7. **Formats that work:** teacher → student's mistake (red ✗) → correction (green ✓) → "in the field" example;
   street interviews (one person per shot); one-liners to camera; a sung line per shot (musical), from a Suno stem
   cut to ≤ 15 s.

## Voice rules (ElevenLabs v4)

- `eleven_v4`, `language_code: "he"`, stability 0.3-0.5. Tags in square brackets steer delivery.
- Character timing: `tts_ts.mjs` writes the start time of every character. Use it to place syllable pauses.
- TTS "..." only gives 0.2-0.3 s. For a syllable lesson insert real silences of 0.4-0.8 s at the syllable boundaries
  (`insert_gaps.mjs`), then check with `silencedetect`.
- A foreign student: an English voice reading a transliteration ("Ben zona") with `lang: en`. A deliberate mistake is
  written phonetically as it should sound.
- Read every file back with `stt.mjs`. If Scribe cannot hear the word, neither will the viewer, and H3 won't sync it.

## Image rules

- Face large and in the upper half of the frame. H3 keeps the framing; a small face gives a small, mushy mouth.
- Facing the camera. Three-quarter is OK; profile is not.
- Mouth slightly open in a neutral speaking shape. A grin in the reference stays on the face all shot.
- No mustache on speakers. It hid the lips of a vox-pop man and SyncNet could not find the mouth.
- Hands below the chin, nothing in front of the mouth, no readable text.
- Same identity across shots: generate every image with the character's first approved image as reference.
- 16:9 for everything in a 16:9 piece. Do not mix ratios.

## Prompt rules (details and templates in prompts.md)

- Say the scene and character are "exactly as in reference image 1".
- Give the timing of each syllable or word and of every silent window, from the TTS alignment.
- Add "never repeats a word", "faces the camera the whole time", "keeps articulating right through the last word".
- Never write curses in the prompt; moderation rejects or softens the job. Refer to "the expression in <Audio 1>".
- An action toward something ("points at the board") turns the character away. Ask for "points with the thumb over
  his shoulder while facing the camera".
- Write prompts out in full in the job script. Never regex-edit prompts (a decimal "1.7s" broke a replacement).

## The production loop

1. Script → voices → read back → images.
2. One test shot of the hardest line before the batch (about $0.5-1).
3. Batch in groups of 4 (`mm_h3.mjs`); watch the cost line it prints.
4. Gate every shot (`gate.mjs`), look at the frames.
5. Fix the cause (SKILL.md table). Regenerate only what failed, with a changed line or prompt, not just a new seed.
6. Edit with `vdelay` from SyncNet, then re-measure the final segments: the correction's direction must be confirmed.
7. Titles, overlay-only render, composite, deliver with the sync table and the cost.

## Things that did not work

- Gemini / VLM lip-sync scores: confidently wrong in both directions. Use SyncNet.
- "Correcting" by a pause-lag model of where H3 should pause: the corrections were mis-sized and applied backwards.
  Only SyncNet-measured offsets, verified on the final segment, are safe.
- Rerolling the same failing line: a line H3 can't perform fails at any seed. Change the line.
- Rendering titles with the plate inside Chrome on a busy machine: ran the PC out of memory. Render the overlay only.
