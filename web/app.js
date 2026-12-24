import { viewBank } from "./bank.js";
import { leaveChat, viewChat } from "./chat.js";
import { leaveStudio, viewStudio } from "./studio.js";
import { leaveAI, viewAI, viewAutopilot } from "./ai.js";
import { catalog, demos, demoBox, styleCard } from "./bank.js";
export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
export const view = $("#view");
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const icon = (id, cls = "") => `<svg class="ic ${cls}"><use href="#${id}"/></svg>`;
export const tc = (s) => {
  s = Math.max(0, Math.round(s || 0));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
  return (h ? `${h}:${String(m).padStart(2, "0")}` : `${m}`) + `:${String(x).padStart(2, "0")}`;
};
export const parseTc = (v) => {
  const p = String(v).trim().split(":").map(Number);
  if (p.some(isNaN)) return null;
  return p.reduce((a, b) => a * 60 + b, 0);
};
export const fmtDate = (t) => new Date(t * 1000).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
export const nf = (n) => (n == null ? "" : Number(n).toLocaleString("vi-VN"));

export async function api(path, opts = {}) {
  const r = await fetch(path, {
    ...opts,
    headers: opts.body ? { "Content-Type": "application/json" } : {},
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail || msg; } catch {}
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return r.json();
}

let toastTimer;
export function toast(msg, bad = false) {
  const t = $("#toast");
  t.hidden = true;
  void t.offsetWidth; // restart the entry animation
  t.textContent = msg;
  t.className = "toast" + (bad ? " bad" : "");
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.hidden = true), 4200);
}

export const MODES = {
  auto: { icon: "i-sparkles", name: "Tự động" },
  podcast: { icon: "i-mic", name: "Podcast" },
  gaming: { icon: "i-gamepad", name: "Gaming" },
  sports: { icon: "i-trophy", name: "Thể thao" },
};
export const LENGTHS = { under30: "<30s", "30to60": "30–60s", "60to90": "60–90s", "90to180": "1,5–3p" };
export const LANGS = { auto: "Tự nhận", en: "English", vi: "Tiếng Việt", es: "Español", pt: "Português", de: "Deutsch", fr: "Français", ru: "Русский", ja: "日本語", ko: "한국어", zh: "中文", id: "Bahasa Indonesia", th: "ไทย", hi: "हिन्दी" };
const STEPS = [
  ["fetching_video", "Đang tải video"],
  ["transcribing_audio", "Đang nghe và viết lời"],
  ["finding_highlights", "Đang chọn khoảnh khắc"],
  ["directing", "Đạo diễn đang xếp cảnh"],
  ["finalizing", "Đang dựng clip"],
];
const SIG = { loud: ["i-volume", "Âm lượng"], hype: ["i-zap", "Cảm thán"], heat: ["i-flame", "Xem lại"], chat: ["i-chat", "Chat"] };
export const PLATFORM = { youtube: { icon: "b-youtube", name: "YouTube Shorts" }, tiktok: { icon: "b-tiktok", name: "TikTok" } };
const TONE_VI = { hype: "Hype", funny: "Hài", shock: "Sốc", drama: "Kịch tính", story: "Kể chuyện", advice: "Lời khuyên" };
const KINDS = { layout: "Bố cục", caption: "Phụ đề", hook: "Hook" };

// ask("Question") -> true/false; ask("Question", "text") -> string or null
export function ask(title, value = null, yes = "Lưu") {
  return new Promise((done) => {
    const d = document.createElement("dialog"), text = value != null;
    d.className = "ask-box glass";
    d.innerHTML = `<form method="dialog"><p>${esc(title)}</p>${text ? `<textarea rows="2">${esc(value)}</textarea>` : ""}<div><button class="btn" value="no" formnovalidate>Huỷ</button><button class="btn lime" value="yes">${esc(yes)}</button></div></form>`;
    document.body.append(d);
    const box = $("textarea", d);
    d.onclose = () => { const ok = d.returnValue === "yes"; d.remove(); done(text ? (ok ? box.value.trim() : null) : ok); };
    d.onclick = (e) => e.target === d && d.close("no");
    if (box) box.onkeydown = (e) => { e.stopPropagation(); if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); d.close("yes"); } };
    d.showModal();
    box?.select();
  });
}

// ---------------- shared bits ----------------
let TPL = null;
async function bankLoad(force = false) {
  if (!TPL || force) {
    [TPL, SCN] = await Promise.all([api("/api/templates"), fetch("/scenes/scenes.json").then((r) => (r.ok ? r.json() : {})).catch(() => ({}))]);
  }
  return TPL;
}
const tplFor = (kind, mode) => (TPL?.[kind] || []).filter((t) => !mode || mode === "auto" || t.modes.includes(mode));
const tplName = (kind, id) => (TPL?.[kind] || []).find((t) => t.id === id)?.name || id || "";

// ---------- live template previews: a mini phone with an animated scene ----------
// Scenes are drawn in 160x90 (the landscape source); layouts crop them the way the renderer does.
let _uid = 0;
const uid = () => `u${++_uid}`;
// Scene art: 16:9 images drawn by agy (web/scenes/*.webp); scenes.json holds detected face centres in 160x90 units
let SCN = {};
const scene = (name) => `<image href="/scenes/${name}.webp" width="160" height="90" preserveAspectRatio="xMidYMid slice"/>`;
const faceAt = (name, i, fx, fy) => { const f = SCN[name]?.[i]; return f ? { x: f[0], y: f[1] } : { x: fx, y: fy }; };
// nested viewport: draw `inner` (160x90 scene) cropped to vb into the rect x,y,w,h of the phone
const crop = (inner, x, y, w, h, vb) => `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="${vb}" preserveAspectRatio="xMidYMid slice">${inner}</svg>`;
const vbAround = (cx, cy, w, h) => `${Math.max(0, Math.min(160 - w, cx - w / 2)).toFixed(2)} ${Math.max(0, Math.min(90 - h, cy - h / 2)).toFixed(2)} ${w.toFixed(2)} ${h.toFixed(2)}`;
const sceneFor = (modes = []) => modes.includes("podcast") && modes.length === 1 ? "podcast1" : modes.includes("gaming") ? "game" : modes.includes("sports") ? "sports" : "podcast1";

function layoutArt(t) {
  const p = t.params || {};
  let body = "";
  switch (t.engine) {
    case "face": {
      const f = faceAt("podcast1", 0, 80, 32);
      body = `<g class="track">${crop(scene("podcast1"), -6, 0, 102, 160, vbAround(f.x, 45, 57.4, 90))}</g>`;
      break;
    }
    case "speaker_split": {
      const a = faceAt("podcast2", 0, 48, 34), b = faceAt("podcast2", 1, 112, 34);
      body = crop(scene("podcast2"), 0, 0, 90, 80, vbAround(a.x, a.y + 8, 50.6, 45)) + crop(scene("podcast2"), 0, 80, 90, 80, vbAround(b.x, b.y + 8, 50.6, 45)) +
        `<path d="M0 80h90" stroke="#04051a" stroke-width="1.6"/><rect class="talkA" x="1.5" y="1.5" width="87" height="77" rx="3" fill="none" stroke="#b8f60d" stroke-width="1.4"/><rect class="talkB" x="1.5" y="81.5" width="87" height="77" rx="3" fill="none" stroke="#b8f60d" stroke-width="1.4"/>`;
      break;
    }
    case "split": {
      const h1 = 160 * (p.cam_ratio || 0.4), h2 = 160 - h1, f = faceAt("stream", 0, 80, 32);
      const vw = Math.min(160, 64 * 90 / h1);
      body = crop(scene("stream"), 0, 0, 90, h1, vbAround(f.x, f.y + 8, vw, vw * h1 / 90)) +
        `<g class="track">${crop(scene("game"), -6, h1, 102, h2, vbAround(80, 45, Math.min(160, 90 * 102 / h2), 90))}</g>` +
        `<path d="M0 ${h1}h90" stroke="#04051a" stroke-width="1.4"/>`;
      break;
    }
    case "fit": {
      const c = p.crop || 0.78, bh = Math.min(160, 50.625 / c), y0 = (160 - bh) / 2, u = uid();
      const bg = p.bg === "black" ? `<rect width="90" height="160" fill="#000"/>`
        : `<defs><filter id="${u}f" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter></defs><g filter="url(#${u}f)" opacity=".8">${crop(scene("sports"), -10, -10, 110, 180, vbAround(80, 45, 50.6, 90))}</g><rect width="90" height="160" fill="#04051a" opacity=".3"/>`;
      body = bg + crop(scene("sports"), 0, y0, 90, bh, `${(160 - 160 * c) / 2} 0 ${160 * c} 90`) + `<rect x="0" y="${y0}" width="90" height="${bh}" fill="none" stroke="#fff" stroke-opacity=".14"/>`;
      break;
    }
    default:
      body = `<g class="track">${crop(scene("game"), -6, 0, 102, 160, vbAround(80, 45, 57.4, 90))}</g>`;
  }
  return `<svg class="art" viewBox="0 0 90 160" preserveAspectRatio="xMidYMid slice">${body}</svg>`;
}

