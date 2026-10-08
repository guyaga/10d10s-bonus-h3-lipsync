// Time-warps a video so the mouth lands on the sound, from measured lags at anchor times.
// usage: node warp_anchors.mjs <in> <out> "a1:lag1,a2:lag2,..."   (seconds; lag < 0 = mouth ahead of sound)
// At output (audio) time a, the frame shown is source time m = a + lag(a), linearly interpolated.
import { execFileSync } from "node:child_process";
const [, , vin, vout, spec] = process.argv;
const dur = parseFloat(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vin]).toString());
const pts = spec.split(",").map((p) => p.split(":").map(Number)).sort((x, y) => x[0] - y[0]);
const anchors = [[0, Math.max(0, pts[0][1])], ...pts.map(([a, l]) => [a, a + l])];
// last anchor keeps the final lag to the end of the clip: source end `dur` is shown at output time dur - lag
const ll = pts[pts.length - 1][1];
anchors.push([dur - ll, dur]);
let f = "", parts = [];
for (let i = 0; i < anchors.length - 1; i++) {
  const [a0, m0] = anchors[i], [a1, m1] = anchors[i + 1];
  if (m1 - m0 <= 0.02 || a1 - a0 <= 0.02) continue;
  const k = (a1 - a0) / (m1 - m0);
  if (k < 0.8 || k > 1.25) throw new Error(`segment ${i} speed ${k.toFixed(2)} out of range`);
  f += `[0:v]trim=${m0.toFixed(4)}:${m1.toFixed(4)},setpts=(PTS-STARTPTS)*${k.toFixed(5)}[s${i}];`;
  parts.push(`[s${i}]`);
}
f += `${parts.join("")}concat=n=${parts.length}:v=1:a=0,fps=25[v]`;
execFileSync("ffmpeg", ["-v", "error", "-y", "-i", vin, "-filter_complex", f, "-map", "[v]", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-an", vout]);
console.log(JSON.stringify({ out: vout, anchors: anchors.map(([a, m]) => [+a.toFixed(2), +m.toFixed(2)]) }));
