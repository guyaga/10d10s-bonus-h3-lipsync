// ElevenLabs Forced Alignment: audio + its exact text -> start/end of every word.
// Used for caption timing, clean cut points, and comparing H3's own audio with ours.
// usage: node align.mjs <audio|video> "<exact text>" out.json
import * as fs from "node:fs";
import * as path from "node:path";
import * as os from "node:os";
import { execFileSync } from "node:child_process";
import { key } from "./env.mjs";
let [, , audio, text, out] = process.argv;
if (/\.(mp4|mov|webm)$/i.test(audio)) {
  const a = path.join(os.tmpdir(), `align_${path.basename(audio)}.wav`);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", audio, "-vn", "-ac", "1", "-ar", "16000", a]);
  audio = a;
}
const fd = new FormData();
fd.append("file", new Blob([fs.readFileSync(audio)]), path.basename(audio));
fd.append("text", text);
const r = await fetch("https://api.elevenlabs.io/v1/forced-alignment", { method: "POST", headers: { "xi-api-key": key("ELEVEN_API_KEY") }, body: fd });
if (!r.ok) { console.error(r.status, (await r.text()).slice(0, 300)); process.exit(1); }
const j = await r.json();
fs.writeFileSync(out, JSON.stringify(j, null, 1), "utf8");
console.log((j.words || []).filter((w) => w.text.trim()).map((w) => `${w.text}@${w.start.toFixed(2)}`).join("  "));
