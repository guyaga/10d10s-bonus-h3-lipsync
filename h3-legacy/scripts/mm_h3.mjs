// MiniMax H3 reference-to-video runner (v2 API): image as reference_image, voice as reference_audio (<Audio 1>).
// usage: node mm_h3.mjs jobs.json
// job: {name, images:[path], audios:[path], prompt, duration (int <= 15), outDir, model?: "MiniMax-H3", resolution?: "768P", ratio?: "16:9"}
// Writes <outDir>/<name>_raw.mp4 and <name>.json (task id, prompt, url). Polls every 10 s; 4 jobs at a time.
import * as fs from "node:fs";
import * as path from "node:path";
import { key } from "./env.mjs";
const H = { Authorization: `Bearer ${key("MINIMAX_API_KEY")}`, "Content-Type": "application/json" };
const BASE = "https://api.minimax.io";
const dataUri = (p) => {
  const ext = path.extname(p).slice(1).toLowerCase();
  const mime = { png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp", wav: "audio/wav", mp3: "audio/mp3" }[ext];
  return `data:${mime};base64,${fs.readFileSync(p).toString("base64")}`;
};
const run = async (job) => {
  const content = [{ type: "text", text: job.prompt }];
  for (const im of job.images || []) content.push({ type: "image_url", image_url: { url: dataUri(im) }, role: "reference_image" });
  for (const au of job.audios || []) content.push({ type: "audio_url", audio_url: { url: dataUri(au) }, role: "reference_audio" });
  const body = { model: job.model || "MiniMax-H3", content, duration: job.duration, resolution: job.resolution || "768P", ...(job.ratio ? { ratio: job.ratio } : {}) };
  const r = await fetch(`${BASE}/v2/video_generation`, { method: "POST", headers: H, body: JSON.stringify(body) });
  const j = await r.json();
  if (!j.task_id) throw new Error(`${job.name} create: ${r.status} ${JSON.stringify(j).slice(0, 300)}`);
  console.log(job.name, "task", j.task_id);
  fs.mkdirSync(job.outDir, { recursive: true });
  fs.writeFileSync(path.join(job.outDir, `${job.name}.json`), JSON.stringify({ task_id: j.task_id, ...body, content: undefined, prompt: job.prompt, images: job.images, audios: job.audios }, null, 1));
  let task;
  for (let i = 0; i < 180; i++) {
    await new Promise((res) => setTimeout(res, 10000));
    task = (await (await fetch(`${BASE}/v2/query/video_generation/${j.task_id}`, { headers: H })).json()).task;
    if (task?.status === "succeeded") break;
    if (["failed", "cancelled"].includes(task?.status)) throw new Error(`${job.name} ${task.status}: ${JSON.stringify(task.error || {}).slice(0, 300)}`);
  }
  if (task?.status !== "succeeded") throw new Error(`${job.name} timeout (task ${j.task_id}: fetch later with mm_fetch.mjs)`);
  const raw = path.join(job.outDir, `${job.name}_raw.mp4`);
  fs.writeFileSync(raw, Buffer.from(await (await fetch(task.content.url)).arrayBuffer()));
  console.log("saved", raw);
};
const jobs = JSON.parse(fs.readFileSync(process.argv[2], "utf8").replace(/^﻿/, ""));
const secs = jobs.reduce((t, j) => t + j.duration, 0);
console.log(`${jobs.length} jobs, ${secs}s of video, about $${(secs * 0.08).toFixed(2)}`);
for (let i = 0; i < jobs.length; i += 4) {
  const res = await Promise.allSettled(jobs.slice(i, i + 4).map(run));
  res.forEach((x) => x.status === "rejected" && console.error(String(x.reason)));
}
