// ElevenLabs TTS with character-level timestamps (to find syllable boundaries for insert_gaps.mjs).
// usage: node tts_ts.mjs <voiceId> "<text>" out.mp3 [lang=he]   -> out.mp3 + out.align.json, prints char@time for letters
import * as fs from "node:fs";
import { key } from "./env.mjs";
const [, , voice, text, out, lang] = process.argv;
const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${voice}/with-timestamps?output_format=mp3_44100_192`, {
  method: "POST",
  headers: { "xi-api-key": key("ELEVEN_API_KEY"), "Content-Type": "application/json; charset=utf-8" },
  body: JSON.stringify({ text, model_id: "eleven_v4", language_code: lang || "he", voice_settings: { stability: 0.4, similarity_boost: 0.75 } }),
});
if (!r.ok) { console.error(r.status, (await r.text()).slice(0, 300)); process.exit(1); }
const j = await r.json();
fs.writeFileSync(out, Buffer.from(j.audio_base64, "base64"));
const a = j.alignment || j.normalized_alignment;
fs.writeFileSync(out.replace(/\.mp3$/, ".align.json"), JSON.stringify(a), "utf8");
// letters and punctuation only (audio tags like [slowly] have ~zero duration and are skipped)
const keep = /[֐-׿A-Za-z0-9.!?,]/;
console.log(a.characters.map((c, i) => (keep.test(c) ? `${c}@${a.character_start_times_seconds[i].toFixed(2)}` : null)).filter(Boolean).join(" "));
