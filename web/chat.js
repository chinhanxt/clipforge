// The conversation with Claude Code on this machine: one panel, used beside a clip and on its own page.
import { $, $$, api, esc, head, icon, paint, toast, rowsFit, pager, pagesOf, onFit } from "./app.js";

// ---------- one socket for everything the server announces ----------
const bus = new EventTarget();
let ws = null;
export function listen(type, fn, signal) { bus.addEventListener(type, (e) => fn(e.detail), { signal }); connect(); }
function connect() {
  if (ws) return;
  ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onmessage = (m) => { const d = JSON.parse(m.data); bus.dispatchEvent(new CustomEvent(d.type, { detail: d })); bus.dispatchEvent(new CustomEvent("*", { detail: d })); };
  ws.onopen = () => bus.dispatchEvent(new CustomEvent("up", { detail: {} }));
  ws.onclose = () => { ws = null; setTimeout(connect, 1500); };
}

const VERB = {
  get_clip: "Đọc clip", look_at_clip: "Xem khung hình", edit_clip: "Sửa clip", redirect_clip: "Dựng lại", check_clip: "Soát lỗi", render_clip: "Xuất video", list_clips: "Tìm clip", list_jobs: "Xem hàng đợi", make_clips: "Tạo clip",
  list_versions: "Xem phiên bản", restore_version: "Quay lại bản cũ", list_styles: "Xem phong cách", list_templates: "Xem mẫu", set_post_text: "Sửa tiêu đề", list_posts: "Xem lịch đăng", list_channels: "Xem kênh",
  schedule_posts: "Lên lịch đăng", send_to_drive: "Gửi lên Drive", autopilot_status: "Xem Autopilot", set_autopilot: "Chỉnh Autopilot", clone_style: "Học phong cách",
};
const ASK = { schedule_posts: (i) => `Đăng ${i.clips?.length || 0} clip từ ${i.start}`, send_to_drive: () => "Gửi clip này lên Google Drive", set_autopilot: (i) => `Đổi Autopilot: ${Object.keys(i.changes || {}).join(", ")}` };
// enough markdown for short answers
const md = (t) => esc(t).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/^[-•] (.*)$/gm, "<li>$1</li>").replace(/(<li>.*<\/li>\n?)+/g, (m) => `<ul>${m.replace(/\n/g, "")}</ul>`).replace(/\n{2,}/g, "</p><p>").replace(/\n/g, "<br>");

