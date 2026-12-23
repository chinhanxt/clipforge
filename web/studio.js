// Phòng dựng: the clip in the middle, Claude on the left, templates on the right, timeline below. Every change is an
// operation sent to the server (the same ones Claude uses) and comes back as a new version.
import { $, $$, api, ask, esc, icon, paint, toast } from "./app.js";
import { Player } from "/engine/player.js";
import { Chat, listen } from "./chat.js";
import { catalog, demoBox, demos, styleCard } from "./bank.js";

let S = null;                                                 // everything about the open clip
export function leaveStudio() { if (!S) return; S.off.abort(); S.player?.destroy(); S = null; }
const t1 = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, "0")}`;
const ago = (t) => { const m = Math.round((Date.now() / 1000 - t) / 60); return m < 1 ? "vừa xong" : m < 60 ? `${m} phút trước` : m < 1440 ? `${Math.round(m / 60)} giờ trước` : `${Math.round(m / 1440)} ngày trước`; };

export async function viewStudio(id) {
  leaveStudio();
  const me = (S = { id, off: new AbortController(), notes: [], sel: null, tab: "chat", side: "style", mark: {} });
  paint(`<div class="room loading"><header class="rbar"><a class="btn sm icon" href="#/library" title="Về thư viện">${icon("i-arrow-left", "sm")}</a><div class="skel sk-line" style="width:300px;height:18px"></div></header>
    <section class="glass rl"><div class="skel" style="flex:1;margin:18px;border-radius:14px"></div></section><section class="rstage"><div class="skel" style="height:100%;aspect-ratio:9/16;border-radius:18px"></div></section>
    <section class="glass rr"><div class="skel" style="flex:1;margin:18px;border-radius:14px"></div></section><section class="glass rtime"><div class="skel" style="flex:1;margin:18px;border-radius:10px"></div></section><p class="ropen" id="ropen"></p></div>`);
  let d, clip;
  try { [d, clip] = await Promise.all([api(`/api/edit/${id}`), api(`/api/clips/${id}`)]); } catch (e) { return toast(e.message, true); }
  if (S !== me) return;
  if (!d.open) {
    $("#ropen").innerHTML = `<span class="caret">Đang lấy lại cảnh gốc của clip</span>`;
    listen("open", (e) => { if (e.clip === id) e.state === "ready" ? viewStudio(id) : ($("#ropen").textContent = e.error || "Không mở được clip"); }, me.off.signal);
    try { const r = await api(`/api/edit/${id}/open`, { method: "POST" }); if (r.state === "ready" && S === me) viewStudio(id); } catch (e) { $("#ropen").textContent = e.message; }
    return;
  }
  Object.assign(S, { d, clip, cat: await catalog() });
  if (S !== me) return;
  shell();
}

function shell() {
  const { clip } = S;
  paint(`<div class="room">
    <header class="rbar"><a class="btn sm icon" href="#/library" title="Về thư viện">${icon("i-arrow-left", "sm")}</a><input class="rtitle" id="title" value="${esc(clip.title)}" aria-label="Tiêu đề">
      <span class="rstate meta" id="state"></span>
      <button class="btn sm icon" id="undo" title="Lùi một bản (Ctrl Z)">${icon("i-undo", "sm")}</button>
      <button class="btn sm" id="check">${icon("i-shield", "sm")}Soát lỗi</button><button class="btn sm" id="again">${icon("i-sparkles", "sm")}Dựng lại</button>
      <button class="btn lime" id="render">${icon("i-download", "sm")}Xuất video</button></header>
    <section class="glass rl"><div class="rtabs" id="ltabs">${[["chat", "Trò chuyện"], ["words", "Lời thoại"], ["vers", "Phiên bản"]].map(([k, x]) => `<button data-l="${k}">${x}</button>`).join("")}</div>
      <div class="rpane" id="p-chat"></div><div class="rpane scroll" id="p-words"></div><div class="rpane scroll" id="p-vers"></div></section>
    <section class="rstage"><div class="screen" id="screen"></div>
      <div class="transport"><button class="btn sm icon" id="play" title="Phát (Space)">${icon("i-play", "sm")}</button><span class="num" id="clock"></span><button class="btn sm" id="note" title="Ghim ghi chú tại đây (M)">${icon("i-pin", "sm")}Ghi chú</button></div></section>
    <section class="glass rr"><div class="rtabs" id="rtabs">${[["style", "Phong cách"], ["add", "Thêm mẫu"], ["item", "Chỉnh"]].map(([k, x]) => `<button data-r="${k}">${x}</button>`).join("")}</div><div class="rpane scroll on" id="side"></div></section>
    <section class="glass rtime" id="time" tabindex="0"></section></div>`);
  S.player = new Player($("#screen"));
  const p = S.player, sig = S.off.signal;
  p.addEventListener("time", tick);
  ["play", "pause"].forEach((e) => p.addEventListener(e, () => { $("#play").innerHTML = icon(p.playing ? "i-pause" : "i-play", "sm"); }));
  S.chat = new Chat($("#p-chat"), { clip: S.id, signal: sig, context: () => `Open clip: ${S.id}. Playhead at ${p.t.toFixed(1)}s.${S.sel ? ` Selected item: ${S.sel}.` : ""}`,
    ideas: ["Tiêu đề gắt hơn", "Bỏ các đoạn im lặng", "Thêm một đồ hoạ minh hoạ con số", "Đổi sang phong cách điện ảnh", "Xem lại clip và sửa chỗ chưa ổn"] });
  api(`/api/chats?clip=${S.id}`).then((l) => l[0] && !S?.chat.id && S?.chat.open(l[0].id));
  $$("[data-l]").forEach((b) => (b.onclick = () => left(b.dataset.l)));
  $$("[data-r]").forEach((b) => (b.onclick = () => right(b.dataset.r)));
  $("#play").onclick = () => p.toggle();
  $("#note").onclick = () => addNote();
  $("#render").onclick = async () => { try { await api(`/api/edit/${S.id}/render`, { method: "POST" }); state("Đang chờ xuất"); watch(); } catch (e) { toast(e.message, true); } };
  $("#undo").onclick = undo;
  $("#title").onchange = (e) => api(`/api/clips/${S.id}`, { method: "PATCH", body: { title: e.target.value } }).then(() => toast("Đã lưu tiêu đề"));
  $("#check").onclick = check;
  $("#again").onclick = again;
  $("#screen").onclick = (e) => pickOnScreen(e);
  document.addEventListener("keydown", keys, { signal: sig });
  listen("clip", async (e) => { if (e.clip === S?.id && e.by && e.by !== "Bạn") { take(await api(`/api/edit/${S.id}`)); state(`${e.by}: ${e.note}`); } }, sig);
  listen("proxy", (e) => { if (e.clip === S?.id && e.state === "ready") { S.d.proxy = e; draw(); } }, sig);
  left("chat"); right("style"); draw(); timeline(); words(); versions();
  if (["queued", "rendering"].includes(S.clip.status)) watch(); else state(rendered() ? "Đã xuất bản này" : "Chưa xuất");
}
const rendered = () => S.clip.rendered === S.d.edit.rev;
const state = (t) => { const e = $("#state"); if (e) e.textContent = t; };

async function draw() {
  const { d, player } = S, note = d.proxy.state !== "ready" ? (d.proxy.url ? "Đang tách người khỏi nền" : "Đang chuẩn bị hình") : "";
  $("#screen").dataset.note = note;
  if (d.proxy.url) await player.load(d.comp, { src: d.proxy.url, stack: d.proxy.stack, sfx: "/api/sfx/", vo: d.comp.sound.vo?.url });
}
function take(d) {                                            // a new version arrived
  const old = S.d;
  S.d = { ...old, ...d };
  draw(); timeline(); words(); versions(); if (S.side !== "add") right(S.side);
}
async function ops(list, note) {
  try { take(await api(`/api/edit/${S.id}/ops`, { method: "POST", body: { ops: list, note } })); state(note); return true; } catch (e) { toast(e.message, true); timeline(); return false; }
}
async function undo() {
  const v = S.d.versions, cur = v.at(-1), back = /^Quay lại bản (\d+)/.exec(cur?.note), n = (back ? +back[1] : cur?.n) - 1;
  if (n < 1) return toast("Đây là bản đầu tiên");
  try { take(await api(`/api/edit/${S.id}/restore/${n}`, { method: "POST" })); state(`Quay lại bản ${n}`); } catch (e) { toast(e.message, true); }
}
async function watch() {
  clearInterval(S.w);
  const me = S, go = async () => {
    const c = await api(`/api/clips/${me.id}`).catch(() => null);
    if (S !== me || !c) return clearInterval(me.w);
    S.clip = c;
    if (c.status === "rendering") state(`Đang xuất ${c.progress || 0}%`); else if (c.status === "queued") state("Đang chờ xuất");
    else { clearInterval(me.w); if (c.error) return state(`Xuất lỗi: ${c.error}`); $("#state").innerHTML = `Đã xuất xong · <a href="/api/clips/${me.id}/download">Tải MP4</a>`; }
  };
  me.w = setInterval(go, 1500); go(); me.off.signal.addEventListener("abort", () => clearInterval(me.w));
}
async function check() {
  $("#check").disabled = true;
  try {
    const f = await api(`/api/edit/${S.id}/check`);
    if (!f.length) toast("Không thấy lỗi nào");
    else { left("chat"); S.chat.add(`<div class="ai"><p>Soát thấy ${f.length} chỗ:</p><ul>${f.map((x) => `<li><a class="at" data-t="${x.t}">${t1(x.t)}</a> ${esc(x.msg)}</li>`).join("")}</ul></div>`); $$(".at", $("#p-chat")).forEach((a) => (a.onclick = () => S.player.seek(+a.dataset.t))); }
  } catch (e) { toast(e.message, true); }
  $("#check").disabled = false;
}
async function again() {
  const wish = await ask("Muốn bản dựng mới thế nào? Để trống: đạo diễn tự chọn.", "", "Dựng lại");
  if (wish === null) return;
  $("#again").disabled = true; state("Đạo diễn đang dựng lại");
  try { take(await api(`/api/edit/${S.id}/redirect`, { method: "POST", body: { wish } })); state("Đã dựng lại"); } catch (e) { toast(e.message, true); state(""); }
  $("#again") && ($("#again").disabled = false);
}

// ---------- left: chat, transcript, versions ----------
function left(k) { S.tab = k; $$("[data-l]").forEach((b) => b.classList.toggle("on", b.dataset.l === k)); $$(".rl .rpane").forEach((p) => p.classList.toggle("on", p.id === `p-${k}`)); }
const clipT = (s) => { for (const [a, b, t] of segs()) { if (s < a) return t; if (s < b) return t + s - a; } return S.d.comp.dur; };
const segs = () => { let t = 0; return S.d.edit.keep.map(([a, b]) => { const r = [a, b, t]; t += b - a; return r; }); };
const kept = (w) => { const m = (w.s + w.e) / 2; return S.d.edit.keep.some(([a, b]) => m >= a && m < b); };
function words() {
  const el = $("#p-words"), fix = S.d.edit.captions?.fix || {};
  el.innerHTML = `<div class="wbar"><button class="btn sm" data-w="cut" disabled>${icon("i-scissors", "sm")}Cắt</button><button class="btn sm" data-w="back" disabled>Lấy lại</button><button class="btn sm" data-w="spell" disabled>Sửa chữ</button><button class="btn sm" data-w="tight" title="Rút ngắn các khoảng im lặng">Bỏ im lặng</button></div>
    <div class="wtext">${S.d.words.map((w) => `<span data-i="${w.i}" class="${kept(w) ? "" : "gone"}">${esc(fix[w.i] ?? w.w)}</span>`).join(" ") || `<p class="meta">Clip này không có lời.</p>`}</div>`;
  const spans = $$(".wtext span", el), at = Object.fromEntries(S.d.words.map((w) => [w.i, w]));
  let a = null, b = null, down = false;
  const mark = () => {
    const [x, y] = [Math.min(a, b), Math.max(a, b)], on = a != null;
    spans.forEach((s) => s.classList.toggle("sel", on && +s.dataset.i >= x && +s.dataset.i <= y));
    $("[data-w=cut]", el).disabled = $("[data-w=back]", el).disabled = !on; $("[data-w=spell]", el).disabled = !on || x !== y;
  };
  $(".wtext", el).onpointerdown = (e) => { const s = e.target.closest("[data-i]"); if (!s) { a = b = null; return mark(); } a = b = +s.dataset.i; down = true; if (kept(at[a])) S.player.seek(clipT(at[a].s)); mark(); };
  $(".wtext", el).onpointermove = (e) => { const s = down && document.elementFromPoint(e.clientX, e.clientY)?.closest?.("[data-i]"); if (s) { b = +s.dataset.i; mark(); } };
  addEventListener("pointerup", () => (down = false), { signal: S.off.signal });
  const range = () => ({ from: Math.min(a, b), to: Math.max(a, b) });
  $("[data-w=cut]", el).onclick = () => ops([{ do: "cut", ...range() }], "Cắt lời");
  $("[data-w=back]", el).onclick = () => ops([{ do: "keep", ...range() }], "Lấy lại đoạn đã cắt");
  $("[data-w=tight]", el).onclick = () => ops([{ do: "tighten" }], "Bỏ khoảng im lặng");
  $("[data-w=spell]", el).onclick = async () => { const t = await ask("Chữ đúng trên phụ đề", fix[a] ?? at[a].w); if (t != null) ops([{ do: "spell", word: a, text: t }], "Sửa chữ phụ đề"); };
}
function versions() {
  const cur = S.d.edit.rev;
  $("#p-vers").innerHTML = [...S.d.versions].reverse().map((v) => `<button class="ver ${v.n === cur ? "on" : ""}" data-v="${v.n}"><b class="num">${v.n}</b><span>${esc(v.note || "Sửa")}<small>${esc(v.by)} · ${ago(v.at)}</small></span></button>`).join("");
  $$("[data-v]").forEach((b) => {
    b.onclick = async () => { if (+b.dataset.v === S.d.edit.rev) return; try { take(await api(`/api/edit/${S.id}/restore/${b.dataset.v}`, { method: "POST" })); } catch (e) { toast(e.message, true); } };
  });
}

// ---------- right: style, add, inspect ----------
function right(k) {
  S.side = k;
  $$("[data-r]").forEach((b) => b.classList.toggle("on", b.dataset.r === k));
  const el = $("#side"), { edit } = S.d, { cat } = S;
  if (k === "style") {
    const layouts = cat.layouts.filter((l) => (l.id !== "cam" || S.d.cam) && (l.id !== "duo" || S.d.duo));
    el.innerHTML = `<div class="opts"><label class="field">Khung hình<select id="lay">${layouts.map((l) => `<option value="${l.id}" ${l.id === edit.layout ? "selected" : ""}>${l.name}</option>`).join("")}</select></label></div><div class="sgrid">${cat.styles.map((s, i) => styleCard(s, s.id === edit.style, i)).join("")}</div>`;
    $("#lay").onchange = (e) => ops([{ do: "layout", id: e.target.value }], "Đổi khung hình");
    $$("[data-style]", el).forEach((b) => (b.onclick = () => ops([{ do: "style", id: b.dataset.style }], `Phong cách ${cat.styles.find((s) => s.id === b.dataset.style).name}`)));
    demos(el);
  } else if (k === "add") {
    const person = ["face", "fill"].includes(S.d.comp.picture.layout), st = cat.styles.find((s) => s.id === edit.style);
    const all = Object.values(cat.blocks), g = st.graphics.map((x) => cat.blocks[x]), fx = all.filter((b) => b.kind === "effect" && (person || !b.person));
    const card = (b, i) => `<button type="button" class="scard rise" data-hover data-add="${b.id}" style="--i:${Math.min(i, 12)}" title="${esc(b.when || b.what)}">${demoBox(`block/${b.id}`)}<span>${esc(b.name)}</span></button>`;
    el.innerHTML = `<div class="label">Đồ hoạ của phong cách</div><div class="sgrid">${g.map(card).join("")}</div><div class="label" style="margin-top:20px">Hiệu ứng</div><div class="sgrid">${fx.map(card).join("")}</div>`;
    $$("[data-add]", el).forEach((b) => (b.onclick = () => add(b.dataset.add)));
    demos(el);
  } else inspect(el);
}
async function add(block) {
  const b = S.cat.blocks[block], had = new Set((S.d.edit.graphics || []).map((g) => g.id)), t = S.player.t;
  if (await ops([{ do: "add", block, t, secs: b.secs?.[0] || 2.5, props: b.demo || {} }], `Thêm ${b.name}`)) { S.sel = S.d.edit.graphics.find((g) => !had.has(g.id))?.id; timeline(); right("item"); }
}
function field(k, p, v) {
  const big = p.max > 34 || p.type === "rich", name = `name="${k}"`;
  if (p.type === "text" || p.type === "rich") return big ? `<textarea ${name} maxlength="${p.max + 8}">${esc(v)}</textarea>` : `<input type="text" ${name} maxlength="${p.max}" value="${esc(v)}">`;
  if (p.type === "choice") return `<select ${name}>${p.need ? "" : `<option value=""></option>`}${p.of.map((o) => `<option ${o === v ? "selected" : ""}>${o}</option>`).join("")}</select>`;
  if (p.type === "number") return `<input type="number" ${name} step="any" min="${p.min ?? ""}" max="${p.max ?? ""}" value="${v ?? ""}">`;
  if (p.type === "color") return `<input type="color" ${name} value="${v || "#B8F60D"}">`;
  if (p.type === "list") return `<textarea ${name} data-list rows="${p.max}">${esc((v || []).join("\n"))}</textarea>`;
  if (p.type === "rows") return `<textarea ${name} data-rows="${Object.keys(p.of)}" rows="${p.max}">${esc((v || []).map((r) => Object.keys(p.of).map((c) => r[c] ?? "").join(" | ")).join("\n"))}</textarea>`;
  return `<input type="text" ${name} value="${esc(v)}">`;
}
const VI = { text: "Chữ", value: "Con số", label: "Nhãn", icon: "Biểu tượng", items: "Các dòng", rows: "Các dòng", a: "Bên trái", b: "Bên phải", a_label: "Nhãn trái", b_label: "Nhãn phải", win: "Bên thắng", title: "Tiêu đề", sub: "Dòng phụ", tag: "Nhãn nhỏ", by: "Người nói", role: "Vai trò", name: "Tên", color: "Màu", zoom: "Độ phóng", count: "Số lượng", cta: "Nút" };
const read = (form, props) => Object.fromEntries(Object.entries(props).map(([k, p]) => {
  const e = form.elements[k], v = e.value;
  if (p.type === "list") return [k, v.split("\n").map((x) => x.trim()).filter(Boolean)];
  if (p.type === "rows") { const c = Object.keys(p.of); return [k, v.split("\n").filter((x) => x.trim()).map((l) => Object.fromEntries(l.split("|").map((x, i) => [c[i], x.trim()]).filter(([q, x]) => q && x)))]; }
  return [k, v];
}));
function inspect(el) {
  const { edit, comp } = S.d, { cat } = S, g = (edit.graphics || []).find((x) => x.id === S.sel);
  let html, save;
  if (g) {
    const b = cat.blocks[g.block], ps = b.props || {};
    html = `<h3>${esc(b.name)}</h3>${Object.entries(ps).map(([k, p]) => `<label class="field">${VI[k] || k}${field(k, p, g.props[k])}</label>`).join("")}<label class="field">Thời lượng (giây)<input type="number" name="_secs" step="0.1" min="0.5" max="12" value="${g.dur}"></label>`;
    save = (f) => ops([{ do: "change", id: g.id, secs: +f.elements._secs.value, props: read(f, ps) }], `Chỉnh ${b.name}`);
  } else if (S.sel === "hook") {
    const h = edit.hook, blocks = Object.values(cat.blocks).filter((b) => b.kind === "hook"), cur = comp.items.find((i) => i.id === "hook")?.block;
    html = `<h3>Tiêu đề</h3><label class="field">Chữ (đặt *sao* quanh chữ cần nhấn)<textarea name="text">${esc(h.text)}</textarea></label>${edit.alt?.length ? `<div class="alts">${edit.alt.map((a) => `<button type="button" class="chip">${esc(a)}</button>`).join("")}</div>` : ""}
      <label class="field">Nhãn nhỏ<input type="text" name="tag" maxlength="18" value="${esc(h.tag || "")}"></label><label class="field">Kiểu<select name="block">${blocks.map((b) => `<option value="${b.id}" ${b.id === (h.block || cur) ? "selected" : ""}>${esc(b.name)}</option>`).join("")}</select></label>
      <label class="toggle">Giữ suốt clip<input type="checkbox" name="keep" ${h.keep ? "checked" : ""}></label>`;
    save = (f) => ops([{ do: "hook", text: f.elements.text.value, tag: f.elements.tag.value, block: f.elements.block.value, keep: f.elements.keep.checked }], "Sửa tiêu đề");
  } else if (S.sel === "end") {
    html = `<h3>Thẻ kết</h3><label class="field">Câu hỏi<input type="text" name="text" maxlength="60" value="${esc(edit.end?.text || "")}"></label><label class="field">Nút<input type="text" name="cta" maxlength="20" value="${esc(edit.end?.cta || "")}"></label>`;
    save = (f) => ops([{ do: "end", text: f.elements.text.value, cta: f.elements.cta.value }], "Sửa thẻ kết");
  } else {
    const c = edit.captions || {}, st = cat.styles.find((s) => s.id === edit.style), blocks = Object.values(cat.blocks).filter((b) => b.kind === "caption");
    html = `<h3>Phụ đề và âm</h3><label class="field">Hiện phụ đề<select name="on">${[["auto", "Tự động"], ["true", "Luôn hiện"], ["false", "Tắt"]].map(([v, x]) => `<option value="${v}" ${String(c.on ?? "auto") === v ? "selected" : ""}>${x}</option>`).join("")}</select></label>
      <label class="field">Kiểu phụ đề<select name="block">${blocks.map((b) => `<option value="${b.id}" ${b.id === (c.block || st.captions.block) ? "selected" : ""}>${esc(b.name)}</option>`).join("")}</select></label>
      <label class="field">Số từ mỗi lần <input type="range" name="words" min="1" max="8" value="${c.words || st.captions.words}"></label><label class="field">Cỡ chữ <input type="range" name="size" min="0.6" max="1.5" step="0.05" value="${c.size || 1}"></label>
      <label class="toggle">Âm hiệu ứng<input type="checkbox" name="sfx" ${edit.sfx?.on !== false ? "checked" : ""}></label><label class="toggle">Thanh tiến độ<input type="checkbox" name="progress" ${edit.progress ?? st.progress ? "checked" : ""}></label>
      ${edit.end?.text ? "" : `<button type="button" class="btn sm" id="mkend">${icon("i-plus", "sm")}Thêm thẻ kết</button>`}`;
    save = (f) => { const e = f.elements, on = e.on.value, o = { do: "captions", on: on === "auto" ? "auto" : on === "true", words: +e.words.value }; if (+e.size.value !== (c.size || 1)) o.size = +e.size.value; if (e.block.value !== (c.block || st.captions.block)) o.block = e.block.value; return ops([o, { do: "sfx", on: e.sfx.checked }, { do: "progress", on: e.progress.checked }], "Chỉnh phụ đề"); };
  }
  el.innerHTML = `<form class="insp">${html}${g ? `<button type="button" class="btn sm danger" id="rm">${icon("i-trash", "sm")}Xoá khỏi clip</button>` : ""}</form>`;
  const f = $("form", el);
  f.onsubmit = (e) => e.preventDefault();
  f.onchange = () => save(f);
  $$(".alts button", el).forEach((b) => (b.onclick = () => { f.elements.text.value = b.textContent; save(f); }));
  if ($("#rm")) $("#rm").onclick = () => { const id = S.sel; S.sel = null; ops([{ do: "remove", id }], "Xoá đồ hoạ"); };
  if ($("#mkend")) $("#mkend").onclick = async () => { await ops([{ do: "end", text: "Bạn nghĩ sao?" }], "Thêm thẻ kết"); select("end"); };
}
function select(id) { S.sel = id; $$(".it").forEach((e) => e.classList.toggle("on", e.dataset.id === id)); if (id) right("item"); }
function pickOnScreen(e) {
  const p = S.player, r = $("#screen").getBoundingClientRect(), x = (e.clientX - r.left - (r.width - 1080 * p.k) / 2) / p.k, y = (e.clientY - r.top - (r.height - 1920 * p.k) / 2) / p.k;
  const hit = [...p.back.boxes(), ...p.front.boxes()].filter((b) => x >= b.box[0] && x <= b.box[0] + b.box[2] && y >= b.box[1] && y <= b.box[1] + b.box[3]).pop();
  if (!hit) return p.toggle();
  p.pause(); select(hit.id.startsWith("hook") ? "hook" : hit.id.startsWith("cap-") ? "caps" : hit.id.replace("-back", ""));
}

