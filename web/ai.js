// Cắm AI: a patch bay between ClipForge's tasks and the models on this machine. Autopilot: sources in, clips out.
import { $, $$, LENGTHS, api, esc, head, icon, paint, seg, segPick, toast, fmtDate, placeThumbs, ask, rowsFitBar, pager, pagesOf, onFit } from "./app.js";
import { catalog } from "./bank.js";
import { listen } from "./chat.js";

let off = null;
export const leaveAI = () => { off?.abort(); off = null; };

const HUE = { claude: "#ff9d6e", codex: "#5b8cff", gemini: "#6ea8ff", grok: "#8fa3c8", agy: "#8b7bff", openai: "#2fe0b0" };
export async function viewAI() {
  leaveAI(); off = new AbortController();
  paint(`${head("Cắm AI")}<div class="patch"><div class="skel" style="border-radius:22px"></div></div>`);
  let d = await api("/api/providers"), sel = null;
  const tested = {};
  const draw = () => {
    paint(`${head("Cắm AI", "Kéo dây từ việc sang AI bạn muốn dùng")}<div class="patch" id="patch"><svg id="wires" aria-hidden="true"></svg>
      <div class="pcol">${d.tasks.map((t, i) => `<div class="node task glass rise" data-task="${t.id}" style="--i:${i}"><span><b>${esc(t.name)}</b><small>${esc(t.what)}</small></span><i class="jack" style="--c:${HUE[t.provider]}"></i></div>`).join("")}</div>
      <div class="pcol">${d.providers.map((p, i) => `<div class="node prov glass rise ${p.ready ? "" : "off"} ${sel === p.id ? "on" : ""}" data-prov="${p.id}" style="--i:${i};--c:${HUE[p.id]}"><i class="jack"></i><span><b>${esc(p.name)}</b><small>${tested[p.id] ? tested[p.id] : p.ready ? esc(p.accounts.filter((a) => a.on).map((a) => a.name).slice(0, 1).join("")) + (p.accounts.length > 1 ? ` · ${p.accounts.length} tài khoản` : "") : p.accounts.length ? `Chưa chọn trong ${p.accounts.length} tài khoản` : p.installed ? "Chưa có tài khoản" : "Chưa cài"}</small></span>
        <button class="btn sm" data-test="${p.id}" ${p.ready ? "" : "disabled"}>Thử</button></div>`).join("")}</div>
      <section class="glass pside" id="pside"></section></div>`);
    wires(); side();
    $$("[data-test]").forEach((b) => (b.onclick = async (e) => { e.stopPropagation(); b.disabled = true; b.innerHTML = icon("i-loader", "sm spin"); const r = await api(`/api/providers/${b.dataset.test}/test`, { method: "POST" }).catch((x) => ({ error: x.message })); tested[b.dataset.test] = r.ok ? `<em class="ok">${esc(r.note)}</em>` : `<em class="bad">${esc(r.error || "Trả lời sai")}</em>`; if (location.hash === "#/ai") draw(); }));
    $$("[data-prov]").forEach((n) => (n.onclick = () => { sel = n.dataset.prov; $$("[data-prov]").forEach((x) => x.classList.toggle("on", x === n)); side(); }));
    $$("[data-task]").forEach((n) => (n.onpointerdown = (e) => pull(e, n)));
  };
  const mid = (el, box) => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2 - box.left, r.top + r.height / 2 - box.top]; };
  const curve = ([a, b], [c, e]) => `M${a} ${b}C${a + (c - a) * .5} ${b + 24} ${c - (c - a) * .5} ${e + 24} ${c} ${e}`;
  const wires = (skip) => {
    const box = $("#patch")?.getBoundingClientRect(); if (!box) return;
    $("#wires").innerHTML = d.tasks.filter((t) => t.id !== skip).map((t) => { const p = curve(mid($(`[data-task="${t.id}"] .jack`), box), mid($(`[data-prov="${t.provider}"] .jack`), box)); return `<path d="${p}" stroke="${HUE[t.provider]}"/><path class="flow" d="${p}" stroke="${HUE[t.provider]}"/>`; }).join("") + `<path id="loose"/>`;
  };
  const pull = (e, n) => {
    const box = $("#patch").getBoundingClientRect(), from = mid($(".jack", n), box), id = n.dataset.task, t = d.tasks.find((x) => x.id === id);
    wires(id); n.setPointerCapture(e.pointerId); $("#patch").classList.add("pulling");
    const over = (m) => document.elementsFromPoint(m.clientX, m.clientY).map((x) => x.closest?.("[data-prov]")).find(Boolean);
    const move = (m) => { $("#loose").setAttribute("d", curve(from, [m.clientX - box.left, m.clientY - box.top])); $("#loose").setAttribute("stroke", "currentColor"); const o = over(m); $$("[data-prov]").forEach((x) => x.classList.toggle("aim", x === o)); };
    move(e); n.onpointermove = move;
    n.onpointerup = async (m) => {
      n.onpointermove = n.onpointerup = null; $("#patch").classList.remove("pulling");
      const o = over(m);
      if (o && o.dataset.prov !== t.provider) try { d = await api("/api/providers/route", { method: "POST", body: { task: id, provider: o.dataset.prov } }); toast(`${t.name}: ${o.querySelector("b").textContent}`); } catch (x) { toast(x.message, true); }
      draw(); $$(".rise").forEach((x) => x.classList.remove("rise"));
    };
  };
  const side = () => {
    const p = d.providers.find((x) => x.id === sel), el = $("#pside");
    if (!p) {
      el.innerHTML = `<h3>Khi AI hết lượt</h3><p class="meta">Chọn AI dự phòng. Việc đang làm tự chuyển sang theo thứ tự này, không dừng.</p><div class="fall">${d.providers.map((x) => { const i = d.fallback.indexOf(x.id); return `<button class="chip ${i >= 0 ? "on" : ""}" data-fb="${x.id}">${i >= 0 ? `<b class="num">${i + 1}</b>` : ""}${esc(x.name)}</button>`; }).join("")}</div>
        <h3 style="margin-top:14px">Dùng từ Claude Code</h3><p class="meta">Điều khiển ClipForge từ terminal của bạn:</p><code class="cmd">claude mcp add -t http clipforge ${location.origin}/mcp</code><button class="btn sm" id="copy">Chép lệnh</button>`;
      $$("[data-fb]").forEach((b) => (b.onclick = async () => { const o = d.fallback.includes(b.dataset.fb) ? d.fallback.filter((x) => x !== b.dataset.fb) : [...d.fallback, b.dataset.fb]; d = await api("/api/providers-fallback", { method: "POST", body: { order: o } }); side(); }));
      $("#copy").onclick = () => navigator.clipboard.writeText($(".cmd").textContent).then(() => toast("Đã chép"));
      return;
    }
    el.innerHTML = `<form class="stack" id="pf"><h3>${esc(p.name)}</h3>
      <label class="field">Model<input type="text" name="model" list="models" value="${esc(p.model)}" placeholder="Mặc định của tài khoản"><datalist id="models">${p.models.map((m) => `<option>${m}</option>`).join("")}</datalist></label>
      ${p.accounts.length > 1 && p.id !== "agy" ? `<label class="field">Tài khoản<select name="account">${p.accounts.some((a) => a.on) ? "" : `<option value="?">Chọn tài khoản</option>`}${p.accounts.map((a) => `<option value="${esc(a.id)}" ${a.on ? "selected" : ""}>${esc(a.name)} · ${esc(a.note)}</option>`).join("")}</select></label>` : ""}
      <a class="btn sm" href="#/accounts/${p.id}">${icon("i-plus", "sm")}Thêm tài khoản</a>
      <button class="btn lime">Lưu</button><button type="button" class="btn" id="back">Xong</button></form>`;
    $("#back").onclick = () => { sel = null; $$("[data-prov]").forEach((x) => x.classList.remove("on")); side(); };
    $("#pf").onsubmit = async (e) => { e.preventDefault(); const b = Object.fromEntries(new FormData(e.target)); if (b.account != null && b.account !== "?") await api(`/api/providers/${p.id}/use`, { method: "POST", body: { account: b.account } }); d = await api(`/api/providers/${p.id}`, { method: "POST", body: { model: b.model } }); delete tested[p.id]; toast("Đã lưu"); draw(); };
  };
  if (location.hash !== "#/ai") return;
  draw();
  addEventListener("resize", () => wires(), { signal: off.signal });
  setTimeout(() => location.hash === "#/ai" && wires(), 900);           // after the entrance motion settles
}