export class Chat {
  // el: container; clip: id or ""; context(): text sent along unseen; ideas: suggestions while empty
  constructor(el, { id = "", clip = "", context = () => "", ideas = [], onNew = () => {}, signal } = {}) {
    Object.assign(this, { el, id, clip, context, ideas, onNew });
    el.classList.add("chat");
    el.innerHTML = `<div class="log scroll" aria-live="polite"></div><form class="say"><textarea rows="1" placeholder="Nhắn cho Claude…" aria-label="Tin nhắn"></textarea><button class="btn lime icon" title="Gửi">${icon("i-arrow-up")}</button></form>`;
    this.log = $(".log", el); this.box = $("textarea", el); this.btn = $(".say button", el);
    this.box.oninput = () => { this.box.style.height = "auto"; this.box.style.height = `${Math.min(140, this.box.scrollHeight)}px`; };
    this.box.onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); this.busy ? null : this.send(this.box.value); } };
    $(".say", el).onsubmit = (e) => { e.preventDefault(); this.busy ? api(`/api/chats/${this.id}/stop`, { method: "POST" }) : this.send(this.box.value); };
    listen("*", (d) => { if (d.chat && d.chat === this.id) this.on(d); }, signal);
    listen("up", () => this.id && this.open(this.id), signal);
    this.id ? this.open(this.id) : this.blank();
  }
  blank() {
    this.log.innerHTML = this.ideas.length ? `<div class="ideas">${this.ideas.map((x, i) => `<button class="rise" style="--i:${i}">${esc(x)}</button>`).join("")}</div>` : "";
    $$(".ideas button", this.log).forEach((b) => (b.onclick = () => this.send(b.textContent)));
  }
  async open(id) {
    this.id = id;
    const c = await api(`/api/chats/${id}`).catch(() => null);
    if (!c) { this.id = ""; return this.blank(); }
    this.log.innerHTML = ""; this.live = null; this.quiet = true;
    c.events.forEach((e) => this.on(e));
    this.quiet = false;
    this.setBusy(c.busy);
    this.log.scrollTop = 1e9;
    return c;
  }
  async send(text) {
    text = text.trim();
    if (!text || this.busy) return;
    this.box.value = ""; this.box.style.height = "auto";
    if (!this.id) { this.log.innerHTML = ""; const c = await api("/api/chats", { method: "POST", body: { clip: this.clip } }); this.id = c.id; this.onNew(c.id); }
    this.setBusy(true);
    try { await api(`/api/chats/${this.id}/say`, { method: "POST", body: { text, context: this.context() } }); } catch (e) { this.setBusy(false); toast(e.message, true); }
  }
  setBusy(on) {
    this.busy = on;
    this.btn.innerHTML = icon(on ? "i-stop" : "i-arrow-up"); this.btn.title = on ? "Dừng" : "Gửi"; this.btn.classList.toggle("lime", !on);
    $(".typing", this.log)?.remove();
    if (on) this.add(`<div class="typing"><i></i><i></i><i></i></div>`);
  }
  add(html) {
    const stick = this.log.scrollHeight - this.log.scrollTop - this.log.clientHeight < 90, t = document.createElement("template");
    t.innerHTML = html;
    const n = t.content.firstElementChild, ty = $(".typing", this.log);
    ty && n !== ty ? ty.before(n) : this.log.append(n);
    if (stick && !this.quiet) this.log.scrollTop = 1e9;
    return n;
  }
  on(e) {
    if (e.type === "user") { $(".ideas", this.log)?.remove(); this.steps = null; this.add(`<div class="me">${esc(e.text).replace(/\n/g, "<br>")}</div>`); this.log.scrollTop = 1e9; }
    else if (e.type === "delta") { this.steps = null; if (!this.live) { this.live = this.add(`<div class="ai"><p></p></div>`); this.text = ""; } this.text += e.text; this.live.innerHTML = `<p>${md(this.text)}</p>`; this.stick(); }
    else if (e.type === "say") { this.steps = null; const h = `<p>${md(e.text)}</p>`; if (this.live) { this.live.innerHTML = h; this.live = null; } else this.add(`<div class="ai">${h}</div>`); this.stick(); }
    else if (e.type === "tool") {
      this.live = null;
      this.steps ||= this.add(`<div class="steps"></div>`);
      this.steps.insertAdjacentHTML("beforeend", `<div class="step" data-id="${e.id}">${icon("i-loader", "sm spin")}<span>${esc(VERB[e.name] || e.name)}${e.input?.note ? `: ${esc(e.input.note)}` : ""}</span></div>`);
      this.stick();
    } else if (e.type === "tool_done") {
      const s = $(`[data-id="${e.id}"]`, this.log);
      if (s) { $(".ic", s).outerHTML = icon(e.ok ? "i-check" : "i-x", "sm"); s.classList.add(e.ok ? "ok" : "bad"); if (!e.ok) s.title = e.text; }
    } else if (e.type === "ask") {
      this.steps = null;
      const n = this.add(`<div class="ask" data-ask="${e.ask}"><b>${esc((ASK[e.name] || (() => VERB[e.name] || e.name))(e.input))}?</b>${e.dead ? `<span class="meta">Đã hết hạn</span>` : `<div><button class="btn sm lime">Đồng ý</button><button class="btn sm">Không</button></div>`}</div>`);
      $$("button", n).forEach((b, i) => (b.onclick = () => api(`/api/chats/${this.id}/answer`, { method: "POST", body: { ask: e.ask, ok: !i } }).catch((x) => toast(x.message, true))));
      this.stick();
    } else if (e.type === "answered") { const n = $(`[data-ask="${e.ask}"] div`, this.log); if (n) n.outerHTML = `<span class="meta">${e.ok ? "Đã đồng ý" : "Đã từ chối"}</span>`; }
    else if (e.type === "error") this.add(`<div class="ai bad">${esc(e.text)}</div>`);
    else if (e.type === "busy") { if (!e.on) this.live = null; this.setBusy(e.on); }
  }
  stick() { if (!this.quiet && this.log.scrollHeight - this.log.scrollTop - this.log.clientHeight < 160) this.log.scrollTop = 1e9; }
}

// ---------- the page: past conversations on the left, the current one on the right ----------
let off = null;
export async function viewChat(id = "") {
  off?.abort(); off = new AbortController();
  const list = await api("/api/chats");
  paint(`${head("Trò chuyện", "", `<a class="btn" href="#/chat">${icon("i-plus")}Cuộc mới</a>`)}<div class="chat-page${list.length ? "" : " solo"}">
    <aside class="past-col"><nav class="past" id="past"></nav><nav class="pager" id="pages"></nav></aside>
    <section class="glass" id="talk"></section></div>`);
  let page = 1 + Math.floor(Math.max(0, list.findIndex((c) => c.id === id)) / rowsFit($("#past"), 40, 2));
  const past = () => {
    const size = rowsFit($("#past"), 40, 2), pages = pagesOf(list.length, size);
    page = Math.min(page, pages);
    $("#past").innerHTML = list.slice((page - 1) * size, page * size).map((c) => `<a href="#/chat/${c.id}" class="${c.id === id ? "on" : ""}">${icon(c.clip_id ? "i-film" : "i-chat", "sm")}<span>${esc(c.title)}</span><button data-x="${c.id}" title="Xoá">${icon("i-x", "sm")}</button></a>`).join("");
    pager($("#pages"), page, pages, (n) => { page = n; past(); });
    $$("[data-x]").forEach((b) => (b.onclick = async (e) => { e.preventDefault(); e.stopPropagation(); await api(`/api/chats/${b.dataset.x}`, { method: "DELETE" }); if (b.dataset.x === id) return (location.hash = "#/chat"); list.splice(list.findIndex((c) => c.id === b.dataset.x), 1); past(); }));
  };
  past();
  onFit(past);
  const first = sessionStorage.getItem("firstWords"); sessionStorage.removeItem("firstWords");
  const chat = new Chat($("#talk"), { id, signal: off.signal, onNew: (n) => history.replaceState(null, "", `#/chat/${n}`),
    ideas: ["Clip nào điểm cao nhất tuần này?", "Hàng đợi đang làm tới đâu?", "Tìm các clip nói về xe tăng", "Gợi ý phong cách cho podcast kinh doanh"] });
  if (first) chat.send(first);
  chat.box.focus();
}
export const leaveChat = () => { off?.abort(); off = null; };
