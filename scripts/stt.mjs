// Transcribe audio/video files with ElevenLabs Scribe (check pronunciation, or what H3 actually said).
// usage: node stt.mjs file1 [file2 ...] [--lang he]
import * as fs from "node:fs";
import * as path from "node:path";
import { execFileSync } from "node:child_process";
import * as os from "node:os";
import { key } from "./env.mjs";
const args = process.argv.slice(2);
const li = args.indexOf("--lang");
const lang = li >= 0 ? args.splice(li, 2)[1] : "he";
for (let f of args) {
  if (/\.(mp4|mov|webm)$/i.test(f)) {   // video: pull the audio track first
    const a = path.join(os.tmpdir(), `stt_${path.basename(f)}.mp3`);
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", f, "-vn", "-ac", "1", a]);
    f = a;
  }
  const fd = new FormData();
  fd.append("model_id", "scribe_v1");
  fd.append("language_code", lang);
  fd.append("file", new Blob([fs.readFileSync(f)]), path.basename(f));
  const r = await fetch("https://api.elevenlabs.io/v1/speech-to-text", { method: "POST", headers: { "xi-api-key": key("ELEVEN_API_KEY") }, body: fd });
  const j = await r.json();
  console.log(`${path.basename(f)} => ${j.text ?? JSON.stringify(j).slice(0, 200)}`);
}
