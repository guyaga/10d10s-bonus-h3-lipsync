// Where does our voice file sit inside a generated clip's own audio track? (loudness-envelope cross-correlation, 1 ms)
// usage: node find_offset.mjs clip.mp4 voice.mp3 [fromSec=-0.5] [toSec=1.5]  -> {offset_s, score}
// score > ~0.85: H3 kept our timing (lay our audio at offset_s). score < ~0.6: H3 re-performed the line at its own pace.
import { execFileSync } from "node:child_process";
const [, , clip, ref, fromArg, toArg] = process.argv;
const SR = 8000, HOP = 8;
const pcm = (f) => { const b = execFileSync("ffmpeg", ["-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", String(SR), "-f", "s16le", "-"], { maxBuffer: 1 << 28 }); const x = new Float32Array(b.length / 2); for (let i = 0; i < x.length; i++) x[i] = b.readInt16LE(i * 2) / 32768; return x; };
const env = (x) => { const n = Math.floor(x.length / HOP), e = new Float32Array(n); for (let i = 0; i < n; i++) { let s = 0; for (let k = 0; k < HOP; k++) s += Math.abs(x[i * HOP + k]); e[i] = s / HOP; }
  const o = new Float32Array(n); for (let i = 1; i < n; i++) o[i] = 0.7 * e[i] + 0.3 * Math.max(0, e[i] - e[i - 1]) * 10; const m = o.reduce((a, b) => a + b, 0) / n; for (let i = 0; i < n; i++) o[i] -= m; return o; };
const a = env(pcm(clip)), r = env(pcm(ref));
const from = Math.round(parseFloat(fromArg ?? "-0.5") * 1000), to = Math.round(parseFloat(toArg ?? "1.5") * 1000);
const rn = Math.sqrt(r.reduce((s, v) => s + v * v, 0));
let best = { lag: 0, c: -Infinity };
for (let lag = from; lag <= to; lag++) { let s = 0, an = 0; for (let i = 0; i < r.length; i++) { const j = i + lag; if (j < 0 || j >= a.length) continue; s += a[j] * r[i]; an += a[j] * a[j]; } const c = s / (Math.sqrt(an) * rn + 1e-9); if (c > best.c) best = { lag, c }; }
console.log(JSON.stringify({ offset_s: best.lag / 1000, score: +best.c.toFixed(3) }));
