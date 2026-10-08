// The per-shot gate: SyncNet with our voice, SyncNet with H3's own audio, where our voice sits in H3's track, and what
// H3 actually said. Prints a verdict and the recommended fix.
// usage: node gate.mjs clip_raw.mp4 voice.mp3 "<exact text>" [outDir=.]
import * as fs from "node:fs";
import * as path from "node:path";
import * as os from "node:os";
import { execFileSync } from "node:child_process";
import { VENV_PY, SCRIPTS } from "./env.mjs";
const [, , clip, voice, text, outDirArg] = process.argv;
const outDir = outDirArg || ".";
const base = path.basename(clip).replace(/(_raw)?\.mp4$/, "");
const run = (cmd, a) => execFileSync(cmd, a, { maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] }).toString().trim();
const sync = (audio, tag) => JSON.parse(run(VENV_PY, ["-I", path.join(SCRIPTS, "syncmeasure.py"), clip, audio, path.join(outDir, `${base}_${tag}_syncnet.json`)]).split(/\r?\n/).pop());
const own = path.join(os.tmpdir(), `${base}_own.wav`);
execFileSync("ffmpeg", ["-v", "error", "-y", "-i", clip, "-vn", "-ac", "1", "-ar", "16000", own]);

const ours = sync(voice, "ours");
const off = JSON.parse(run("node", [path.join(SCRIPTS, "find_offset.mjs"), clip, voice, "-0.5", "1.5"]));
const said = run("node", [path.join(SCRIPTS, "stt.mjs"), own]).replace(/^.*?=>\s*/, "");
const pass = (s) => Math.abs(s.whole_offset_frames) <= 2 && s.whole_conf >= 2.5 && s.min_window_conf >= 2.0;
let verdict, fix, theirs = null;
if (pass(ours) && off.score >= 0.8) {
  verdict = "PASS (our voice)";
  fix = ours.whole_offset_frames ? `vdelay ${(-ours.whole_offset_frames * 0.04).toFixed(2)}s in the edit` + (ours.whole_offset_frames > 0 ? " (negative: trim the video start instead)" : "") : "none";
} else {
  theirs = sync(own, "own");
  if (pass(theirs)) {
    verdict = "PASS with H3's own audio";
    fix = `use H3's audio; our voice starts at ${off.offset_s}s in its track (match ${off.score}): trim the clip to ~${Math.max(0, off.offset_s - 0.15).toFixed(2)}s`;
  } else {
    const bad = (theirs.windows || []).filter((w) => (w.conf ?? 0) < 2).map((w) => `${w.t}-${w.t + 2}s`);
    verdict = "FAIL";
    fix = `the mouth does not say it (low windows: ${bad.join(", ") || "whole clip"}). Trim at a clean word boundary before the bad region (align.mjs), or rewrite the line (shorter, no repeat, no end-after-pause, word-by-word) and regenerate`;
  }
}
const fmt = (s) => s && `${s.whole_offset_frames} fr, conf ${s.whole_conf}, worst window ${s.min_window_conf}`;
const report = { clip: base, verdict, fix, ours: fmt(ours), h3_own_audio: fmt(theirs), voice_in_h3_track: off, h3_said: said, expected: text };
fs.writeFileSync(path.join(outDir, `${base}_gate.json`), JSON.stringify(report, null, 1), "utf8");
console.log(JSON.stringify(report, null, 1));
