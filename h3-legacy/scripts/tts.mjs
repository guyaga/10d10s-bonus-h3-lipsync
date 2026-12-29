// ElevenLabs Eleven v4 batch TTS (max 4 in parallel to stay under the plan's concurrency limit).
// usage: node tts.mjs jobs.json    jobs: [{voice, text, out, lang?: "he", stability?: 0.4}]
import * as fs from "node:fs";
import { key } from "./env.mjs";
const KEY = key("ELEVEN_API_KEY");
const jobs = JSON.parse(fs.readFileSync(process.argv[2], "utf8").replace(/^﻿/, ""));
const one = async (j) => {
  for (let attempt = 0; attempt < 4; attempt++) {
    const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${j.voice}?output_format=mp3_44100_192`, {
      method: "POST",
      headers: { "xi-api-key": KEY, "Content-Type": "application/json; charset=utf-8" },
      body: JSON.stringify({ text: j.text, model_id: "eleven_v4", language_code: j.lang ?? "he", voice_settings: { stability: j.stability ?? 0.4, similarity_boost: 0.75 } }),
    });
    if (r.ok) { fs.writeFileSync(j.out, Buffer.from(await r.arrayBuffer())); console.log("saved", j.out); return; }
    const t = await r.text();
    if (r.status === 429 || t.includes("concurrent")) { await new Promise((res) => setTimeout(res, 3000 * (attempt + 1))); continue; }
    console.error(j.out, r.status, t.slice(0, 300)); return;
  }
};
for (let i = 0; i < jobs.length; i += 4) await Promise.all(jobs.slice(i, i + 4).map(one));
