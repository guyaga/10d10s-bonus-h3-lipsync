// Shot list -> clean plate (build.mjs) -> global caption words -> ai-video-titles spec (#07 KINETIC-KARAOKE + stamps +
// tape + title/end cards) set up for an OVERLAY-ONLY render (plate hidden, transparent page).
// usage: node assemble.mjs <titlesRoot> <NAME> <shots.json>
// Then: python render_guarded.py <titlesRoot> <NAME>  and  node composite.mjs <titlesRoot> <NAME> out.mp4
// shot: { id, video, align?, dur, vdelay?, fadeOut?, noNorm?, kind: "teach"|"student"|"correct"|"field"|"card"|"talk",
//         label?: [lines...], full?: {text, t}, x?: t (red ✗), ok?: t (green ✓), tag?: [title, sub],
//         card?: {words: [{w, t, big?}], tape?, tapeAt?} }
// align = forced-alignment JSON of the audio that actually plays in that shot (times relative to the shot).
import * as fs from "node:fs";
import * as path from "node:path";
import { execFileSync } from "node:child_process";
import { SCRIPTS } from "./env.mjs";
const [, , ROOT, NAME, listFile] = process.argv;
const shots = JSON.parse(fs.readFileSync(listFile, "utf8").replace(/^﻿/, ""));
const T = path.resolve(ROOT);

// 1) clean plate
// optional per shot: audio (a separate track, e.g. the full song mix; default = the clip's own audio),
// speed (video+audio together, keeps sync), crop ("w:h:x:y" punch-in in source pixels)
const plate = { segments: shots.map((s) => ({ v: s.video, a: s.audio || s.video, mode: "full", dur: s.dur,
  ...(s.vdelay ? { vdelay: s.vdelay } : {}), ...(s.fadeOut ? { fadeOut: s.fadeOut } : {}), ...(s.noNorm ? { noNorm: true } : {}),
  ...(s.speed ? { speed: s.speed } : {}), ...(s.crop ? { crop: s.crop } : {}) })) };
fs.mkdirSync(`${T}/clips`, { recursive: true });
fs.writeFileSync(`${T}/${NAME}_plate.json`, JSON.stringify(plate, null, 1));
execFileSync("node", [path.join(SCRIPTS, "build.mjs"), `${T}/${NAME}_plate.json`, `${T}/clips/${NAME}.mp4`], { stdio: "inherit" });

