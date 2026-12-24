// Kho mẫu: every style and template playing live over a neutral picture. Also the style cards used elsewhere.
import { $, $$, api, ask, esc, head, icon, paint, seg, segPick, gridFit, pager, pagesOf, onFit, toast, placeThumbs } from "./app.js";
import { Picture, Player } from "/engine/player.js";

let CAT = null, pic = null;
export async function catalog(force) { return (CAT = !CAT || force ? await api("/api/catalog") : CAT); }
const comps = {};
const live = new Set();
const eye = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { eye.unobserve(e.target); e.target.dataset.play != null ? queue.unshift(e.target) : queue.push(e.target); pump(); } }), { rootMargin: "120px" });
const queue = [];
let pumping = false;
async function pump() {                                        // one at a time, so opening the page never stalls
  if (pumping) return;
  pumping = true;
  while (queue.length) {
    const el = queue.shift();
    if (!el.isConnected || el._p) continue;
    const key = el.dataset.demo;
    try {
      pic ||= new Picture(360, 640);
      const comp = await (comps[key] ||= api(`/api/demo/${key}`));
      const p = (el._p = new Player(el, { pic, size: 270 }));
      live.add(el);
      await p.still(comp);
      el.classList.add("ready");
      if (el.dataset.play != null || el.matches(":hover")) p.run();
    } catch (e) { console.warn(key, e); el.classList.add("ready"); }
    await new Promise((r) => requestAnimationFrame(r));
  }
  pumping = false;
}
// <div data-demo="style/volt">: call after the html is in the page. Plays while the pointer is on its card.
export function demos(root) {
  for (const el of live) if (!el.isConnected) { el._p.destroy(); live.delete(el); }
  $$("[data-demo]", root).forEach((el) => {
    if (el._bound) return;
    el._bound = true;
    eye.observe(el);
    const card = el.closest("[data-hover]") || el;
    card.addEventListener("pointerenter", () => el._p?.run());
    card.addEventListener("pointerleave", () => el.dataset.play == null && el._p?.halt());
  });
}
export const forget = (key) => delete comps[key];

export const demoBox = (key, attrs = "") => `<div class="demo skel" data-demo="${key}" ${attrs}></div>`;
export const styleCard = (s, on, i = 0) => `<button type="button" class="scard rise ${on ? "on" : ""}" data-hover data-style="${s.id}" style="--i:${i}" title="${esc(s.what)}">${demoBox(`style/${s.id}`)}<span>${esc(s.name)}</span></button>`;

const GROUPS = { behind: "Sau lưng người nói", reels: "Kệ video", cards: "Thẻ và biểu tượng", looks: "Màu và khung", camera: "Máy quay" };
const TABS = [["style", "Phong cách"], ["effect", "Hiệu ứng"], ["graphic", "Đồ hoạ"], ["caption", "Phụ đề"], ["hook", "Tiêu đề"], ["transition", "Chuyển cảnh"]];

