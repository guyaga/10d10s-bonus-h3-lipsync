// Lays the rendered overlay PNG sequence over the clean plate with ffmpeg (light on memory), adds the punch zooms
// on the plate, normalises loudness to -16 LUFS, and writes a phone copy under ~25 MB.
// usage: node composite.mjs <titlesRoot> <NAME> out.mp4
import * as fs from "node:fs";
import * as path from "node:path";
import { execFileSync } from "node:child_process";
const [, , ROOT, NAME, out] = process.argv;
const T = path.resolve(ROOT);
const punches = fs.existsSync(`${T}/${NAME}_punch.json`) ? JSON.parse(fs.readFileSync(`${T}/${NAME}_punch.json`, "utf8")) : [];
const z = punches.length ? "1+0.08*(" + punches.map((p) => `if(between(t\\,${p}\\,${(p + 0.35).toFixed(3)})\\,1-(t-${p})/0.35\\,0)`).join("+") + ")" : "1";
const frames = `${T}/renders/${NAME}_frames/frame_%06d.png`;
const fc = `[0:v]fps=24,scale=w='trunc(1920*(${z})/2)*2':h='trunc(1080*(${z})/2)*2':eval=frame,crop=1920:1080:(iw-1920)/2:(ih-1080)/2,setsar=1[base];`
  + `[1:v]format=rgba[ov];[base][ov]overlay=0:0:format=auto,format=yuv420p[v];[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]`;
execFileSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", "-i", `${T}/clips/${NAME}.mp4`, "-framerate", "24", "-i", frames,
  "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k",
  "-ar", "48000", "-movflags", "+faststart", "-shortest", out], { stdio: "inherit" });
const phone = out.replace(/\.mp4$/, "_phone.mp4");
execFileSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", "-i", out, "-c:v", "libx264", "-preset", "medium", "-b:v", "3000k",
  "-maxrate", "3500k", "-bufsize", "6000k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", phone], { stdio: "inherit" });
const mb = (f) => (fs.statSync(f).size / 2 ** 20).toFixed(1);
console.log(`final ${out} (${mb(out)} MB), phone copy ${phone} (${mb(phone)} MB)`);