// 2) global times from the real segment durations
const probe = (f) => parseFloat(execFileSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", f]).toString());
const segDir = `${T}/_segments`;
const segs = fs.readdirSync(segDir).filter((f) => /^\d+\.mp4$/.test(f)).sort();
let t0 = 0;
const words = [], marks = [];
shots.forEach((s, i) => {
  const al = s.align ? JSON.parse(fs.readFileSync(s.align, "utf8")) : { words: [] };
  for (const w of al.words) {
    const txt = w.text.replace(/\.\.\./g, "").trim();
    // align times are in source seconds; the shot plays at s.speed
    if (txt && w.start < s.dur - 0.05) words.push({ w: txt, t: +(t0 + w.start / (s.speed || 1)).toFixed(3) });
  }
  // a caption group must never span two shots: adkit breaks groups at punctuation, so end each shot on one
  const last = words.length - 1;
  if (al.words.length && last >= 0 && !/[.,?!]$/.test(words[last].w)) words[last].w += ".";
  marks.push({ ...s, start: +t0.toFixed(3) });
  t0 += probe(`${segDir}/${segs[i]}`);
});
const total = +t0.toFixed(3);

// 3) titles spec (adkit): per-shot elements first, captions last
const at = (s, t) => +(s.start + t).toFixed(3);
const els = [], js = [];
for (const s of marks) {
  if (s.card) {
    els.push({ type: "kine", x: 960, y: 450, t: at(s, 0.12), end: at(s, s.dur - 0.05), exit: "up",
      lines: [s.card.words.map((w) => ({ w: w.w, t: at(s, w.t), size: w.big ? 290 : 220, ...(w.big ? { font: "big", style: "accent", hit: true } : {}) }))] });
    if (s.card.tape) els.push({ type: "tape", x: 960, y: 760, align: "c", t: at(s, s.card.tapeAt ?? 0.8), end: at(s, s.dur - 0.05), lines: [{ text: s.card.tape, style: "ink", size: 52 }] });
  }
  // labelAt: [x, y] to move the label off a face (default top centre)
  if (s.label) els.push({ type: "tape", x: s.labelAt?.[0] ?? 960, y: s.labelAt?.[1] ?? 120, align: "c", t: at(s, 0.1), end: at(s, 1.7),
    lines: s.label.map((l, k) => ({ text: l, style: k === s.label.length - 1 ? "acc" : "ink", size: k === s.label.length - 1 ? 70 : 50, hit: k === s.label.length - 1 })) });
  if (s.full) els.push({ type: "kine", x: 960, y: 170, t: at(s, s.full.t), end: at(s, s.full.t + 1.3), exit: "up",
    lines: [[{ w: s.full.text, t: at(s, s.full.t), size: 200, font: "big", style: "accent", hit: true }]] });
  if (s.tag) els.push({ type: "tape", x: 1500, y: 210, align: "c", t: at(s, 0.15), end: at(s, 2.6), lines: [{ text: s.tag[0], style: "acc", size: 64 }, { text: s.tag[1], style: "ink", size: 46 }] });
  if (s.kind === "field") els.push({ type: "tape", x: 960, y: 110, align: "c", t: at(s, 0.05), end: at(s, Math.min(2.6, s.dur - 0.2)), lines: [{ text: s.fieldLabel || "בשטח", style: "acc", size: 76, hit: true }] });
  if (s.x != null) { const t = at(s, s.x); js.push(`tl.fromTo('#xs${s.id}',{opacity:0,scale:2.4,rotation:-24},{opacity:1,scale:1,rotation:-10,duration:.2,ease:'back.out(3)',immediateRender:false},${t});tl.to('#xs${s.id}',{opacity:0,scale:.8,duration:.15},${t + 1.15});`); }
  if (s.ok != null) { const t = at(s, s.ok); js.push(`tl.fromTo('#ok${s.id}',{opacity:0,scale:2.4,rotation:24},{opacity:1,scale:1,rotation:8,duration:.2,ease:'back.out(3)',immediateRender:false},${t});tl.to('#ok${s.id}',{opacity:0,scale:.8,duration:.15},${t + 1.6});`); }
}
const capId = `e${els.length + 1}`;   // adkit ids elements e1..eN in order
els.push({ type: "captions", words, max: 3, t: 0.15, end: total - 0.05 });
// English groups inside RTL captions must be LTR (same grouping rules as adkit)
const groups = []; let cur = [];
words.forEach((wd, i) => { cur.push(wd); const glue = /^\d+[.,]?$/.test(wd.w) && i + 1 < words.length; if (!glue && (cur.length >= 3 || /[.,?!]$/.test(wd.w))) { groups.push(cur); cur = []; } });
if (cur.length) groups.push(cur);
const ltr = groups.map((g, gi) => (g.some((wd) => /[A-Za-z]/.test(wd.w)) ? `#cap [id="${capId}g${gi}"]{direction:ltr!important}` : "")).join("");
const stampHtml = marks.map((s) => (s.x != null ? `<div class="stamp xst" id="xs${s.id}">✗<i>${s.xLabel || "לא נכון"}</i></div>` : "")
  + (s.ok != null ? `<div class="stamp okst" id="ok${s.id}">✓<i>${s.okLabel || "ככה אומרים"}</i></div>` : "")).join("");
const stampCss = `.stamp{position:absolute;top:150px;width:220px;height:220px;border-radius:50%;display:flex;align-items:center;justify-content:center;font:400 170px/1 "Secular One",sans-serif;color:#fff;border:12px solid #fff;box-shadow:0 18px 50px rgba(0,0,0,.55);opacity:0}.xst{right:150px;background:#E3262E}.okst{left:150px;background:#1FA34A}.stamp i{position:absolute;bottom:-58px;left:50%;transform:translateX(-50%);white-space:nowrap;direction:rtl;font:400 40px/1 "Secular One",sans-serif;font-style:normal;background:#121212;color:#fff;padding:8px 18px;border-radius:8px}`;
const spec = {
  theme: "he_bold",
  palette: { acc: "#FFC21A", ink: "#121212", lt: "#FFFFFF", panel: "rgba(14,14,14,.82)", sub: "#FFE7A3" },
  clip: `clips/${NAME}.mp4`, plate_vol: 1.0, music_vol: 0.0,
  css: "#flash{display:none}\n" + ltr + stampCss + "\n#plate,#matte,video{display:none!important}\nhtml,body,#stage,#root,[data-composition-id]{background:transparent!important}\n",
  html_front: stampHtml, js: js.join("\n"), elements: els,
};
fs.mkdirSync(`${T}/specs`, { recursive: true });
fs.writeFileSync(`${T}/specs/${NAME}.py`, "import json\nSPEC = json.loads(r'''" + JSON.stringify(spec) + "''')\n", "utf8");
const punches = marks.flatMap((s) => [s.full ? at(s, s.full.t) : null, s.kind === "field" ? at(s, 0.18) : null]).filter((x) => x != null);
fs.writeFileSync(`${T}/${NAME}_punch.json`, JSON.stringify(punches));
fs.mkdirSync(`${T}/tracks`, { recursive: true });
fs.writeFileSync(`${T}/tracks/${NAME}_vtrack.json`, JSON.stringify({ canvas: [1920, 1080], fps: 24, frames: Math.floor(total * 24), objects: {} }));
console.log(`plate ${total}s, ${words.length} caption words, ${els.length} elements (captions ${capId}), punches ${punches.join(", ")}`);
