// Builds the final edit from timeline.json.
// usage: node build.mjs timeline.json out.mp4
// Each segment: { v: video, a: audio, mode: "full" | "split", dur?: seconds, over: [{ png, from? }], fadeOut?: seconds }
// Video-only clips (e.g. Topaz upscales) can be swapped in by changing "v"; audio always comes from "a".
import { execFileSync } from "node:child_process";
import * as fs from "node:fs";
import * as path from "node:path";

const [, , tlFile, outFile] = process.argv;
const tl = JSON.parse(fs.readFileSync(tlFile, "utf8").replace(/^﻿/, ""));
const root = path.dirname(path.resolve(tlFile));
const tmp = path.join(root, "_segments");
fs.mkdirSync(tmp, { recursive: true });

const probe = (f) => parseFloat(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).toString());
const W = 1920, H = 1080, FPS = 24;

const segs = tl.segments.map((s, i) => {
  // "tail": end the shot this many seconds after the audio ends (never past the video's end)
  // "speed": play video and audio together faster (sync is preserved); dur/ss stay in source seconds
  const speed = s.speed ?? 1;
  const srcDur = s.dur ?? (s.tail != null ? Math.min(probe(s.v), probe(s.a) + s.tail) : probe(s.v));
  const dur = +(srcDur / speed).toFixed(3);
  const out = path.join(tmp, `${String(i).padStart(2, "0")}.mp4`);
  // "ss": start the shot this many seconds into both the video and its audio
  const seek = s.ss ? ["-ss", String(s.ss)] : [];
  const args = ["-hide_banner", "-loglevel", "error", "-y", ...seek, "-i", s.v, ...seek, "-i", s.a];
  (s.over || []).forEach((o) => args.push("-loop", "1", "-t", String(dur), "-i", o.png));

  const fillBase = `scale=${W}:${H}:force_original_aspect_ratio=increase,crop=${W}:${H},fps=${FPS},setsar=1`;
  // split: keep the centre third of the frame on the left, the card covers the rest
  // "hold": freeze the last frame for this many seconds (lets a line finish past the clip's end)
  const hold = s.hold ? `,tpad=stop_mode=clone:stop_duration=${s.hold}` : "";
  // "crop": "w:h:x:y" in source pixels, applied before scaling (a punch-in)
  // "vdelay": the mouth leads the sound by this many seconds; hold the first frame that long so the
  // whole video plays later against the unchanged audio
  const vdelay = s.vdelay ? `,tpad=start_mode=clone:start_duration=${s.vdelay}` : "";
  const fill = (speed !== 1 ? `setpts=PTS/${speed},` : "") + (s.crop ? `crop=${s.crop},` : "") + fillBase + vdelay;
  let f = s.mode === "split"
    ? `[0:v]${fill}${hold},crop=${W / 3}:${H}:${W / 3}:0,pad=${W}:${H}:0:0:black[v0]`
    : `[0:v]${fill}${hold}[v0]`;
  let last = "v0";
  (s.over || []).forEach((o, k) => {
    const from = o.from ?? 0;
    // slide up 50px and fade in over 0.35s; optional fade out before "until"
    const fadeIn = o.static ? "" : `,fade=t=in:st=${from}:d=0.35:alpha=1`;
    const fadeOutG = o.until && !o.static ? `,fade=t=out:st=${o.until - 0.3}:d=0.3:alpha=1` : "";
    const y = o.static ? "0" : `'if(lt(t-${from},0.35),50*(1-(t-${from})/0.35),0)'`;
    const en = o.until ? `between(t,${from},${o.until})` : `gte(t,${from})`;
    f += `;[${k + 2}:v]format=rgba${fadeIn}${fadeOutG}[g${k}];[${last}][g${k}]overlay=x=0:y=${y}:eval=frame:enable='${en}'[o${k}]`;
    last = `o${k}`;
  });
  if (s.fadeOut) f += `;[${last}]fade=t=out:st=${dur - s.fadeOut}:d=${s.fadeOut}[vf]`, (last = "vf");
  // "noNorm": skip loudness normalisation (it produces NaN on pure silence)
  const norm = s.noNorm ? "" : ",loudnorm=I=-15:TP=-1.5:LRA=11";
  const tempo = speed !== 1 ? `,atempo=${speed}` : "";
  f += `;[1:a]aresample=48000,aformat=channel_layouts=stereo${tempo}${norm},apad,atrim=0:${dur}`;
  if (s.fadeOut) f += `,afade=t=out:st=${dur - s.fadeOut}:d=${s.fadeOut}`;
  f += `[af]`;

  args.push("-filter_complex", f, "-map", `[${last}]`, "-map", "[af]", "-t", String(dur),
    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", out);
  execFileSync("ffmpeg", args, { stdio: "inherit" });
  console.log(`seg ${i} ${path.basename(s.v)} ${dur.toFixed(2)}s`);
  return out;
});

const list = path.join(tmp, "list.txt");
fs.writeFileSync(list, segs.map((s) => `file '${s.replace(/\\/g, "/")}'`).join("\n"));
execFileSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", list, "-c", "copy", "-movflags", "+faststart", outFile], { stdio: "inherit" });
console.log("built", outFile, probe(outFile).toFixed(2) + "s");
