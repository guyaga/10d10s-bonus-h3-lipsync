# The lip-sync method in full

Happy Wan lip-syncs a face to a recording you give it. These are the rules behind each step, from tested takes and
from the two official prompting guides (Alibaba Model Studio's Happy Wan guide and Mage's Happy Wan guide).

## How the model treats your recording
- It **re-performs** the recording: the words, their order and the timing stay, the sound of the voice is its own
  version. So the output has the model's audio, not yours. Always put your voice back with `restore.py`
  (track.py writes the clean voice for it); `dub.py` is for replacing a wrong word with a new recording.
- The lips follow your track more closely than the model's own audio. Measured on an 8 s Hebrew take on fal: lips
  0.1-0.3 s behind the track, the re-voiced audio 0.45 s behind it and shorter in the pauses, plus a music bed
  that "No music" did not stop. Judge sync from the mouth strip, not from the take's sound.
- Silence at the very start of a short clip is ignored, so the speech starts ~0.3 s in (track.py does this).
- One mixed track for several people works as well as one track per person. Keep it to ONE audio reference.
- **Tell it what the recording is for.** A recording can be taken four ways: voice colour only, the words and delivery,
  the track itself, or music. For lip-sync to your own voice always write the third:
  "@Audio1 is placed at zero and drives the lips at its original speed: keep its voice, its words and its timing."

## The voice
- **Your own recording** is the best: a phone voice memo in a quiet room is enough. Any format ffmpeg reads works.
- **A generated voice**: use the voice skill you have (ElevenLabs `eleven_v4` handles Hebrew; Gemini TTS has a free
  tier). For Hebrew ElevenLabs: `language_code: "he"`, stability 0.3-0.5, similarity 0.85.
- **Speed 1.1 before the video model** (track.py does it): the model plays a recording slightly slow. If it still
  feels slow, record it quicker and cut pauses over ~0.3 s, rather than speeding up more.
- **Length:** about 2.5 spoken words a second. A 6 s take holds one sentence of ~12 words. At most 8 words a line
  when several people talk. Leave 0.3-0.5 s of air at the end of the video after the last word.
- Use a cloned voice of a real person only with that person's OK.

## Hebrew
- Write the prompt in English and quote only the spoken line in Hebrew, naming the language: `She says in Hebrew: "..."`.
- Full nikud only on a doubtful word, then transcribe the recording (check.py). If nikud makes it worse, go back.
- Transcribers can't hear stress. A word can pass every check and still be stressed on the wrong syllable. Ask the
  user to listen to that word.
- A comma or question mark inside a short line matters: it needs ~0.3 s of pause in the recording.
- Check every line for slang before recording. Never translate a famous English line word for word: ask what an
  Israeli teenager would hear in it.

## The face reference
- The face takes a large part of the picture, facing the camera, eyes to the lens (both guides).
- Mouth relaxed and slightly open, never a fixed grin (a grin sticks for the whole take).
- No moustache over the lips, no hands near the mouth, no readable text in the frame.
- A **member's own photo** works (with that person's OK). A generated face: `scripts/face.py` (Nano Banana 3) or the
  image skills. A longer take, or a person seen from the side, does better with a three-panel sheet (`face.py --sheet`).
- A place or product can be its own reference image (@Image2, @Image3). Places are empty, with no people in them.

## The prompt
Order (Alibaba's advanced structure): **Overview, Reference mapping, Setup, timed beats, Exclusions**. Templates are in
`templates/`.
- **Labels:** `@Image1`, `@Image2` … and `@Audio1`, counted per type in upload order (the official label; "Image 1"
  also worked in our tests). Give every reference one job and say it.
- **Time ranges control the seconds.** They follow each other with no gaps and can be written to 0.1 s
  (`0.3-5.9s`). Put each spoken line inside the beat where it is spoken, with the speaker named and the line in quotes,
  exactly as recorded, even though the recording is attached.
- Name what is quiet: "Only she moves her lips", "the other listens, mouth closed".
- "She faces the camera the whole time and articulates right through the last word": without it the last word fades.
- **Exclusions** hold what you don't want, plus what stays: "No music. No other speech, no narration, no singing."
  Without "no other speech" the model may add words.
- Camera for talking heads: "Close-up, slow push in" for one person; "Medium two-shot, camera static" for two.
- Two people talking at the same moment does not work (it queues them). One speaker per beat.

## Draft, then final
- **Draft at 480p** ($0.05 a second on fal, a 6 s take is $0.30). Judge lip-sync, face and words on the draft.
- The final at 720p or 1080p is a **new take**, not a sharper copy of the draft. Run it with the same files and prompt,
  and check it again the same way.
- 2-45 s per take. A 45 s take takes about 16 minutes; 6-10 s takes 2-5 minutes.

## Judging a take (check.py, then your own eyes)
In this order, each fault with its second:
1. The face against the reference (both sheets, full size).
2. Cuts: none in a talking take.
3. Every word: the take's transcript against the line (`--expect`). Missing, extra or repeated words.
4. The last word: is it spoken and on the lips?
5. Speech start and end against your track (`--track`): more than ~0.5 s off means the lips lead or lag.
6. Extra sounds or music.
Then say plainly that lip-sync and accent need a human ear and ask the user to listen.

## Fixing
| Symptom | Fix |
|---|---|
| A wrong or mispronounced word, lips fine | `dub.py`: replace the voice, keep the picture. No new render. |
| An extra or repeated word | Shorten the line, add "No other speech", render again |
| The last word is missing | "articulates right through the last word", 0.5 s more video after it |
| Lips start late | Move the speech start later in the track (`--at 0.5`) so the model has a beat to start on |
| The face drifts from the reference | A bigger face in the reference, "keep her face exactly as in @Image1" in the beat too |
| A grin or a closed mouth all along | A new reference with the mouth relaxed and slightly open |
| Someone else's lips move | "Only <name> moves her lips", and the listener "mouth closed" in every beat |
| Your voice laid back is a little behind or ahead | `restore.py --shift 0.2`, or `--on` with a lip window per phrase |
| Extra words mouthed before the line | `restore.py --start <s>` to cut them, or render again (seen on Pika) |
Change only what failed and render again; the model has no seed, so every run is a new take.
