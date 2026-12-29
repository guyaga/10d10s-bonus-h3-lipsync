// Inserts silences into an audio file at given times (e.g. between syllables of a lesson line).
// usage: node insert_gaps.mjs in.mp3 out.mp3 "t1:gap1,t2:gap2,..."   (seconds; cut points are where the silence goes)
// Pick each cut point in the existing short gap between two syllables (from tts_ts.mjs char times).
import { execFileSync } from "node:child_process";
const [, , input, out, spec] = process.argv;
const cuts = spec.split(",").map((p) => p.split(":").map(Number)).sort((a, b) => a[0] - b[0]);
const n = cuts.length + 1;
let f = `[0:a]aresample=44100,aformat=channel_layouts=mono,asplit=${n}${Array.from({ length: n }, (_, i) => `[x${i}]`).join("")};`;
const parts = [];
let prev = 0;
cuts.forEach(([t, g], i) => {
  f += `[x${i}]atrim=${prev}:${t},asetpts=PTS-STARTPTS[p${i}];aevalsrc=0:d=${g}:s=44100,aformat=channel_layouts=mono[s${i}];`;
  parts.push(`[p${i}]`, `[s${i}]`);
  prev = t;
});
f += `[x${n - 1}]atrim=start=${prev},asetpts=PTS-STARTPTS[pz];`;
parts.push("[pz]");
f += `${parts.join("")}concat=n=${parts.length}:v=0:a=1[o]`;
execFileSync("ffmpeg", ["-v", "error", "-y", "-i", input, "-filter_complex", f, "-map", "[o]", "-b:a", "192k", out]);
const d = execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]).toString().trim();
console.log("wrote", out, d + "s");