export async function viewBank() {
  paint(`${head("Kho mẫu")}<div class="bank-list"><div class="bank-grid">${[...Array(12)].map(() => `<div class="demo skel"></div>`).join("")}</div></div>`);
  await catalog(true);
  if (!location.hash.startsWith("#/bank")) return;
  const st = { tab: sessionStorage.getItem("bankTab") || "style", sel: null, group: "all", page: 1 };
  const list = () => st.tab === "style" ? CAT.styles : Object.values(CAT.blocks).filter((b) => b.kind === st.tab && (st.group === "all" || b.group === st.group));
  const n = (k) => (k === "style" ? CAT.styles.length : Object.values(CAT.blocks).filter((b) => b.kind === k).length);
  paint(`${head("Kho mẫu", "", `<button class="btn" id="clone">${icon("i-sparkles")}Học từ video mẫu</button>`)}
    <div class="bank-bar">${seg(TABS.map(([k, x]) => [k, `${x} <span class="n">${n(k)}</span>`]), st.tab, "data-tab")}<div class="chips" id="groups"></div></div>
    <div class="bank"><div class="bank-list"><div class="bank-grid" id="g"></div><nav class="pager" id="pages"></nav></div><section class="glass bank-side" id="side"></section></div>`);
  const side = () => {
    const isStyle = st.tab === "style", x = isStyle ? CAT.styles.find((s) => s.id === st.sel) : CAT.blocks[st.sel];
    if (!x) return ($("#side").innerHTML = "");
    const key = `${isStyle ? "style" : "block"}/${x.id}`;
    $("#side").innerHTML = `${demoBox(key, "data-play")}<div class="bank-info"><h3>${esc(x.name)}</h3><p>${esc(isStyle ? x.what : x.when || x.what)}</p>
      ${isStyle ? `<div class="swatches">${["accent", "accent2", "paper", "ink"].map((k) => x.tokens[k]).filter((c) => /^#/.test(c)).map((c) => `<i style="background:${c}" title="${c}"></i>`).join("")}<code>${x.id}</code></div>
        <a class="btn lime block" href="#/new" data-use="${x.id}">Dùng cho video mới</a>${x.mine ? `<button class="btn sm danger" id="del">${icon("i-trash", "sm")}Xoá</button>` : ""}`
      : `<div class="swatches"><code>${x.id}</code><span class="meta">${(x.secs || []).join("–")}${x.secs ? " giây" : ""}${x.person ? " · cần người nói" : ""}</span></div>`}</div>`;
    demos($("#side"));
    const use = $("[data-use]"); if (use) use.onclick = () => sessionStorage.setItem("useStyle", x.id);
    const del = $("#del"); if (del) del.onclick = async () => { if (!(await ask(`Xoá phong cách ${x.name}?`, null, "Xoá"))) return; await api(`/api/styles/${x.id}`, { method: "DELETE" }); viewBank(); };
  };
  const draw = () => {
    const items = list();
    if (!items.some((x) => x.id === st.sel)) st.sel = items[0]?.id;
    $("#groups").innerHTML = st.tab === "effect" ? [["all", "Tất cả"], ...Object.entries(GROUPS)].map(([k, x]) => `<button class="chip ${st.group === k ? "on" : ""}" data-g="${k}">${x}</button>`).join("") : "";
    $$("[data-g]").forEach((b) => (b.onclick = () => { st.group = b.dataset.g; st.page = 1; draw(); }));
    const size = gridFit($("#g"), 28), pages = pagesOf(items.length, size);
    st.page = Math.min(st.page, pages);
    pager($("#pages"), st.page, pages, (n) => { st.page = n; draw(); });
    $("#g").innerHTML = items.slice((st.page - 1) * size, st.page * size).map((x, i) => `<button type="button" class="scard rise ${x.id === st.sel ? "on" : ""}" data-hover data-id="${x.id}" style="--i:${Math.min(i, 14)}">${demoBox(`${st.tab === "style" ? "style" : "block"}/${x.id}`)}<span>${esc(x.name)}</span></button>`).join("");
    $$("[data-id]").forEach((b) => (b.onclick = () => { st.sel = b.dataset.id; $$("[data-id]").forEach((o) => o.classList.toggle("on", o === b)); side(); }));
    demos($("#g"));
    side();
  };
  $$("[data-tab]").forEach((b) => (b.onclick = () => { st.tab = b.dataset.tab; st.group = "all"; st.page = 1; sessionStorage.setItem("bankTab", st.tab); segPick(b.parentElement, "data-tab", st.tab); draw(); }));
  $("#clone").onclick = () => {
    $("#side").innerHTML = `<form class="bank-info stack" id="cf"><h3>Học từ video mẫu</h3><p>Dán link một video ngắn bạn thích. Hệ thống đo nhịp cắt, màu, phụ đề rồi ghép thành phong cách mới từ mẫu có sẵn.</p>
      <label class="field">Link video<input type="text" name="url" required placeholder="https://"></label><label class="field">Đặt tên<input type="text" name="name" placeholder="Để trống: AI đặt"></label>
      <button class="btn lime block">${icon("i-sparkles")}Học phong cách</button></form>`;
    $("#cf").onsubmit = async (e) => {
      e.preventDefault();
      const f = new FormData(e.target), b = $("button", e.target);
      b.disabled = true; b.innerHTML = `${icon("i-loader", "spin")}Đang xem video`;
      try { const s = await api("/api/styles/clone", { method: "POST", body: { url: f.get("url"), name: f.get("name") } }); toast(`Đã có phong cách ${s.name}`); await catalog(true); st.tab = "style"; st.sel = s.id; st.page = 99; segPick($(".bank-bar .seg"), "data-tab", "style"); draw(); }
      catch (x) { toast(x.message, true); b.disabled = false; b.innerHTML = `${icon("i-sparkles")}Học phong cách`; }
    };
  };
  draw();
  onFit(draw);
  placeThumbs();
}
