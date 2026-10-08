// Download finished MiniMax tasks by id (no new generation), or cancel running ones.
// usage: node mm_fetch.mjs <outDir> name=taskId [name=taskId ...]
//        node mm_fetch.mjs --cancel taskId [taskId ...]      (DELETE while running: not charged)
import * as fs from "node:fs";
import { key } from "./env.mjs";
const H = { Authorization: `Bearer ${key("MINIMAX_API_KEY")}` };
const BASE = "https://api.minimax.io";
const args = process.argv.slice(2);
if (args[0] === "--cancel") {
  for (const id of args.slice(1)) {
    const r = await fetch(`${BASE}/v2/video_generation/${id}`, { method: "DELETE", headers: H });
    console.log(id, r.status, (await r.text()).slice(0, 160));
  }
  process.exit(0);
}
const [outDir, ...pairs] = args;
for (const p of pairs) {
  const [name, id] = p.split("=");
  const out = `${outDir}/${name}_raw.mp4`;
  if (fs.existsSync(out)) { console.log(name, "already downloaded"); continue; }
  const q = await (await fetch(`${BASE}/v2/query/video_generation/${id}`, { headers: H })).json();
  if (q.task?.status !== "succeeded") { console.log(name, q.task?.status); continue; }
  fs.writeFileSync(out, Buffer.from(await (await fetch(q.task.content.url)).arrayBuffer()));
  console.log(name, "saved");
}