function capY(layout) {
  const p = layout?.params || {};
  switch (layout?.engine) {
    case "split": return (1920 * (p.cam_ratio || 0.4) + 40) / 1920;
    case "speaker_split": return 0.5;
    case "fit": return Math.min(1660, (1920 + 607.5 / Math.min(1, p.crop || 0.78)) / 2 + 150) / 1920;
    default: return 1380 / 1920; // face, fill
  }
}
const hexA = (hex, a) => { const n = parseInt((hex || "#000000").slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
const CAP_WORDS = ["Khoảnh", "khắc", "này", "quá", "đỉnh", "luôn"];
function capLive(t, cy = 0.62) {
  const st = t.style || {};
  const n = Math.max(1, Math.min(st.mode === "word" ? 4 : st.words || 3, 4));
  const words = CAP_WORDS.slice(0, n).map((w) => (st.uppercase === false ? w : w.toUpperCase()));
  const box = st.box ? `--box:${hexA(st.outline_color, 1 - (st.outline_alpha || 0))};` : "";
  return `<div class="cap-live ${st.mode || "karaoke"} ${st.box ? "boxed" : ""} ${st.pop ? "pops" : ""}" data-n="${n}"
    style="top:${(cy * 100).toFixed(1)}%;font-family:'${st.font}';--fs:${st.size || 80};--ol:${st.box ? 0 : st.outline || 0};--olc:${st.outline_color || "#000"};--sh:${st.shadow || 0};--c:${st.color || "#fff"};--hl:${st.highlight || st.color || "#fff"};${box}">
    <div class="ln">${words.map((w, i) => `<span class="${i === 0 ? "hi" : ""}">${esc(w)}</span>`).join(" ")}</div></div>`;
}
function hookLive(t) {
  const st = t.style || {};
  const text = st.uppercase === false ? "Đừng bỏ lỡ đoạn này" : "ĐỪNG BỎ LỠ ĐOẠN NÀY";
  return `<div class="hook-live ${st.position === "center" ? "center" : "top"} a-${st.anim || "fade"} ${st.bg ? "bg" : ""}"
    style="font-family:'${st.font}';--fs:${st.size || 64};--c:${st.color || "#fff"};--bg:${st.bg || "transparent"};--ol:${st.bg ? 0 : st.outline || 6}"><span>${text}</span></div>`;
}
// one mini phone: optional layout art, caption and hook on top
function phone({ layout = null, caption = null, hook = null, modes = [], cls = "" } = {}) {
  const sc = sceneFor(modes), f = faceAt(sc, 0, 80, 45);
  const art = layout ? layoutArt(layout) : `<svg class="art dim" viewBox="0 0 90 160" preserveAspectRatio="xMidYMid slice">${crop(scene(sc), 0, 0, 90, 160, vbAround(f.x, 45, 50.6, 90))}</svg>`;
  return `<div class="phone ${cls}">${art}${caption ? capLive(caption, layout ? capY(layout) : 0.62) : ""}${hook ? hookLive(hook) : ""}<i class="glare"></i></div>`;
}
const aiPhone = () => `<div class="phone ai"><div class="ai-in">${icon("i-sparkles")}</div><i class="glare"></i></div>`;
function tplPhone(kind, t, extra = "") {
  if (!t) return aiPhone();
  if (kind === "layout") return phone({ layout: t, cls: extra });
  const layout = tplGet("layout", TPL?.defaults?.layout?.[t.modes[0]]);
  if (kind === "caption") return phone({ layout, caption: t, modes: t.modes, cls: extra });
  return phone({ layout, hook: t, modes: t.modes, cls: extra });
}
const tplGet = (kind, id) => (TPL?.[kind] || []).find((t) => t.id === id);

// drives karaoke / word-by-word captions in every visible preview
let capTick = 0;
setInterval(() => {
  if (document.hidden) return;
  capTick++;
  $$(".cap-live").forEach((el) => {
    const spans = $$(".ln span", el), n = spans.length;
    const i = capTick % n;
    if (el.classList.contains("phrase")) {
      if (i === 0) { el.classList.remove("in"); void el.offsetWidth; el.classList.add("in"); }
      return;
    }
    spans.forEach((s, k) => s.classList.toggle("hi", k === i));
    if (el.classList.contains("pops")) {
      const target = el.classList.contains("word") ? spans[i] : i === 0 ? $(".ln", el) : null;
      if (target) { target.classList.remove("in"); void target.offsetWidth; target.classList.add("in"); }
    }
  });
}, 460);

export function ring(score, cls = "") {
  const r = 17, len = +(2 * Math.PI * r).toFixed(1), v = Math.max(0, Math.min(100, score || 0));
  const col = v >= 85 ? "var(--lime)" : v >= 70 ? "var(--tint)" : "var(--ink)";
  return `<div class="ring ${cls}"><svg viewBox="0 0 40 40"><circle class="bgc" cx="20" cy="20" r="${r}"/><circle class="fg" cx="20" cy="20" r="${r}" style="stroke:${col};--len:${len}" stroke-dasharray="${len}" stroke-dashoffset="${(len * (1 - v / 100)).toFixed(1)}"/></svg><b data-count="${v}">${v}</b></div>`;
}

// words fade in one after another, like streamed text
export const stream = (text, max = 80) => esc(text).split(/\s+/).filter(Boolean).map((w, i) => `<span class="w" style="--d:${Math.min(i, max)}">${w}</span>`).join(" ");

export function seg(items, value, attr, cls = "") {
  return `<div class="seg ${cls}"><span class="thumb"></span>${items.map(([k, label]) =>
    `<button type="button" class="${String(value) === String(k) ? "on" : ""}" ${attr}="${k}">${label}</button>`).join("")}</div>`;
}
export function placeThumbs(root = document) {
  const segs = root.matches?.(".seg") ? [root] : $$(".seg", root);
  segs.forEach((s) => {
    const on = $("button.on", s), th = $(".thumb", s);
    if (!th) return;
    if (!on) { th.style.opacity = 0; return; }
    th.style.opacity = 1;
    th.style.width = `${on.offsetWidth}px`;
    th.style.transform = `translateX(${on.offsetLeft}px)`;
  });
}
export function segPick(root, attr, value) {
  $$(`[${attr}]`, root).forEach((b) => b.classList.toggle("on", b.getAttribute(attr) === String(value)));
  placeThumbs(root);
}

export function countUp(root = document) {
  $$("[data-count]", root).forEach((el) => {
    const to = +el.dataset.count;
    el.removeAttribute("data-count");
    const t0 = performance.now(), d = 1100;
    const step = (t) => {
      const k = Math.min(1, (t - t0) / d);
      el.textContent = Math.round(to * (1 - Math.pow(1 - k, 3)));
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
}

let fresh = true; // true right after navigation: play the view entrance once
export function paint(html) {
  view.classList.remove("view-in");
  view.innerHTML = html;
  if (fresh) { void view.offsetWidth; view.classList.add("view-in"); fresh = false; }
  placeThumbs(view);
  countUp(view);
}
export const head = (title, sub = "", tools = "") =>
  `<header class="head"><div><h1>${title}</h1>${sub ? `<p class="sub">${sub}</p>` : ""}</div><div class="tools">${tools}</div></header>`;

// selection for scheduling, kept across views
const picked = new Set(JSON.parse(sessionStorage.getItem("picked") || "[]"));
const savePicked = () => sessionStorage.setItem("picked", JSON.stringify([...picked]));

let poller = null;
export function poll(fn, ms = 3000) {
  clearInterval(poller);
  poller = setInterval(() => document.hidden || fn(), ms);
}

// ---------------- create ----------------
const form = {
  url: "", info: null, probing: false, mode: "auto", layout: "auto", start: 0, end: 0, length: "30to60", max_clips: 8,
  lang: "auto", cap_lang: "", captions: true, hook: true, voiceover: true, style: "auto", full: false, drive: null,
};
const MAX_WINDOW = 3600;

function createSkeleton() {
  return `${head("Đang đọc video")}
  <div class="make">
    <div class="col"><section class="glass src"><div class="skel sk-cover"></div><div class="info"><div class="skel sk-line" style="width:85%"></div><div class="skel sk-line" style="width:50%;margin-top:6px"></div></div></section>
      <section class="glass pad stack" style="flex:1">${[...Array(4)].map(() => `<div><div class="skel sk-line" style="width:30%;margin-bottom:12px"></div><div class="skel" style="height:44px;border-radius:16px"></div></div>`).join("")}</section></div>
    <section class="glass pad"><div class="mgrid">${[...Array(12)].map(() => `<div class="demo skel"></div>`).join("")}</div></section></div>`;
}

async function startFrom(url) {
  const f = form;
  f.url = url;
  f.probing = true;
  viewNew();
  try {
    const info = await api(`/api/probe?url=${encodeURIComponent(url)}`);
    f.info = info;
    f.start = 0;
    f.end = Math.min(Math.floor(info.duration), MAX_WINDOW);
    if (info.language && LANGS[info.language.slice(0, 2)]) f.lang = info.language.slice(0, 2);
  } catch (err) { toast(err.message, true); }
  f.probing = false;
  if (location.hash === "" || location.hash === "#/new") { fresh = true; viewNew(); }
}
async function takeFile(file) {
  if (!file?.type.startsWith("video/")) return toast("Cần một file video", true);
  const b = $("#go-btn");
  b.disabled = true;
  const x = new XMLHttpRequest();
  x.open("POST", `/api/upload?name=${encodeURIComponent(file.name)}`);
  x.upload.onprogress = (e) => { b.innerHTML = `${icon("i-loader", "spin")}${Math.round((e.loaded / e.total) * 100)}%`; };
  x.onload = () => (x.status === 200 ? startFrom(JSON.parse(x.response).url) : toast("Không nhận được file", true));
  x.onerror = () => { toast("Không nhận được file", true); b.disabled = false; };
  x.send(file);
}

async function viewNew() {
  const f = form;
  if (f.probing) return paint(createSkeleton());
  const use = sessionStorage.getItem("useStyle");
  if (use) { f.style = use; sessionStorage.removeItem("useStyle"); }
  if (!f.info) {
    const fp = (cls, s) => `<div class="fp ${cls}"><div class="fp-in">${demoBox(`style/${s}`, cls.length > 1 ? "" : "data-play")}</div></div>`;
    paint(`<section class="hero" id="hero">
      <div class="floaters" aria-hidden="true">${fp("l", "volt")}${fp("r", "talk")}${fp("l2", "ink")}${fp("r2", "aurora")}</div>
      <div class="hero-in">
      <h1><span style="--i:1">Video dài</span> <span style="--i:2">thành</span> <span class="hi" style="--i:3">Shorts</span></h1>
      <form class="glass omni rise" style="--i:5" id="omni">
        <button type="button" class="btn icon ghost" id="file-btn" title="Chọn file video">${icon("i-upload")}</button><input type="file" id="file" accept="video/*" hidden>
        <input type="text" id="url" placeholder="Dán link video, hoặc nói bạn muốn làm gì" autocomplete="off">
        <button class="btn lime lg" id="go-btn">${icon("i-sparkles")}<span>Bắt đầu</span></button>
      </form>
    </div></section>`);
    const box = $("#url"), isUrl = (v) => /^(https?:\/\/|\/|www\.)/i.test(v);
    box.focus();
    demos(view);
    box.oninput = () => { const talk = box.value.trim() && !isUrl(box.value.trim()); $("#go-btn").innerHTML = talk ? `${icon("i-chat")}<span>Hỏi Claude</span>` : `${icon("i-sparkles")}<span>Bắt đầu</span>`; };
    const hero = $("#hero");
    hero.onpointermove = (e) => {
      const r = hero.getBoundingClientRect();
      hero.style.setProperty("--mx", ((e.clientX - r.left) / r.width - 0.5).toFixed(3));
      hero.style.setProperty("--my", ((e.clientY - r.top) / r.height - 0.5).toFixed(3));
    };
    hero.ondragover = (e) => { e.preventDefault(); hero.classList.add("drop"); };
    hero.ondragleave = () => hero.classList.remove("drop");
    hero.ondrop = (e) => { e.preventDefault(); hero.classList.remove("drop"); const file = e.dataTransfer.files[0], u = e.dataTransfer.getData("text"); file ? takeFile(file) : isUrl(u) && startFrom(u); };
    $("#file-btn").onclick = () => $("#file").click();
    $("#file").onchange = (e) => takeFile(e.target.files[0]);
    $("#omni").onsubmit = (e) => {
      e.preventDefault();
      const v = box.value.trim();
      if (!v) return;
      if (isUrl(v)) return startFrom(v);
      sessionStorage.setItem("firstWords", v);
      location.hash = "#/chat";
    };
    return;
  }

  const cat = await catalog();
  const info = f.info, dur = Math.floor(info.duration);
  if (f.drive == null) f.drive = (await api("/api/system")).auto_drive;
  paint(`${head("Thiết lập")}
  <div class="make">
    <div class="col">
      <section class="glass src spot">
        <div class="cover">${info.thumb ? `<img src="${esc(info.thumb)}" alt="" referrerpolicy="no-referrer">` : icon("i-film", "lg")}<span class="dur num">${tc(info.duration)}</span>
          <button class="btn sm icon change" id="reset" title="Đổi video">${icon("i-x", "sm")}</button></div>
        <div class="info"><b>${stream(info.title)}</b><span class="meta">${esc(info.channel)}${info.views ? ` · ${nf(info.views)} lượt xem` : ""}</span></div>
      </section>
      <section class="glass pad stack scroll" style="flex:1">
        <div class="range">
          <div class="label">Đoạn xử lý <b id="t-len" class="num"></b></div>
          ${info.heatmap.length ? `<div class="heat" id="heat">${info.heatmap.map((v, i) => `<i style="height:${Math.max(4, v * 100)}%;--i:${i}"></i>`).join("")}</div>` : ""}
          <div class="dual"><div class="track"></div><div class="sel" id="sel"></div>
            <input type="range" id="r-start" min="0" max="${dur}" step="1" value="${f.start}" aria-label="Bắt đầu">
            <input type="range" id="r-end" min="0" max="${dur}" step="1" value="${f.end}" aria-label="Kết thúc"></div>
          <div class="times"><input type="text" id="t-start" class="num" value="${tc(f.start)}"><input type="text" id="t-end" class="num" value="${tc(f.end)}"></div>
        </div>
        <div><div class="label">Độ dài clip</div>${seg(Object.entries(LENGTHS), f.length, "data-length", "full")}</div>
        <div><div class="label">Số clip tối đa</div>${seg([3, 5, 8, 12].map((n) => [n, n]), f.max_clips, "data-max", "full lime")}</div>
        <div class="two"><label class="field">Giọng nói<select id="lang">${Object.entries(LANGS).map(([k, v]) => `<option value="${k}" ${f.lang === k ? "selected" : ""}>${v}</option>`).join("")}</select></label>
          <label class="field">Phụ đề<select id="cap_lang"><option value="">Như giọng nói</option>${Object.entries(LANGS).filter(([k]) => k !== "auto").map(([k, v]) => `<option value="${k}" ${f.cap_lang === k ? "selected" : ""}>${v}</option>`).join("")}</select></label></div>
        <div>
          <label class="toggle">Dựng dày, mở mọi hiệu ứng<input type="checkbox" data-f="full" ${f.full ? "checked" : ""}></label>
          <label class="toggle">Phụ đề<input type="checkbox" data-f="captions" ${f.captions ? "checked" : ""}></label>
          <label class="toggle">Tiêu đề mở đầu<input type="checkbox" data-f="hook" ${f.hook ? "checked" : ""}></label>
          <label class="toggle" title="Chỉ clip gần như không có người nói. Giọng English Narrator, khi chữ là tiếng Anh">Lồng tiếng clip không lời<input type="checkbox" data-f="voiceover" ${f.voiceover ? "checked" : ""}></label>
          <label class="toggle">Gửi clip hay lên Drive<input type="checkbox" data-f="drive" ${f.drive ? "checked" : ""}></label>
        </div>
      </section>
    </div>
    <section class="glass mstyles"><div class="mgrid scroll">
      <button type="button" class="scard rise ${f.style === "auto" ? "on" : ""}" data-style="auto"><div class="demo ready ai-pick">${icon("i-sparkles", "lg")}</div><span>AI chọn từng clip</span></button>
      ${cat.styles.map((s, i) => styleCard(s, f.style === s.id, i + 1)).join("")}</div>
      <div class="cta-bar"><div class="meta" id="summary"></div><button class="btn lime lg" id="create">${icon("i-scissors")}Tạo clip</button></div></section>
  </div>`);
  demos(view);
  const summary = () => { $("#summary").innerHTML = `<b>${f.max_clips} clip</b> · ${LENGTHS[f.length]}<br>${f.style === "auto" ? "AI chọn phong cách" : esc(cat.styles.find((s) => s.id === f.style)?.name || "")}`; };
  summary();
  $("#reset").onclick = () => { f.info = null; fresh = true; viewNew(); };
  $$("[data-style]").forEach((b) => (b.onclick = () => { f.style = b.dataset.style; $$("[data-style]").forEach((x) => x.classList.toggle("on", x === b)); summary(); }));
  $$("[data-length]").forEach((b) => (b.onclick = () => { f.length = b.dataset.length; segPick(b.parentElement, "data-length", f.length); summary(); }));
  $$("[data-max]").forEach((b) => (b.onclick = () => { f.max_clips = +b.dataset.max; segPick(b.parentElement, "data-max", f.max_clips); summary(); }));
  $("#lang").onchange = (e) => (f.lang = e.target.value);
  $("#cap_lang").onchange = (e) => (f.cap_lang = e.target.value);
  $$("[data-f]").forEach((b) => (b.onchange = () => (f[b.dataset.f] = b.checked)));

  const bars = $$("#heat i");
  const draw = () => {
    $("#sel").style.left = `${(f.start / dur) * 100}%`;
    $("#sel").style.width = `${((f.end - f.start) / dur) * 100}%`;
    $("#t-start").value = tc(f.start);
    $("#t-end").value = tc(f.end);
    $("#t-len").textContent = tc(f.end - f.start);
    bars.forEach((el, i) => el.classList.toggle("in", ((i + 0.5) / bars.length) * dur >= f.start && ((i + 0.5) / bars.length) * dur <= f.end));
  };
  const set = (which, v) => {
    v = Math.max(0, Math.min(dur, v));
    if (which === "start") {
      f.start = Math.min(v, dur - 20);
      if (f.end - f.start > MAX_WINDOW) f.end = f.start + MAX_WINDOW;
      if (f.end - f.start < 20) f.end = Math.min(dur, f.start + 20);
    } else {
      f.end = Math.max(v, 20);
      if (f.end - f.start > MAX_WINDOW) f.start = f.end - MAX_WINDOW;
      if (f.end - f.start < 20) f.start = Math.max(0, f.end - 20);
    }
    $("#r-start").value = f.start;
    $("#r-end").value = f.end;
    draw();
  };
  $("#r-start").oninput = (e) => set("start", +e.target.value);
  $("#r-end").oninput = (e) => set("end", +e.target.value);
  $("#t-start").onchange = (e) => { const v = parseTc(e.target.value); v == null ? draw() : set("start", v); };
  $("#t-end").onchange = (e) => { const v = parseTc(e.target.value); v == null ? draw() : set("end", v); };
  draw();

  $("#create").onclick = async () => {
    const btn = $("#create");
    btn.disabled = true;
    btn.innerHTML = `${icon("i-loader", "spin")}Đang gửi`;
    try {
      const { url, mode, layout, start, end, length, max_clips, lang, cap_lang, captions, hook, voiceover, style, full, drive } = f;
      await api("/api/jobs", { method: "POST", body: { url, mode, layout, start, end, length, max_clips, lang, cap_lang, captions, hook, voiceover, style, full, drive } });
      f.info = null;
      f.url = "";
      location.hash = "#/queue";
    } catch (err) {
      toast(err.message, true);
      btn.disabled = false;
      btn.innerHTML = `${icon("i-scissors")}Tạo clip`;
    }
  };
}

// ---------------- queue ----------------
const BOUNDS = [[0, 20], [20, 50], [50, 66], [66, 74], [74, 100]];
function pipe(j) {
  const idx = STEPS.findIndex((s) => s[0] === j.step);
  let bars, now;
  if (j.status === "running") {
    bars = STEPS.map((s, i) => {
      if (i < idx) return `<i class="d"></i>`;
      if (i === idx) {
        const [a, b] = BOUNDS[i];
        return `<i class="r"><b style="width:${Math.max(4, Math.min(100, ((j.progress - a) / (b - a)) * 100))}%"></b></i>`;
      }
      return `<i></i>`;
    }).join("");
    now = `<span class="caret">${(STEPS[idx] || [0, "Đang khởi động"])[1]}</span><span class="pc num">${j.progress}%</span>`;
  } else {
    const cls = j.status === "done" ? "ok" : "";
    bars = STEPS.map(() => `<i class="${cls}"></i>`).join("");
    now = j.status === "done" ? `<span class="st ok">${icon("i-check")}${j.clips} clip</span>`
      : j.status === "failed" ? `<span class="st bad">Lỗi</span>`
      : j.status === "cancelled" ? `<span class="st">Đã huỷ</span>` : `<span class="st">${icon("i-clock")}Đang chờ</span>`;
  }
  return `<div class="bars">${bars}</div><div class="now">${now}</div>`;
}
const jobSig = (j) => `${j.id}:${j.status}:${j.step}`;
function jobRow(j, i) {
  return `<article class="glass job spot rise" style="--i:${i}" data-job="${j.id}">
    <div class="th"><img src="${esc(j.thumb)}" alt="" referrerpolicy="no-referrer"><span class="mc">${icon(MODES[j.mode].icon)}</span></div>
    <div class="t"><b>${esc(j.title)}</b><span class="meta">${esc(j.channel)} · <span class="tc">${tc(j.start)} → ${tc(j.end)}</span></span>${j.error ? `<span class="err" title="${esc(j.error)}">${esc(j.error)}</span>` : ""}</div>
    <div class="pipe">${pipe(j)}</div>
    <div class="acts">
      ${j.status === "done" ? `<a class="btn sm" href="#/job/${j.id}">Xem${icon("i-arrow-right", "sm")}</a>` : ""}
      ${["queued", "running"].includes(j.status) ? `<button class="btn sm icon" data-cancel="${j.id}" title="Huỷ">${icon("i-x", "sm")}</button>` : ""}
      ${["failed", "cancelled"].includes(j.status) ? `<button class="btn sm icon" data-retry="${j.id}" title="Chạy lại">${icon("i-refresh", "sm")}</button>` : ""}
      ${j.status !== "running" ? `<button class="btn sm icon danger" data-del="${j.id}" title="Xoá">${icon("i-trash", "sm")}</button>` : ""}
    </div></article>`;
}

async function viewQueue() {
  let sig = "";
  paint(`${head("Hàng đợi", "Xử lý lần lượt từng video")}<div class="jobs">${[0, 1, 2].map(() => `<div class="glass skel" style="height:110px;border-radius:20px"></div>`).join("")}</div>`);
  const bind = () => {
    $$("[data-cancel]").forEach((b) => (b.onclick = async () => { await api(`/api/jobs/${b.dataset.cancel}/cancel`, { method: "POST" }); render(); }));
    $$("[data-retry]").forEach((b) => (b.onclick = async () => { await api(`/api/jobs/${b.dataset.retry}/retry`, { method: "POST" }); render(); }));
    $$("[data-del]").forEach((b) => (b.onclick = async () => {
      if (!(await ask("Xoá video này cùng toàn bộ clip đã cắt?", null, "Xoá"))) return;
      try {
        const row = b.closest(".job");
        row.style.transition = "opacity .35s, transform .45s var(--ease)";
        row.style.opacity = 0;
        row.style.transform = "translateX(30px)";
        await api(`/api/jobs/${b.dataset.del}`, { method: "DELETE" });
        setTimeout(render, 300);
      } catch (e) { toast(e.message, true); }
    }));
  };
  const render = async () => {
    let jobs;
    try { jobs = await api("/api/jobs"); } catch { return; }
    if (!location.hash.startsWith("#/queue")) return;
    const s = jobs.map(jobSig).join("|");
    if (s === sig) {
      // same rows, same steps: only move the progress, keep animations running
      for (const j of jobs) {
        const row = $(`[data-job="${j.id}"]`);
        if (!row || j.status !== "running") continue;
        const idx = STEPS.findIndex((x) => x[0] === j.step);
        const b = $(".bars i.r b", row);
        if (b && idx >= 0) { const [a, z] = BOUNDS[idx]; b.style.width = `${Math.max(4, Math.min(100, ((j.progress - a) / (z - a)) * 100))}%`; }
        const pc = $(".pc", row);
        if (pc) pc.textContent = `${j.progress}%`;
      }
      return;
    }
    const first = !sig;
    sig = s;
    if (!jobs.length) {
      paint(`${head("Hàng đợi")}<div class="empty-state"><div class="in"><div class="orb">${icon("i-film")}</div><p>Chưa có video nào</p><a class="btn lime" href="#/new">${icon("i-plus")}Tạo clip</a></div></div>`);
      return;
    }
    const html = `${head("Hàng đợi", "Xử lý lần lượt từng video", `<a class="btn lime" href="#/new">${icon("i-plus")}Video mới</a>`)}
      <div class="jobs scroll">${jobs.map((j, i) => jobRow(j, first ? i : 0)).join("")}</div>`;
    if (first) paint(html);
    else {
      // re-render rows without replaying the stagger
      view.innerHTML = html;
      $$(".job", view).forEach((r) => r.classList.remove("rise"));
    }
    bind();
  };
  await render();
  poll(render, 2500);
}

// ---------------- clips (master / detail) ----------------
function clipThumb(c, i) {
  const ready = c.status === "ready";
  return `<article class="cc rise ${c.id === browser.sel ? "on" : ""}" style="--i:${i}" data-clip="${c.id}">
    ${c.thumb_url ? `<img src="${c.thumb_url}" alt="" loading="lazy" decoding="async">` : `<div class="building">${c.status === "failed" ? `<span class="st bad">Dựng lỗi</span>` : `${icon("i-loader", "spin lg")}Đang dựng`}</div>`}
    <button class="pick ${picked.has(c.id) ? "on" : ""}" data-pick="${c.id}" title="Chọn để lên lịch" ${ready ? "" : "hidden"}>${icon("i-check")}</button>
    <div class="foot">${ring(c.score)}<div class="cap">${esc(c.title)}</div></div></article>`;
}

function srcAt(url, sec) {
  if (!url) return "";
  const t = Math.max(0, Math.floor(sec));
  return url + (/youtu\.?be|twitch\.tv/.test(url) ? `${url.includes("?") ? "&" : "?"}t=${t}${/twitch/.test(url) ? "s" : ""}` : "");
}
function clipDetail(c) {
  if (!c) return `<div class="empty-state"><div class="in"><div class="orb">${icon("i-play")}</div><p>Chọn một clip</p></div></div>`;
  const abs = c._abs || 0;
  const ready = c.status === "ready";
  const sigs = Object.entries(c.signals || {}).filter(([k]) => SIG[k]);
  const fellBack = c.layout_used && c.layout && c.layout_used !== c.layout;
  return `<div class="player">
      ${ready ? `<video src="${c.video_url}" poster="${c.thumb_url}" controls playsinline preload="metadata"></video>` : c.thumb_url && !["queued", "rendering"].includes(c.status) ? `<img src="${c.thumb_url}" alt="" title="Video đã xoá khỏi máy">` : `<div class="vph skel"></div>`}
      <div class="facts">
        <div class="score-big">${ring(c.score)}<div class="meta"><span class="tc">${tc(abs + c.start)} → ${tc(abs + c.end)}</span><br>${Math.round(c.secs || c.end - c.start)} giây</div></div>
        <h3>${stream(c.title)}</h3>
        ${sigs.length ? `<div class="sigs">${sigs.map(([k, v], i) => `<div class="s" title="${SIG[k][1]}: hạng ${v}/100 trong video">${icon(SIG[k][0])}<div class="bar"><b style="width:${v}%;--i:${i}"></b></div><span class="num">${v}</span></div>`).join("")}</div>` : ""}
      </div>
    </div>
    <div class="more scroll" id="more">
      ${c._url ? `<a class="src-row" href="${esc(srcAt(c._url, abs + c.start))}" target="_blank" rel="noreferrer" title="Mở video gốc tại ${tc(abs + c.start)}">
        ${c._thumb ? `<img src="${esc(c._thumb)}" alt="" referrerpolicy="no-referrer">` : ""}<span><b>${esc(c._jobTitle || "Video gốc")}</b><span class="meta">Video gốc · mở tại <span class="tc">${tc(abs + c.start)}</span></span></span>${icon("i-external", "sm")}</a>` : ""}
      ${c.hook ? `<div class="hook-pill">${icon("i-zap")}<span>${esc(c.hook)}</span></div>` : ""}
      ${c.voiceover ? `<div class="vo-line">${icon("i-mic")}<span>${esc(c.voiceover)}</span></div>` : ""}
      ${c.reason ? `<div class="why">${stream(c.reason)}</div>` : ""}
      ${c.style ? `<div class="chips"><span class="chip">${icon("i-layers")}${esc(c.style)}</span>${c.topic ? `<span class="chip">${esc(c.topic)}</span>` : ""}${(c.qc || []).filter?.((q) => q.level !== "note").map((q) => `<span class="chip warn">${esc(q.msg)}</span>`).join("") || ""}</div>` : ""}
      ${c.caption_style ? `<div class="chips">
        <span class="chip ${fellBack ? "warn" : ""}" title="${fellBack ? `Thay cho ${esc(tplName("layout", c.layout))}: không nhận ra khung phù hợp` : "Bố cục"}">${icon("i-layout")}${esc(tplName("layout", c.layout_used || c.layout))}</span>
        <span class="chip" title="Phụ đề">${icon("i-type")}${esc(tplName("caption", c.caption_style))}</span>
        <span class="chip" title="Hook">${icon("i-message")}${esc(tplName("hook", c.hook_style))}</span>
        ${c.topic ? `<span class="chip">${esc(c.topic)}</span>` : ""}</div>` : ""}
      ${c.error ? `<div class="err" style="color:var(--red);font-size:12.5px">${esc(c.error)}</div>` : ""}
      ${c.transcript ? `<div class="tx">${esc(c.transcript)}</div>` : ""}
    </div>
    <div class="acts2" id="acts2">
      <button class="btn ${picked.has(c.id) ? "lime" : ""}" data-pick="${c.id}" ${ready ? "" : "disabled"}>${icon("i-check")}${picked.has(c.id) ? "Đã chọn" : "Chọn đăng"}</button>
      ${c.status === "archived" ? "" : `<a class="btn" href="#/edit/${c.id}">${icon("i-pencil")}Phòng dựng</a>`}
      ${ready ? `${c.rev ? "" : `<button class="btn icon" id="edit" title="Sửa nhanh">${icon("i-type")}</button>`}<a class="btn icon" href="/api/clips/${c.id}/download" title="Tải MP4">${icon("i-download")}</a>` : ""}
    </div>`;
}

function editForm(c) {
  const abs = c._abs || 0;
  const sel = (kind, name) => `<label class="field">${KINDS[kind]}<select name="${name}">${tplFor(kind, c._mode).map((t) => `<option value="${t.id}" ${t.id === c[name] ? "selected" : ""}>${esc(t.name)}</option>`).join("")}</select></label>`;
  return `<div class="edit-form fade">
    <label class="field">Tiêu đề<input type="text" name="title" value="${esc(c.title)}"></label>
    <label class="field">Hook trên video<input type="text" name="hook" value="${esc(c.hook)}" placeholder="Để trống = không có"></label>
    <label class="field">Caption khi đăng<textarea name="caption">${esc(c.caption)}</textarea></label>
    <label class="field">Lời lồng tiếng (để trống = không lồng)<textarea name="voiceover">${esc(c.voiceover || "")}</textarea></label>
    ${c._mode ? `<div class="three">${sel("layout", "layout")}${sel("caption", "caption_style")}${sel("hook", "hook_style")}</div>` : ""}
    <div class="two"><label class="field">Bắt đầu<input type="text" class="num" name="start" value="${tc(abs + c.start)}"></label>
      <label class="field">Kết thúc<input type="text" class="num" name="end" value="${tc(abs + c.end)}"></label></div>
  </div>`;
}

const browser = { sel: null, editing: false, clips: [] };

function schedBtn() {
  return picked.size ? `<a class="btn lime" href="#/schedule">${icon("i-calendar")}Lên lịch <span class="num">${picked.size}</span></a>` : "";
}
function refreshSchedBtn() { const el = $("#sched-btn"); if (el) el.innerHTML = schedBtn(); }

function togglePick(id) {
  picked.has(id) ? picked.delete(id) : picked.add(id);
  savePicked();
  $$(`.pick[data-pick="${id}"]`).forEach((b) => b.classList.toggle("on", picked.has(id)));
  const db = $(`#acts2 [data-pick="${id}"]`);
  if (db) { db.classList.toggle("lime", picked.has(id)); db.innerHTML = `${icon("i-check")}${picked.has(id) ? "Đã chọn" : "Chọn đăng"}`; }
  refreshSchedBtn();
}

function showDetail(reload) {
  const c = browser.clips.find((x) => x.id === browser.sel);
  browser.editing = false;
  const d = $("#detail");
  d.innerHTML = clipDetail(c);
  d.classList.remove("fade"); void d.offsetWidth; d.classList.add("fade");
  countUp(d);
  if (!c) return;
  $$("[data-pick]", d).forEach((b) => (b.onclick = () => togglePick(c.id)));
  const redo = $("#redo", d);
  if (redo) redo.onclick = async () => { await api(`/api/clips/${c.id}/rerender`, { method: "POST" }); toast("Đang dựng lại clip"); reload(true); };
  if ($("#edit", d)) $("#edit", d).onclick = () => {
    browser.editing = true;
    $("#more", d).innerHTML = editForm(c);
    $("#acts2", d).innerHTML = `<button class="btn lime" id="save">${icon("i-check")}Lưu</button><button class="btn" id="cancel-edit">Huỷ</button>`;
    $("#cancel-edit", d).onclick = () => showDetail(reload);
    $("#save", d).onclick = async () => {
      const v = (n) => $(`[name=${n}]`, d).value;
      const s = parseTc(v("start")), e = parseTc(v("end"));
      if (s == null || e == null) return toast("Thời gian dạng phút:giây, ví dụ 41:12", true);
      const abs = c._abs || 0;
      const body = { title: v("title"), hook: v("hook"), caption: v("caption") };
      if (v("voiceover").trim() !== (c.voiceover || "").trim()) body.voiceover = v("voiceover").trim();
      for (const k of ["layout", "caption_style", "hook_style"]) {
        const el = $(`[name=${k}]`, d);
        if (el && el.value !== c[k]) body[k] = el.value;
      }
      if (Math.abs(s - abs - c.start) >= 0.5) body.start = s - abs;
      if (Math.abs(e - abs - c.end) >= 0.5) body.end = e - abs;
      const redo = body.hook !== c.hook || body.voiceover != null || ["start", "end", "layout", "caption_style", "hook_style"].some((k) => body[k] != null);
      try {
        await api(`/api/clips/${c.id}`, { method: "PATCH", body });
        toast(redo ? "Đã lưu, đang dựng lại clip" : "Đã lưu");
        browser.editing = false;
        reload(true);
      } catch (err) { toast(err.message, true); }
    };
  };
}

function bindGrid(reload) {
  $$("[data-clip]").forEach((el) => (el.onclick = (e) => {
    if (e.target.closest("[data-pick]")) return;
    if (browser.sel === el.dataset.clip) return;
    browser.sel = el.dataset.clip;
    $$(".cc").forEach((x) => x.classList.toggle("on", x === el));
    showDetail(reload);
  }));
  $$(".cc [data-pick]").forEach((b) => (b.onclick = (e) => { e.stopPropagation(); togglePick(b.dataset.pick); }));
}

const clipsSkeleton = () => `<div class="lib"><div class="lib-list"><div class="clips">${[...Array(10)].map(() => `<div class="cc skel"></div>`).join("")}</div></div>
  <section class="glass detail"><div class="player"><div class="vph skel"></div><div class="facts"><div class="skel" style="width:62px;height:62px;border-radius:50%"></div><div class="skel sk-line" style="width:90%"></div><div class="skel sk-line" style="width:70%"></div></div></div>
  <div class="more"><div class="skel sk-line"></div><div class="skel sk-line" style="width:80%"></div><div class="skel sk-line" style="width:60%"></div></div></section></div>`;

// one master/detail screen for both a job and the whole library
async function clipBrowser({ load, header, bar = () => "", every = 0, key }) {
  browser.sel = null;
  browser.editing = false;
  let sig = null; // null = nothing rendered yet (an empty list is a valid result)
  paint(header({}) + clipsSkeleton());
  const empty = `<div class="empty-state" style="grid-column:1/-1"><div class="in"><div class="orb">${icon("i-film")}</div><p>Chưa có clip</p></div></div>`;
  const reload = async (force = false) => {
    let data;
    try { data = await load(); } catch (e) { paint(`<div class="empty-state"><div class="in"><p>${esc(e.message)}</p></div></div>`); return; }
    if (location.hash !== key) return;
    const s = data.clips.map((c) => `${c.id}:${c.status}:${c.score}:${c.title}:${c.hook}:${c.layout_used}:${c.caption_style}:${c.hook_style}`).join("|");
    if (!force && s === sig) return;
    if (browser.editing && !force) return; // never wipe an open editor
    const first = sig === null || force;
    sig = s;
    browser.clips = data.clips;
    if (!data.clips.some((c) => c.id === browser.sel)) browser.sel = data.clips[0]?.id || null;
    const grid = data.clips.map((c, i) => clipThumb(c, first ? i : 0)).join("") || empty;
    if (!$("#grid")) {
      view.classList.remove("view-in");
      view.innerHTML = header(data) + `<div class="lib">
        <div class="lib-list">${bar(data) ? `<div class="lib-bar">${bar(data)}</div>` : ""}<div class="clips scroll" id="grid"></div></div>
        <section class="glass detail" id="detail"></section></div>`;
      placeThumbs(view);
      data.bind?.();
    }
    const g = $("#grid");
    g.innerHTML = grid;
    if (!first) $$(".cc", g).forEach((r) => r.classList.remove("rise"));
    countUp(g);
    bindGrid(reload);
    refreshSchedBtn();
    showDetail(reload);
  };
  await reload();
  if (every) poll(() => reload(false), every);
  return reload;
}

async function viewJob(id) {
  await bankLoad();
  await clipBrowser({
    key: `#/job/${id}`,
    every: 4000,
    load: async () => {
      const j = await api(`/api/jobs/${id}`);
      return { j, clips: j.clips.map((c) => ({ ...c, _abs: j.start, _mode: j.mode, _url: j.url, _thumb: j.thumb, _jobTitle: j.title, _jobId: j.id })) };
    },
    header: ({ j }) => head("Thư viện", j ? `${j.clips.length} clip từ 1 video` : "", `<span id="sched-btn">${schedBtn()}</span>`),
    bar: ({ j }) => j ? `<div class="vchip"><a class="btn sm icon" href="#/library" title="Tất cả clip">${icon("i-x", "sm")}</a>
      <img src="${esc(j.thumb)}" alt="" referrerpolicy="no-referrer"><span><b>${esc(j.title)}</b><span class="meta">${esc(j.channel)} · ${MODES[j.mode].name}</span></span></div>` : "",
  });
}

async function viewLibrary() {
  await bankLoad();
  let filter = sessionStorage.getItem("libFilter") || "all";
  let reload;
  const count = (all, m) => all.filter((c) => m === "all" || c.mode === m).length;
  reload = await clipBrowser({
    key: "#/library",
    every: 6000,
    load: async () => {
      const all = await api("/api/clips");
      const clips = all.filter((c) => filter === "all" || c.mode === filter).sort((a, b) => b.score - a.score)
        .map((c) => ({ ...c, _abs: c.job_start, _mode: c.mode, _url: c.job_url, _thumb: c.job_thumb, _jobTitle: c.job_title, _jobId: c.job_id }));
      return { clips, all, bind: () => $$("[data-f]").forEach((b) => (b.onclick = () => {
        filter = b.dataset.f;
        sessionStorage.setItem("libFilter", filter);
        segPick(b.parentElement, "data-f", filter);
        reload(true);
      })) };
    },
    header: ({ all }) => head("Thư viện", all ? `${all.length} clip từ ${new Set(all.map((c) => c.job_id)).size} video` : "", `<span id="sched-btn">${schedBtn()}</span>`),
    bar: ({ all }) => all ? seg([["all", `Tất cả <span class="n">${all.length}</span>`], ...Object.entries(MODES).filter(([k]) => count(all, k)).map(([k, m]) => [k, `${icon(m.icon)}${m.name} <span class="n">${count(all, k)}</span>`])], filter, "data-f") : "",
  });
}

// ---------------- schedule ----------------
async function viewSchedule() {
  paint(`${head("Lịch đăng", "Tự đăng đúng giờ khi máy đang bật")}<div class="sched"><div class="glass skel"></div><div class="sched-main"><div class="glass skel"></div><div class="glass skel"></div></div></div>`);
  const [clips, accounts, posts] = await Promise.all([api("/api/clips"), api("/api/accounts"), api("/api/posts")]);
  if (location.hash !== "#/schedule") return;
  const sel = clips.filter((c) => picked.has(c.id) && c.status === "ready");
  const ok = accounts.filter((a) => a.status === "ok");
  const chosen = new Set();   // nothing pre-selected: every post is public, the channel must be picked on purpose
  // start: a day of the coming week + a time; default = next quarter hour at least 10 min ahead
  const soon = new Date(Date.now() + 10 * 60000);
  soon.setMinutes(Math.ceil(soon.getMinutes() / 15) * 15, 0, 0);
  const st = { interval: 120, day: new Date(soon).setHours(0, 0, 0, 0), h: soon.getHours(), m: soon.getMinutes() };
  const SLOTS = [[7, 0], [12, 0], [18, 0], [19, 30], [21, 0]];
  const pad = (n) => String(n).padStart(2, "0");
  const startTs = () => { const d = new Date(st.day); d.setHours(st.h, st.m, 0, 0); return d.getTime(); };
  const dayName = (d, i) => (i === 0 ? "Nay" : i === 1 ? "Mai" : ["CN", "T2", "T3", "T4", "T5", "T6", "T7"][d.getDay()]);
  const channels = [...new Set(sel.map((c) => c.channel).filter(Boolean))];
  const days = [...Array(7)].map((_, i) => { const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + i); return d; });
  const dayKey = (t) => { const d = new Date(t * 1000); d.setHours(0, 0, 0, 0); return +d; };
  const list = [...posts.filter((p) => p.status === "scheduled").reverse(), ...posts.filter((p) => p.status !== "scheduled").slice(0, 30)];
  const stOf = (p) => p.status === "posted" ? `<span class="st ok">Đã đăng</span>` : p.status === "failed" ? `<span class="st bad" title="${esc(p.error)}">Lỗi</span>`
    : p.status === "posting" ? `<span class="st run">${icon("i-loader", "spin")}Đang gửi</span>`
    : p.status === "handed" ? `<span class="st run" title="Muse đang kiểm trùng và lên lịch trong YouTube Studio">${icon("i-loader", "spin")}Muse đang đăng</span>` : `<span class="st">${icon("i-clock")}Chờ</span>`;

  fresh = true;
  paint(`${head("Lịch đăng", "Tự đăng đúng giờ khi máy đang bật")}
  <div class="sched">
    <section class="glass sched-cfg">
      <div class="stack scroll">
        <div><div class="label">Clip đã chọn <b class="num">${sel.length}</b></div>
          ${sel.length ? `<div class="picked">${sel.slice(0, 14).map((c, i) => `<img src="${c.thumb_url}" title="${esc(c.title)}" alt="" style="--i:${i}">`).join("")}</div>`
            : `<a class="btn sm" href="#/library">${icon("i-film", "sm")}Chọn trong thư viện</a>`}</div>
        <div><div class="label">Đăng lên</div><div style="display:grid;gap:8px">
          ${ok.length ? ok.map((a) => `<label class="acc-row"><span class="logo ${a.platform}">${icon(PLATFORM[a.platform].icon)}</span>
            <span class="who"><b>${esc(a.name || a.handle)}</b><span class="meta">${a.via === "muse" ? "YouTube qua Muse" : PLATFORM[a.platform].name} · ${esc(a.handle || "")}${a.topic ? ` · ${esc(a.topic)}` : ""}</span></span>
            <input type="checkbox" class="check" data-acc="${a.id}"></label>`).join("")
            : `<a class="btn sm" href="#/accounts">${icon("i-link", "sm")}Kết nối tài khoản</a>`}</div></div>
        <div><div class="label">Bắt đầu <b id="when"></b></div>
          <div class="days">${days.map((d, i) => `<button type="button" class="dcell ${+d === st.day ? "on" : ""}" data-day="${+d}"><small>${dayName(d, i)}</small><b class="num">${d.getDate()}</b></button>`).join("")}</div>
          <div class="clock">
            <div class="dial" data-unit="h"><button type="button" data-step="1" aria-label="Tăng giờ">${icon("i-chev-up", "sm")}</button><b class="num" id="hh">${pad(st.h)}</b><button type="button" data-step="-1" aria-label="Giảm giờ">${icon("i-chev-down", "sm")}</button></div>
            <span class="colon">:</span>
            <div class="dial" data-unit="m"><button type="button" data-step="15" aria-label="Tăng phút">${icon("i-chev-up", "sm")}</button><b class="num" id="mm">${pad(st.m)}</b><button type="button" data-step="-15" aria-label="Giảm phút">${icon("i-chev-down", "sm")}</button></div>
            <div class="slots">${SLOTS.map(([h, m]) => `<button type="button" class="slot" data-slot="${h}:${m}">${h}:${pad(m)}</button>`).join("")}</div>
          </div>
          <div class="plan meta" id="plan"></div>
        </div>
        <div><div class="label">Giãn cách</div>${seg([[0, "0"], [60, "1h"], [120, "2h"], [240, "4h"], [1440, "1 ngày"]], st.interval, "data-int", "full")}</div>
        <div><div class="label">Ghi nguồn</div><input type="text" id="credit" value="${channels.length === 1 ? esc(`Nguồn: ${channels[0]}`) : ""}" placeholder="Nguồn: tên kênh gốc"></div>
      </div>
      <div class="cta-bar"><button class="btn lime lg block" id="go" ${sel.length && ok.length ? "" : "disabled"}>${icon("i-calendar")}${sel.length * ok.length ? `Lên lịch <span class="num">${sel.length * ok.length}</span> bài` : "Lên lịch"}</button></div>
    </section>
    <div class="sched-main">
      <section class="glass week">${days.map((d, di) => {
        const ev = posts.filter((p) => dayKey(p.scheduled_at) === +d).sort((a, b) => a.scheduled_at - b.scheduled_at);
        return `<div class="day ${di === 0 ? "today" : ""} ${+d === st.day ? "pick" : ""}" data-wday="${+d}"><div class="dh"><small>${d.toLocaleDateString("vi-VN", { weekday: "short" })}</small><b class="num">${d.getDate()}</b></div>
          ${ev.map((p, i) => `<div class="ev ${p.platform} ${p.status}" style="--i:${i + di}" title="${esc(p.clip_title)}"><div class="h">${icon(PLATFORM[p.platform].icon)}<span class="num">${new Date(p.scheduled_at * 1000).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}</span></div><div class="tt">${esc(p.clip_title || "")}</div></div>`).join("")}<div class="ghosts" data-g="${+d}"></div></div>`;
      }).join("")}</section>
      <section class="glass feed"><div class="hd label">Bài đăng</div><div class="rows">
        ${list.map((p, i) => `<div class="r rise" style="--i:${i}"><span class="logo ${p.platform}">${icon(PLATFORM[p.platform].icon)}</span>
          <span class="tt">${esc(p.clip_title || "(đã xoá)")}</span><span class="meta">${esc(p.account_name || p.account_handle || "")}</span>
          <span class="meta num">${fmtDate(p.posted_at || p.scheduled_at)}</span>
          <span class="acts">${stOf(p)}
            ${p.url ? `<a class="btn sm icon" href="${esc(p.url)}" target="_blank" rel="noreferrer" title="Mở">${icon("i-external", "sm")}</a>` : ""}
            ${p.status === "failed" ? `<button class="btn sm icon" data-retry-post="${p.id}" title="Đăng lại">${icon("i-refresh", "sm")}</button>` : ""}
            ${["scheduled", "failed"].includes(p.status) ? `<button class="btn sm icon danger" data-del-post="${p.id}" title="Bỏ">${icon("i-trash", "sm")}</button>` : ""}</span></div>`).join("")
          || `<div class="none2">Chưa có bài đăng</div>`}
      </div></section>
    </div>
  </div>`);

  $$("[data-acc]").forEach((b) => (b.onchange = () => { b.checked ? chosen.add(b.dataset.acc) : chosen.delete(b.dataset.acc); refresh(); }));
  const go = $("#go");
  const fmtT = (t) => new Date(t).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
  const fmtD = (t) => new Date(t).toLocaleDateString("vi-VN", { weekday: "short", day: "2-digit", month: "2-digit" });
  const refresh = () => {
    const t0 = startTs(), past = t0 < Date.now() + 60000;
    $("#hh").textContent = pad(st.h);
    $("#mm").textContent = pad(st.m);
    $$("[data-day]").forEach((b) => b.classList.toggle("on", +b.dataset.day === st.day));
    $$("[data-wday]").forEach((b) => b.classList.toggle("pick", +b.dataset.wday === st.day));
    $$("[data-slot]").forEach((b) => b.classList.toggle("on", b.dataset.slot === `${st.h}:${st.m}`));
    $("#when").textContent = `${fmtD(t0)} · ${fmtT(t0)}`;
    $("#when").classList.toggle("bad", past);
    const times = sel.map((_, i) => t0 + i * st.interval * 60000);
    const last = times[times.length - 1];
    $("#plan").innerHTML = past ? `<span class="warn">Giờ này đã qua, chọn giờ muộn hơn</span>`
      : !sel.length ? "Chọn clip để xem lịch dự kiến"
      : sel.length === 1 || !st.interval ? `${sel.length} clip đăng cùng lúc ${fmtT(t0)}`
      : `${sel.length} clip · bài cuối ${fmtD(last)} ${fmtT(last)}`;
    $$(".ghosts").forEach((g) => (g.innerHTML = ""));
    if (!past) times.forEach((t, i) => {
      const g = $(`[data-g="${new Date(t).setHours(0, 0, 0, 0)}"]`);
      if (g) g.insertAdjacentHTML("beforeend", `<div class="ev ghost" style="--i:${i}"><div class="h">${icon("i-clock")}<span class="num">${fmtT(t)}</span></div><div class="tt">${esc(sel[i].title)}</div></div>`);
    });
    go.disabled = past || !(sel.length && chosen.size);
    go.innerHTML = `${icon("i-calendar")}${sel.length && chosen.size ? `Lên lịch <span class="num">${sel.length * chosen.size}</span> bài` : chosen.size ? "Lên lịch" : "Chọn kênh để đăng"}`;
  };
  const setDay = (d) => { st.day = +d; refresh(); };
  $$("[data-day]").forEach((b) => (b.onclick = () => setDay(b.dataset.day)));
  $$("[data-wday]").forEach((b) => (b.onclick = (e) => { if (!e.target.closest("button,a")) setDay(b.dataset.wday); }));
  const step = (unit, n) => {
    if (unit === "h") st.h = (st.h + n + 24) % 24;
    else { const t = st.h * 60 + Math.round(st.m / 15) * 15 + n; const v = (t + 1440) % 1440; st.h = Math.floor(v / 60); st.m = v % 60; }
    const el = $(unit === "h" ? "#hh" : "#mm");
    el.classList.remove("tick-up", "tick-down"); void el.offsetWidth; el.classList.add(n > 0 ? "tick-up" : "tick-down");
    refresh();
  };
  $$(".dial").forEach((d) => {
    $$("[data-step]", d).forEach((b) => (b.onclick = () => step(d.dataset.unit, +b.dataset.step)));
    d.addEventListener("wheel", (e) => { e.preventDefault(); step(d.dataset.unit, (e.deltaY < 0 ? 1 : -1) * (d.dataset.unit === "h" ? 1 : 15)); }, { passive: false });
  });
  $$("[data-slot]").forEach((b) => (b.onclick = () => { [st.h, st.m] = b.dataset.slot.split(":").map(Number); refresh(); }));
  $$("[data-int]").forEach((b) => (b.onclick = () => { st.interval = +b.dataset.int; segPick(b.parentElement, "data-int", st.interval); refresh(); }));
  $$("[data-del-post]").forEach((b) => (b.onclick = async () => { await api(`/api/posts/${b.dataset.delPost}`, { method: "DELETE" }); viewSchedule(); }));
  $$("[data-retry-post]").forEach((b) => (b.onclick = async () => { await api(`/api/posts/${b.dataset.retryPost}/retry`, { method: "POST" }); viewSchedule(); }));
  go.onclick = async () => {
    if (!chosen.size) return toast("Chọn ít nhất một kênh", true);
    const names = ok.filter((a) => chosen.has(a.id)).map((a) => `${a.name || a.handle} (${a.handle || PLATFORM[a.platform].name})`);
    const viaMuse = ok.some((a) => chosen.has(a.id) && a.via === "muse");
    if (!(await ask(`Đăng ${sel.length * chosen.size} bài lên:\n- ${names.join("\n- ")}\n\n${viaMuse ? "Bài YouTube được giao cho Muse ngay để lên lịch trong Studio." : ""}Tiếp tục?`, null, "Đồng ý"))) return;
    if (startTs() < Date.now() + 60000) return toast("Giờ này đã qua", true);
    go.disabled = true;
    try {
      const at = startTs() / 1000;
      const r = await api("/api/posts", { method: "POST", body: {
        clip_ids: sel.map((c) => c.id), account_ids: [...chosen], start_at: at, interval_min: st.interval, credit: $("#credit").value.trim() } });
      picked.clear();
      savePicked();
      toast(`Đã lên lịch ${r.created.length} bài đăng`);
      viewSchedule();
    } catch (e) { toast(e.message, true); go.disabled = false; }
  };
  refresh();
  poll(async () => {
    if (location.hash !== "#/schedule") return;
    const now = await api("/api/posts");
    if (JSON.stringify(now.map((p) => p.status)) !== JSON.stringify(posts.map((p) => p.status))) viewSchedule();
  }, 8000);
}

// ---------------- template bank ----------------
// ---------------- accounts ----------------
async function viewAccounts() {
  let sig = null;
  const ui = { login: null, cookieOpen: false, quota: {} };
  paint(`${head("Tài khoản", "Kênh đăng bài và AI làm việc cho ClipForge")}<div class="plats">${[0, 1, 2].map(() => `<div class="glass skel plat"></div>`).join("")}</div>`);
  const row = (a, extra = "") => `<div class="acc-row">
      <span class="who"><b>${esc(a.name || (a.status === "connecting" ? "Đang chờ đăng nhập…" : ""))}</b><span class="meta">${esc(a.handle || "")}${a.topic ? ` · ${esc(a.topic)}` : ""}${a.status === "error" ? ` · ${esc(a.error)}` : ""}</span></span>
      ${a.status === "connecting" ? `<span class="st run">${icon("i-loader", "spin")}Đang nối</span>` : a.status === "ok" ? `<span class="st ok">${icon("i-check")}Sẵn sàng</span>` : `<span class="st bad">Lỗi</span>`}
      ${extra}</div>`;
  const render = async (force = false) => {
    const [accs, muse, ai] = await Promise.all([api("/api/accounts"), api("/api/muse"), api("/api/ai")]);
    if (location.hash !== "#/accounts") return;
    const s = JSON.stringify([accs, muse, ai, ui]);
    const typing = view.contains(document.activeElement) && /INPUT|TEXTAREA/.test(document.activeElement.tagName);
    if (!force && (s === sig || typing)) return;
    const first = sig == null;
    sig = s;
    const tik = accs.filter((a) => a.platform === "tiktok");
    const yt = accs.filter((a) => a.platform === "youtube" && a.via === "muse");
    const syncing = muse.sync?.status === "running";
    const cards = [
      `<section class="glass plat tiktok"><span class="glow"></span>
        <div class="ph"><span class="logo tiktok">${icon("b-tiktok")}</span><div><h3>TikTok</h3><span class="meta">${tik.length ? `${tik.length} kênh` : "Chưa kết nối"}</span></div></div>
        <div class="list">${tik.map((a) => row(a, `<button class="btn sm icon danger" data-rm="${a.id}" title="Ngắt kết nối">${icon("i-trash", "sm")}</button>`)).join("") || `<div class="none">${icon("b-tiktok", "lg")}Chưa có kênh</div>`}</div>
        <div class="howto">Mở cửa sổ Chrome để đăng nhập. Phiên được lưu riêng cho từng kênh.</div>
        <button class="btn lime lg block" data-add="tiktok">${icon("i-plus")}Kết nối TikTok</button></section>`,
      `<section class="glass plat youtube"><span class="glow"></span>
        <div class="ph"><span class="logo youtube">${icon("b-youtube")}</span><div><h3>YouTube · qua Muse</h3><span class="meta">${yt.length ? `${yt.length} kênh Muse quản lý` : "Chưa đồng bộ kênh"}</span></div></div>
        <div class="list scroll">${yt.map((a) => row(a)).join("") || `<div class="none">${icon("b-youtube", "lg")}Bấm đồng bộ để lấy kênh từ Muse</div>`}</div>
        <div class="howto">Muse tự kiểm trùng trong Studio rồi lên lịch đăng; ClipForge gửi file + tiêu đề + giờ vào <a href="${esc(muse.thread_url)}" target="_blank" rel="noreferrer" class="lnk">thread Muse</a>.
          Cookie muse.ai: ${muse.cookies ? `<b class="okc">đã có</b>` : `<b class="badc">chưa có</b>`} · <a href="#" id="ck" class="lnk">${ui.cookieOpen ? "đóng" : "cập nhật"}</a>
          ${muse.sync?.status === "error" ? `<br><span class="badc">${esc(muse.sync.error)}</span>` : ""}</div>
        ${ui.cookieOpen ? `<div class="paste"><textarea id="ck-raw" placeholder="Dán JSON cookie muse.ai (Cookie-Editor → Export → JSON)"></textarea><button class="btn sm" id="ck-save">${icon("i-check", "sm")}Lưu cookie</button></div>` : ""}
        <button class="btn indigo lg block" id="sync" ${muse.cookies && !syncing ? "" : "disabled"}>${syncing ? `${icon("i-loader", "spin")}Muse đang trả lời…` : `${icon("i-refresh")}Đồng bộ kênh từ Muse`}</button></section>`,
      `<section class="glass plat ai"><span class="glow"></span>
        <div class="ph"><span class="logo ai">${icon("i-sparkles")}</span><div><h3>Tài khoản agy</h3><span class="meta">Chọn AI cho từng việc ở <a href="#/ai">Cắm AI</a></span></div></div>
        <div class="list scroll">${ai.accounts.map((a) => `<div class="acc-row"><span class="who"><b>${esc(a.email)}</b><span class="meta">${a.kind === "agy_login" ? "Phiên đăng nhập của agy · chỉ chạy khi agy đang là tài khoản này" : ui.quota[a.email] || "Tài khoản agy của ClipForge"}</span></span>
            ${a.kind === "agy_login" ? "" : `<button class="btn sm" data-q="${esc(a.email)}">Quota</button>`}<button class="btn sm icon danger" data-airm="${esc(a.email)}" title="Gỡ">${icon("i-trash", "sm")}</button></div>`).join("")
          || `<div class="none">${icon("i-sparkles", "lg")}Chưa có tài khoản agy riêng</div>`}</div>
        ${ui.login ? `<div class="paste"><span class="meta">Đăng nhập trong tab vừa mở, rồi dán URL trang cuối (bắt đầu bằng https://antigravity.google/oauth-callback?code=…)</span>
            <input type="text" id="cb" placeholder="https://antigravity.google/oauth-callback?code=..."><div class="row2"><button class="btn sm lime" id="cb-ok">${icon("i-check", "sm")}Xác nhận</button><button class="btn sm" id="cb-x">Huỷ</button></div></div>`
          : `<div class="howto">agy chỉ dùng tài khoản thêm ở đây, không đụng tài khoản agyxt chung của máy.</div>`}
        <button class="btn lg block" id="ai-add">${icon("i-plus")}Thêm tài khoản agy</button></section>`,
    ];
    const html = `${head("Tài khoản", "Kênh đăng bài và AI làm việc cho ClipForge")}<div class="plats">${cards.map((c, i) => c.replace('class="glass plat', `style="--i:${i}" class="${first ? "rise " : ""}glass plat`)).join("")}</div>`;
    if (first) paint(html); else { view.innerHTML = html; placeThumbs(view); }

    $$("[data-add]").forEach((b) => (b.onclick = async () => {
      b.disabled = true;
      try { await api("/api/accounts", { method: "POST", body: { platform: b.dataset.add } }); toast("Đăng nhập TikTok trong cửa sổ Chrome vừa mở"); } catch (e) { toast(e.message, true); }
      render(true);
    }));
    $$("[data-rm]").forEach((b) => (b.onclick = async () => {
      if (!(await ask("Ngắt kết nối tài khoản này? Bài đã lên lịch cho nó sẽ bị bỏ.", null, "Đồng ý"))) return;
      await api(`/api/accounts/${b.dataset.rm}`, { method: "DELETE" });
      render(true);
    }));
    $("#ck").onclick = (e) => { e.preventDefault(); ui.cookieOpen = !ui.cookieOpen; render(true); };
    const ckSave = $("#ck-save");
    if (ckSave) ckSave.onclick = async () => {
      try { await api("/api/muse/cookies", { method: "POST", body: { raw: $("#ck-raw").value } }); ui.cookieOpen = false; toast("Đã lưu cookie muse.ai"); render(true); }
      catch (e) { toast(e.message, true); }
    };
    $("#sync").onclick = async () => { await api("/api/muse/sync", { method: "POST", body: { ask: true } }); toast("Đã hỏi Muse danh sách kênh, chờ Muse trả lời"); render(true); };
    $("#ai-add").onclick = async () => {
      try { ui.login = await api("/api/ai/login", { method: "POST" }); window.open(ui.login.url, "_blank", "noopener"); render(true); }
      catch (e) { toast(e.message, true); }
    };
    const cbOk = $("#cb-ok");
    if (cbOk) {
      cbOk.onclick = async () => {
        cbOk.disabled = true;
        try { const r = await api("/api/ai/login/finish", { method: "POST", body: { pasted: $("#cb").value, state: ui.login.state } }); ui.login = null; toast(`Đã thêm ${r.email}`); render(true); }
        catch (e) { toast(e.message, true); cbOk.disabled = false; }
      };
      $("#cb-x").onclick = () => { ui.login = null; render(true); };
    }
    $$("[data-q]").forEach((b) => (b.onclick = async () => {
      b.disabled = true;
      try {
        const q = await api(`/api/ai/accounts/${encodeURIComponent(b.dataset.q)}/quota`);
        ui.quota[b.dataset.q] = Object.keys(q).length ? `Còn ${Math.round(q.gemini_5h ?? 0)}% (5h) · ${Math.round(q.gemini_weekly ?? 0)}% (tuần)` : "Không đọc được quota";
      } catch (e) { ui.quota[b.dataset.q] = e.message; }
      render(true);
    }));
    $$("[data-airm]").forEach((b) => (b.onclick = async () => {
      if (!(await ask(`Gỡ ${b.dataset.airm} khỏi ClipForge?`, null, "Đồng ý"))) return;
      await api(`/api/ai/accounts/${encodeURIComponent(b.dataset.airm)}`, { method: "DELETE" });
      render(true);
    }));
  };
  await render();
  poll(() => render(), 4000);
}

// ---------------- shell ----------------
const heat = (v) => (v >= 90 ? "hot" : v >= 70 ? "warm" : "");
async function quota(refresh = false) {
  const el = $("#sys");
  if (!el.firstChild) {
    const c = (cls, r) => `<circle class="${cls}" cx="23" cy="23" r="${r}" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/>`;
    el.innerHTML = `<button class="quota" aria-label="Quota Claude"><div class="gauge"><svg viewBox="0 0 46 46"><circle class="bgc" cx="23" cy="23" r="21"/><circle class="bgc" cx="23" cy="23" r="16.5"/>${c("fg", 21)}${c("week", 16.5)}</svg><span class="num">–</span></div><div class="qpop"></div></button>`;
    $(".quota", el).onclick = () => quota(true);
  }
  let q;
  try { q = await api(`/api/quota${refresh ? "?refresh=1" : ""}`); } catch { return; }
  const s = q.session?.used ?? 0, w = q.week?.used ?? 0;
  $(".gauge span", el).textContent = q.error ? "–" : q.loading ? "…" : `${s}%`;
  for (const [cls, v] of [["fg", s], ["week", w]]) { const c = $(`.${cls}`, el); c.style.strokeDashoffset = 100 - v; c.style.opacity = v ? 1 : 0; c.setAttribute("class", `${cls} ${heat(v)}`); }
  const row = (name, x, cls) => `<p><span>${name}</span><em>${x?.used ?? 0}%</em><i class="${cls} ${heat(x?.used ?? 0)}" style="--v:${x?.used ?? 0}"></i><small>${x?.resets ? `Làm mới ${esc(x.resets)}` : "Chưa bắt đầu phiên"}</small></p>`;
  $(".qpop", el).innerHTML = `<b>Quota Claude đã dùng${q.profile ? ` · ${esc(q.profile)}` : ""}</b>${q.error ? `<small>${esc(q.error)}</small>` : row("Phiên 5 giờ", q.session, "") + row("Tuần này", q.week, "week")}`;
  if (q.loading) setTimeout(quota, 2500);
}
async function sys() {
  if (document.hidden) return;
  try {
    const s = await api("/api/system"), b = $("#nav-queued"), n = s.queued + (s.current?.kind === "job" ? 1 : 0);
    b.hidden = !n;
    b.textContent = n;
  } catch {}
}
$("#theme").onclick = () => {
  const d = document.documentElement, next = d.dataset.theme === "light" ? "dark" : "light";
  d.classList.add("flip");
  d.dataset.theme = next;
  localStorage.setItem("theme", next);
  requestAnimationFrame(() => requestAnimationFrame(() => d.classList.remove("flip")));
};

function moveGlow() {
  const on = $(".rail nav a.on"), g = $("#nav-glow");
  if (!on) { g.style.opacity = 0; return; }
  g.style.opacity = 1;
  g.style.transform = `translateY(${on.offsetTop}px)`;
}

export function route() {
  clearInterval(poller);
  leaveStudio();
  leaveChat();
  leaveAI();
  fresh = true;
  const h = location.hash || "#/new";
  const [, name, arg] = h.split("/");
  $$(".rail nav a").forEach((a) => a.classList.toggle("on", a.dataset.nav === ({ job: "library", edit: "library", templates: "bank" }[name] || name)));
  moveGlow();
  ({ new: viewNew, queue: viewQueue, library: viewLibrary, schedule: viewSchedule, accounts: viewAccounts, bank: viewBank, templates: viewBank, job: () => viewJob(arg), edit: () => viewStudio(arg), chat: () => viewChat(arg || ""), ai: viewAI, autopilot: viewAutopilot }[name] || viewNew)();
}

// cursor spotlight on glass surfaces
document.addEventListener("pointermove", (e) => {
  const el = e.target.closest?.(".spot");
  if (!el) return;
  const r = el.getBoundingClientRect();
  el.style.setProperty("--x", `${e.clientX - r.left}px`);
  el.style.setProperty("--y", `${e.clientY - r.top}px`);
}, { passive: true });
// drop one-shot entrance classes so hover transforms and backdrop blur work afterwards
document.addEventListener("animationend", (e) => {
  if (e.animationName === "rise") e.target.classList.remove("rise");
  if (e.animationName === "viewIn" && e.target.parentElement === view && e.target === view.lastElementChild) view.classList.remove("view-in");
});
window.addEventListener("resize", () => { placeThumbs(); moveGlow(); });
window.addEventListener("hashchange", route);
document.fonts?.ready.then(() => placeThumbs());
route();
sys();
quota();
setInterval(sys, 5000);
setInterval(() => document.hidden || quota(), 60000);
