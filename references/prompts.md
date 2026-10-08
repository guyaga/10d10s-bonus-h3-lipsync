# Prompt templates for H3 reference-to-video

Every job: `images: [character.jpg]`, `audios: [line.mp3]`, `ratio: "16:9"`, `duration: ceil(audio + 0.4)` (4-15).
Fill the times from the TTS alignment (`tts_ts.mjs` / `align.mjs`). Write each prompt out in full in the jobs file.

## Talk to camera (the default)

```
The man in reference image 1, exactly as in the image: same face, clothes, room and lighting, same framing (face large
in the upper half of the frame). Static camera. He looks straight into the camera the whole time and says the line in
<Audio 1>, lip-synced word for word: he starts speaking at 0.2s and finishes at 4.6s, articulating clearly right
through the last word, then closes his mouth. He never repeats a word. Natural head movement and expressive eyebrows,
hands below the chin. No text, no captions, no music.
```

## Syllable lesson (simple open syllables only)

```
... He teaches slowly, syllable by syllable, exactly as in <Audio 1>: "ben" from 0.3s to 0.8s, the audio is SILENT
from 0.8s to 1.4s and his mouth is fully closed and still, "zo" from 1.4s to 1.9s, SILENT from 1.9s to 2.5s with the
mouth closed, "na" from 2.5s to 3.0s, then he says the whole word at normal speed at 3.6s. Big clear mouth shapes on
every syllable. He faces the camera the whole time and never repeats a syllable beyond what is in <Audio 1>.
```

## Word by word (clusters, sibilants)

```
... He says the phrase in <Audio 1> word by word: the first word from 0.3s to 1.1s, SILENT from 1.1s to 1.6s (mouth
closed), the second word from 1.6s to 2.0s, SILENT 2.0-2.5s, the last two words together from 2.5s to 3.6s at normal
speed. ...
```

## The student's mistake (foreign student, English voice)

```
The tourist in reference image 1, exactly as in the image. He looks at the camera, a bit unsure, and tries to say the
word in <Audio 1>: he speaks from 0.4s to 2.1s with a heavy foreign accent, then shrugs with a hopeful smile, mouth
closed. Lip-synced to <Audio 1>. Faces the camera the whole time. ...
```
Expect H3 to re-pace this one. If the gate says "PASS with H3's own audio", use its audio.

## Correction (the teacher)

```
... He shakes his head once, then says the line in <Audio 1> with emphasis, from 0.2s to 3.0s, leaning slightly
toward the camera, with big clear mouth shapes. ...
```

## Field scene (the word in real life)

```
The man in reference image 1 in <location from the image>, exactly as in the image. He faces the camera the whole
time and says the line in <Audio 1> with the expression it needs, from 0.2s to 3.8s, gesturing with the thumb over his
shoulder (never turning away). ...
```
Do not write the curse or insult in the prompt: "says the line in <Audio 1> with the expression it needs".

## Two people in one frame (use sparingly)

```
Reference image 1 shows two people: the woman on the left and the man on the right. One audio track <Audio 1>: the
woman speaks from 0.2s to 2.4s while the man listens with his mouth closed; then the man speaks from 2.8s to 5.0s while
the woman listens with her mouth closed. Both face the camera. ...
```

## Singing (musical)

```
... He sings the line in <Audio 1> with full commitment, lip-synced to every word, from 0.1s to 6.8s, with big open
vowels and breath where the vocal breathes. Light dance movement from the shoulders, the face stays in the upper half
of the frame. ...
```
Use the isolated vocal (demucs) as the audio reference when the music is loud; lay the full mix in the edit.

## Phrases that helped

- "exactly as in reference image 1" (keeps identity and framing)
- "the audio is SILENT from Xs to Ys and his mouth is fully closed and still"
- "never repeats a word"
- "faces the camera the whole time"
- "articulating clearly right through the last word, then closes his mouth"
- "hands below the chin"
- "No text, no captions"