export async function viewAutopilot() {
  leaveAI(); off = new AbortController();
  paint(`${head("Autopilot")}<div class="auto"><div class="glass skel"></div><div class="glass skel"></div></div>`);
  const [cat, acc] = await Promise.all([catalog(), api("/api/accounts")]);
  let s = await api("/api/autopilot");
  if (location.hash !== "#/autopilot") return;
  const set = async (ch) => { try { s = await api("/api/autopilot", { method: "POST", body: ch }); return true; } catch (e) { toast(e.message, true); s = await api("/api/autopilot"); return false; } finally { draw(); } };
  let tab = "log", sp = 1, lp = 1;
  const lists = () => {
    const page = (el, nav, items, row, p, go, html, none) => { const size = rowsFitBar(el, nav, items.length, row, 6), n = pagesOf(items.length, size); p = Math.min(p, n); el.innerHTML = items.slice((p - 1) * size, p * size).map((x, i) => html(x, i + (p - 1) * size)).join("") || `<p class="meta">${none}</p>`; pager(nav, p, n, go); };
    page($("#srcs"), $("#spages"), s.sources, 40, sp, (n) => { sp = n; lists(); }, (x, i) => `<div class="srow">${icon("i-link", "sm")}<span title="${esc(x.url)}">${esc(x.name || x.url.replace(/^https?:\/\/(www\.)?/, ""))}</span><button class="btn sm icon" data-rm="${i}" title="Bỏ">${icon("i-x", "sm")}</button></div>`, "Dán link kênh để Autopilot tự canh video mới.");
    const views = Object.entries(s.styles), top = Math.max(1, views[0]?.[1].views || 1);
    tab === "log" ? page($("#log"), $("#lpages"), s.log, 36, lp, (n) => { lp = n; lists(); }, (l) => `<a ${l.job ? `href="#/job/${l.job}"` : ""} title="${esc(l.text)}"><small class="num">${fmtDate(l.at)}</small><span>${esc(l.text)}</span></a>`, "Chưa chạy lần nào.")
      : page($("#log"), $("#lpages"), views, 36, lp, (n) => { lp = n; lists(); }, ([k, v]) => `<div class="sbar"><span>${esc(cat.styles.find((x) => x.id === k)?.name || k)}</span><i style="width:${Math.max(3, (v.views / top) * 100)}%"></i><b class="num">${v.views.toLocaleString("vi-VN")}</b></div>`, "");
    $$("[data-rm]").forEach((b) => (b.onclick = () => set({ sources: s.sources.filter((_, i) => i !== +b.dataset.rm) })));
  };
  onFit(lists);
  const draw = () => {
    if (location.hash !== "#/autopilot") return;
    const chans = acc.filter((a) => a.status === "ok");
    const flow = [["i-globe", s.sources.length, "nguồn"], ["i-scissors", `${s.today}/${s.per_day}`, "clip hôm nay"], ["i-shield", `≥ ${s.min_score}`, "điểm"], [{ keep: "i-film", drive: "i-upload", post: "i-calendar" }[s.deliver], { keep: "Thư viện", drive: "Drive", post: "Đăng" }[s.deliver], ""]];
    paint(`${head("Autopilot", "", `<span class="meta">${esc(s.doing || (s.on ? "Đang canh nguồn" : "Đang tắt"))}</span><button class="btn ${s.on ? "" : "lime"} lg" id="sw">${icon(s.on ? "i-pause" : "i-play")}${s.on ? "Tạm dừng" : "Bật"}</button>`)}
    <div class="belt ${s.on ? "run" : ""}">${flow.map(([ic, n, x], i) => `${i ? `<i class="link"></i>` : ""}<div class="stop"><span>${icon(ic)}</span><b class="num">${n}</b><small>${x || "&nbsp;"}</small></div>`).join("")}</div>
    <div class="auto">
      <section class="glass pad acol"><div class="label">Nguồn theo dõi <b class="num">${s.sources.length || ""}</b></div>
        <form class="addsrc" id="addsrc"><input type="text" name="url" placeholder="Link kênh, playlist hoặc video" required><button class="btn icon" title="Thêm">${icon("i-plus")}</button></form>
        <div class="srcs2 fill" id="srcs"></div><nav class="pager" id="spages"></nav>
        <label class="field">Chỉ lấy video có chữ trong tên<input type="text" id="match" value="${esc(s.match)}" placeholder="GTA, Minecraft… Để trống: lấy hết"></label></section>
      <section class="glass pad acol even">
        <div><div class="label">Clip mỗi ngày</div>${seg([1, 2, 3, 5, 8].map((n) => [n, n]), s.per_day, "data-day", "full lime")}</div>
        <div><div class="label">Độ dài</div>${seg(Object.entries(LENGTHS), s.length, "data-len", "full")}</div>
        <div><div class="label">Điểm tối thiểu</div>${seg([70, 75, 80, 85, 90].map((n) => [n, n]), s.min_score, "data-min", "full")}</div>
        <div><div class="label">Phong cách</div><select id="style" aria-label="Phong cách"><option value="auto">Tự học theo lượt xem</option>${cat.styles.map((x) => `<option value="${x.id}" ${x.id === s.style ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></div></section>
      <section class="glass pad acol"><div><div class="label">Xong thì</div>${seg([["keep", "Giữ lại"], ["drive", "Gửi Drive"], ["post", "Tự đăng"]], s.deliver, "data-to", "full")}</div>
        ${s.deliver === "post" ? `<div class="two"><label class="field">Kênh<select id="chan"><option value="">Chọn kênh</option>${chans.map((a) => `<option value="${a.id}" ${a.id === s.channel ? "selected" : ""}>${esc(a.name || a.handle)}</option>`).join("")}</select></label><label class="field">Giờ đăng<input type="text" id="times" value="${esc(s.times.join(", "))}"></label></div>` : ""}
        <div class="label">${tab === "log" ? "Nhật ký" : "Lượt xem theo phong cách"}${Object.keys(s.styles).length ? `<button class="lnk" id="flip">${tab === "log" ? "Lượt xem" : "Nhật ký"}</button>` : ""}</div>
        <div class="alog fill" id="log"></div><nav class="pager" id="lpages"></nav></section></div>`);
    lists();
    if ($("#flip")) $("#flip").onclick = () => { tab = tab === "log" ? "views" : "log"; lp = 1; draw(); };
    $("#sw").onclick = async () => { if (!s.on && s.deliver === "post" && !(await ask("Bật tự đăng? Clip đạt điểm sẽ lên kênh theo giờ đã đặt.", null, "Bật"))) return; set({ on: !s.on }); };
    $("#addsrc").onsubmit = (e) => { e.preventDefault(); set({ sources: [...s.sources, { url: e.target.url.value.trim(), name: "" }] }); };
    for (const [a, k, num] of [["data-day", "per_day", 1], ["data-len", "length"], ["data-min", "min_score", 1], ["data-to", "deliver"]]) $$(`[${a}]`).forEach((b) => (b.onclick = () => { const v = b.getAttribute(a); segPick(b.parentElement, a, v); setTimeout(() => set({ [k]: num ? +v : v }), 260); }));
    $("#match").onchange = (e) => set({ match: e.target.value }); $("#style").onchange = (e) => set({ style: e.target.value });
    if ($("#chan")) $("#chan").onchange = (e) => set({ channel: e.target.value });
    if ($("#times")) $("#times").onchange = (e) => { const t = e.target.value.split(",").map((x) => x.trim()).filter((x) => /^([01]?\d|2[0-3]):[0-5]\d$/.test(x)); t.length ? set({ times: t }) : toast("Giờ dạng 20:00, 22:00", true); };
    placeThumbs();
  };
  draw();
  listen("autopilot", async () => { s = await api("/api/autopilot"); draw(); }, off.signal);
}