// ---------- notes: pin remarks to moments, send them to Claude together ----------
async function addNote() {
  const p = S.player; p.pause();
  const t = p.t, on = [...p.back.boxes(), ...p.front.boxes()].map((b) => b.id.replace("-back", "")).filter((i) => !i.startsWith("cap-"));
  const text = await ask(`Ghi chú tại ${t1(t)}`, "", "Ghim");
  if (!text) return;
  S.notes.push({ t, text, on: S.sel && on.includes(S.sel) ? S.sel : on[0] });
  S.notes.sort((a, b) => a.t - b.t); timeline();
}
function sendNotes() {
  left("chat");
  S.chat.send(S.notes.map((n) => `[${t1(n.t)}] ${n.text}${n.on ? ` (đang có ${n.on})` : ""}`).join("\n"));
  S.notes = []; timeline();
}

// ---------- timeline ----------
function timeline() {
  const { comp, edit } = S.d, D = comp.dur, el = $("#time"), pc = (t) => `${(t / D) * 100}%`;
  const bar = (id, cls, at, dur, text, extra = "") => `<div class="it ${cls} ${S.sel === id ? "on" : ""}" data-id="${id}" style="left:${pc(at)};width:${pc(dur)}" title="${esc(text)}" ${extra}><span>${esc(text)}</span>${extra ? "<i></i>" : ""}</div>`;
  const step = D > 60 ? 10 : D > 25 ? 5 : D > 12 ? 2 : 1, find = (id) => [...comp.items, ...comp.back].find((i) => i.id.replace("-back", "") === id);
  const gs = (edit.graphics || []).map((g) => [g, find(g.id)]).filter(([, i]) => i), hooks = comp.items.filter((i) => /^hook/.test(i.id)), end = comp.items.find((i) => i.id === "end");
  let t = 0;
  el.innerHTML = `<div class="ruler">${[...Array(Math.floor(D / step) + 1)].map((_, i) => `<span style="left:${pc(i * step)}">${i * step}</span>`).join("")}${S.notes.map((n, i) => `<button class="pin" data-n="${i}" style="left:${pc(n.t)}" title="${esc(n.text)}">${icon("i-pin", "sm")}</button>`).join("")}</div>
    <div class="lanes"><div class="lane">${gs.map(([g, i]) => bar(g.id, S.cat.blocks[g.block].kind === "effect" ? "fx" : "gr", i.at, i.dur, S.cat.blocks[g.block].name, "data-move")).join("")}</div>
    <div class="lane">${hooks.map((h) => bar("hook", "hk", h.at, h.dur, edit.hook.text.replace(/\*/g, ""))).join("")}${end ? bar("end", "hk", end.at, end.dur, edit.end.text) : ""}</div>
    <div class="lane caps">${comp.items.filter((i) => i.id.startsWith("cap-")).map((i) => bar("caps", "cp", i.at, i.dur, i.props.words.map((w) => w.w).join(" "))).join("")}</div>
    <div class="lane segs">${comp.picture.segs.map(([a, b]) => { const h = `<b style="left:${pc(t)};width:calc(${pc(b - a)} - 2px)"></b>`; t += b - a; return h; }).join("")}</div><div class="head" id="ph"></div></div>
    ${S.notes.length ? `<button class="btn sm lime send" id="sendnotes">Gửi ${S.notes.length} ghi chú cho Claude</button>` : ""}`;
  if ($("#sendnotes")) $("#sendnotes").onclick = sendNotes;
  $$(".pin", el).forEach((b) => (b.onclick = async (e) => { e.stopPropagation(); const n = S.notes[b.dataset.n]; S.player.seek(n.t); const x = await ask("Sửa ghi chú (để trống: bỏ)", n.text); if (x === "") S.notes.splice(b.dataset.n, 1); else if (x) n.text = x; timeline(); }));
  const lanes = $(".lanes", el), at = (e) => { const r = lanes.getBoundingClientRect(); return Math.max(0, Math.min(D, ((e.clientX - r.left) / r.width) * D)); };
  el.onpointerdown = (e) => {
    if (e.target.closest("button")) return;
    const it = e.target.closest(".it");
    if (it?.dataset.move != null) return drag(e, it, at, D);
    if (it) select(it.dataset.id);
    S.player.pause(); S.player.seek(at(e)); el.setPointerCapture(e.pointerId);
    el.onpointermove = (m) => S.player.seek(at(m));
    el.onpointerup = () => (el.onpointermove = null);
  };
  tick();
}
function drag(e, it, at, D) {
  const id = it.dataset.id, size = e.target.tagName === "I", t0 = at(e), a0 = (parseFloat(it.style.left) / 100) * D, w0 = (parseFloat(it.style.width) / 100) * D, el = $("#time");
  let a = a0, w = w0, moved = false;
  select(id); el.setPointerCapture(e.pointerId);
  el.onpointermove = (m) => { const d = at(m) - t0; if (Math.abs(d) > .04) moved = true; size ? (w = Math.max(.5, w0 + d)) : (a = Math.max(0, Math.min(D - .5, a0 + d))); it.style.left = `${(a / D) * 100}%`; it.style.width = `${(w / D) * 100}%`; S.player.pause(); S.player.seek(size ? a + w - .05 : a); };
  el.onpointerup = () => { el.onpointermove = el.onpointerup = null; moved ? ops([size ? { do: "change", id, secs: +w.toFixed(2) } : { do: "change", id, t: +a.toFixed(2) }], size ? "Đổi thời lượng" : "Dời đồ hoạ") : S.player.seek(a0 + Math.min(.6, w0 / 2)); };
}
function tick() {
  const p = S?.player; if (!p?.comp && !S?.d) return;
  const t = p.t || 0, h = $("#ph"), c = $("#clock");
  if (h) h.style.left = `${(t / S.d.comp.dur) * 100}%`;
  if (c) c.textContent = `${t1(t)} / ${t1(S.d.comp.dur)}`;
}
function keys(e) {
  if (!S?.player || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  const p = S.player, k = e.key.toLowerCase();
  const act = { " ": () => p.toggle(), m: addNote, arrowleft: () => { p.pause(); p.seek(p.t - (e.shiftKey ? 1 : 1 / 30)); }, arrowright: () => { p.pause(); p.seek(p.t + (e.shiftKey ? 1 : 1 / 30)); },
    delete: () => S.sel?.startsWith("g") && $("#rm")?.click(), backspace: () => S.sel?.startsWith("g") && $("#rm")?.click(), escape: () => select(null),
    i: () => ops([{ do: "cut", t: [0, +p.t.toFixed(2)] }], "Đặt điểm đầu"), o: () => ops([{ do: "cut", t: [+p.t.toFixed(2), S.d.comp.dur] }], "Đặt điểm cuối") };
  if ((e.ctrlKey || e.metaKey) && k === "z") { e.preventDefault(); return undo(); }
  if (e.ctrlKey || e.metaKey || e.altKey || !act[k]) return;
  e.preventDefault(); act[k]();
}
