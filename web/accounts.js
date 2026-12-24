// Tài khoản: posting channels and every AI's accounts. Signing in happens on the AI's own page; this one shows the link and waits.
import { $, $$, api, ask, esc, head, icon, onFit, pager, pagesOf, paint, rowsFitBar, toast } from "./app.js";
import { kit } from "/engine/kit.js";

let gone = null;
export const leaveAccounts = () => { gone?.abort(); gone = null; };
const MARK = { claude: ["claude", "#d97757"], codex: [null, "#111827"], gemini: ["googlegemini", "#4a7ce8"], grok: ["x", "#111"], agy: ["google", "#3f6fd8"], openai: [null, "#0f9f7a"] };
const mark = (id) => {
  if (id === "tiktok" || id === "youtube") return `<span class="logo ${id}">${icon(`b-${id}`)}</span>`;
  const [name, bg] = MARK[id], l = name && kit.logo(name);
  return `<span class="logo brand" style="background:${bg}">${l ? l.svg : icon(id === "openai" ? "i-cpu" : "i-terminal")}</span>`;
};
const STEP = { claude: "Đăng nhập xong, trang Claude hiện một mã. Dán mã đó vào đây.", gemini: "Đăng nhập xong, trang Google hiện một mã. Dán mã đó vào đây.", agy: "Đăng nhập xong, chép địa chỉ của trang cuối (bắt đầu bằng https://antigravity.google/oauth-callback) rồi dán vào đây.",
  codex: "Nhập mã này vào trang vừa mở. Trang này tự nhận khi xong.", grok: "Kiểm đúng mã này trên trang vừa mở rồi đồng ý. Trang này tự nhận khi xong." };

export async function viewAccounts(open = "") {
  leaveAccounts();
  const life = (gone = new AbortController()).signal, here = () => !life.aborted;
  paint(`${head("Tài khoản")}<div class="accts"><div class="glass skel"></div><div class="glass skel"></div></div>`);
  let [chans, muse, ai] = await Promise.all([api("/api/accounts"), api("/api/muse"), api("/api/providers")]);
  if (!here()) return;
  const st = { sel: open || sessionStorage.getItem("acctTab") || "claude", page: 1, login: null, key: false, cookie: false, said: {} };
  const P = () => ai.providers.find((p) => p.id === st.sel);
  const mine = (id) => chans.filter((a) => a.platform === id && (id === "tiktok" || a.via === "muse"));
  const fail = (e) => toast(e.message, true);

  const nav = () => {
    const item = (id, name, n, on, note) => `<button class="aitem ${id === st.sel ? "on" : ""}" data-go="${id}">${mark(id)}<span><b>${esc(name)}</b><small>${note}</small></span>${n ? `<em class="num">${n}</em>` : ""}<i class="dot ${on ? "ok" : ""}"></i></button>`;
    $("#anav").innerHTML = `<div class="label">AI</div>${ai.providers.map((p) => item(p.id, p.name, p.accounts.length, p.ready && !p.accounts.some((a) => a.on && st.said[p.id + a.id]?.ok === false), !p.installed ? "Chưa cài trên máy" : p.accounts.length ? esc(p.accounts.filter((a) => a.on)[0]?.name || "Chưa chọn tài khoản") : "Chưa có tài khoản")).join("")}
      <div class="label">Kênh đăng bài</div>${[["youtube", "YouTube qua Muse"], ["tiktok", "TikTok"]].map(([id, name]) => item(id, name, mine(id).length, mine(id).some((a) => a.status === "ok"), mine(id).length ? esc(mine(id)[0].name || mine(id)[0].handle || "") : "Chưa kết nối")).join("")}`;
    $$("[data-go]").forEach((b) => (b.onclick = () => { stop(); Object.assign(st, { sel: b.dataset.go, page: 1, key: false }); sessionStorage.setItem("acctTab", st.sel); draw(); }));
  };
  const frame = (title, note, tools, foot = "") => { $("#apane").innerHTML = `<header class="ahead">${mark(st.sel)}<div><h3>${esc(title)}</h3><p class="meta">${note}</p></div><span class="tools">${tools}</span></header><div class="alist" id="alist"></div><nav class="pager" id="pages"></nav>${foot}`; };
  const list = (items, html, none) => {
    const el = $("#alist"), size = rowsFitBar(el, $("#pages"), items.length, 62, 8), n = pagesOf(items.length, size);
    st.page = Math.min(st.page, n);
    el.innerHTML = items.slice((st.page - 1) * size, st.page * size).map(html).join("") || `<div class="empty-state"><div class="in"><p>${none}</p></div></div>`;
    pager($("#pages"), st.page, n, (p) => { st.page = p; draw(); });
  };

  // ----- one AI
  const drawAI = (p) => {
    const many = p.accounts.length > 1;
    frame(p.name, !p.installed ? "Lệnh của AI này chưa cài trên máy" : p.id === "agy" ? "Dùng chung mọi tài khoản ở đây" : many ? "Bấm vào tài khoản muốn dùng" : p.id === "openai" ? "Ollama, LM Studio, OpenRouter và mọi máy chủ kiểu OpenAI" : "ClipForge dùng tài khoản này cho mọi việc nối với nó",
      st.login || st.key ? "" : `${p.key ? `<button class="btn" id="addkey">${icon("i-key")}${p.id === "openai" ? "Thêm máy chủ" : "Dùng khoá API"}</button>` : ""}${p.login ? `<button class="btn lime" id="signin" ${p.installed ? "" : "disabled"}>${icon("i-plus")}Đăng nhập thêm</button>` : ""}`);
    if (st.login) return drawLogin(p);
    if (st.key) return drawKey(p);
    list(p.accounts, (a, i) => {
      const said = st.said[p.id + a.id];
      return `<div class="arow rise ${a.on ? "on" : ""}" style="--i:${i}" ${p.id === "agy" ? "" : `data-use="${esc(a.id)}" role="button" tabindex="0"`}><i class="radio"></i><span><b>${esc(a.name)}</b><small class="${said ? (said.ok ? "okc" : "badc") : ""}">${esc(said ? said.text : a.note)}</small></span>
        <button class="btn sm" data-try="${esc(a.id)}">Kiểm tra</button>${a.mine ? `<button class="btn sm icon danger" data-drop="${esc(a.id)}" title="Gỡ">${icon("i-trash", "sm")}</button>` : ""}</div>`;
    }, "Chưa có tài khoản nào");
    if ($("#signin")) $("#signin").onclick = () => signIn(p);
    if ($("#addkey")) $("#addkey").onclick = () => { st.key = true; draw(); };
    $$("[data-use]").forEach((r) => (r.onclick = r.onkeydown = async (e) => {
      if (e.target.closest("button") || (e.key && e.key !== "Enter") || r.classList.contains("on")) return;
      try { ai = await api(`/api/providers/${p.id}/use`, { method: "POST", body: { account: r.dataset.use } }); toast(`${p.name} dùng ${$("b", r).textContent}`); draw(true); } catch (x) { fail(x); }
    }));
    $$("[data-try]").forEach((b) => (b.onclick = async () => {
      b.disabled = true; b.innerHTML = icon("i-loader", "sm spin");
      const r = await api(`/api/providers/${p.id}/test`, { method: "POST", body: { account: b.dataset.try } }).catch((x) => ({ error: x.message }));
      st.said[p.id + b.dataset.try] = { ok: r.ok, text: r.ok ? r.note : r.error || "Không dùng được" };
      if (here() && st.sel === p.id && !st.login && !st.key) draw(true);
    }));
    $$("[data-drop]").forEach((b) => (b.onclick = async () => {
      const a = p.accounts.find((x) => x.id === b.dataset.drop);
      if (!(await ask(`Gỡ ${a.name} khỏi ClipForge?`, null, "Gỡ"))) return;
      try { ai = await api(`/api/providers/${p.id}/accounts/${encodeURIComponent(a.id)}`, { method: "DELETE" }); draw(true); } catch (x) { fail(x); }
    }));
  };
  const signIn = async (p) => {
    st.login = { state: "starting" }; draw();
    try { st.login = await api(`/api/providers/${p.id}/login`, { method: "POST" }); } catch (e) { st.login = null; fail(e); return draw(); }
    if (!here() || st.sel !== p.id) return api(`/api/logins/${st.login.id}`, { method: "DELETE" });
    draw();
    if (p.id !== "agy") wait(p, st.login.id);
  };
  const wait = async (p, id) => {
    while (here() && st.login?.id === id) {
      await new Promise((r) => setTimeout(r, 1500));
      if (st.login?.id !== id) return;
      let v;
      try { v = await api(`/api/logins/${id}`); } catch { continue; }
      if (st.login?.id !== id) return;
      const moved = v.state !== st.login.state || v.url !== st.login.url || v.code !== st.login.code;
      st.login = v;
      if (v.state === "ok") return done(p, () => api(`/api/logins/${id}/keep`, { method: "POST" }));
      if (moved) draw(true);
      if (v.state === "error") return;
    }
  };
  const done = async (p, get) => { st.login = null; try { ai = await get(); toast(`Đã thêm tài khoản ${p.name}`); } catch (e) { fail(e); } st.page = 99; draw(true); };
  const stop = () => { const l = st.login; st.login = null; if (l?.id && !["ok", "error"].includes(l.state)) api(`/api/logins/${l.id}`, { method: "DELETE" }).catch(() => {}); };
  life.addEventListener("abort", stop);
  const drawLogin = (p) => {
    const l = st.login, busy = l.state === "checking";
    $("#alist").innerHTML = `<div class="signin">${l.state === "error" ? `<p class="badc">${esc(l.error)}</p><div class="row2"><button class="btn lime" id="again">${icon("i-refresh")}Thử lại</button><button class="btn" id="quit">Đóng</button></div>`
      : !l.url ? `<p class="meta">${icon("i-loader", "spin")} Đang xin link đăng nhập…</p>`
      : `<a class="btn lime lg" href="${esc(l.url)}" target="_blank" rel="noreferrer">${icon("i-external")}Mở trang đăng nhập</a>
        ${l.code ? `<button class="ucode num" id="ucode" title="Bấm để chép">${esc(l.code)}</button>` : ""}<p class="meta">${STEP[p.id]}</p>
        ${l.paste ? `<form class="addsrc" id="code"><input type="text" name="code" autocomplete="off" placeholder="${p.id === "agy" ? "https://antigravity.google/oauth-callback?code=…" : "Mã đăng nhập"}" required ${busy ? "disabled" : ""}><button class="btn lime" ${busy ? "disabled" : ""}>${busy ? icon("i-loader", "spin") : icon("i-check")}Xác nhận</button></form>` : `<p class="meta">${icon("i-loader", "spin")} Đang chờ bạn đăng nhập</p>`}
        <button class="btn sm" id="quit">Huỷ</button>`}</div>`;
    if ($("#quit")) $("#quit").onclick = () => { stop(); draw(true); };
    if ($("#again")) $("#again").onclick = () => signIn(p);
    if ($("#ucode")) $("#ucode").onclick = () => navigator.clipboard.writeText(l.code).then(() => toast("Đã chép mã"));
    if ($("#code")) $("#code").onsubmit = async (e) => {
      e.preventDefault();
      const code = e.target.code.value.trim();
      $("button", e.target).disabled = true;
      try { const v = await api(`/api/logins/${l.id}`, { method: "POST", body: { code } }); if (p.id === "agy") return done(p, () => api("/api/providers")); st.login = v; draw(true); }
      catch (x) { fail(x); $("button", e.target) && ($("button", e.target).disabled = false); }
    };
  };
  const drawKey = (p) => {
    $("#alist").innerHTML = `<form class="signin left" id="kf">${p.id === "openai" ? `<label class="field">Địa chỉ<input type="text" name="base_url" value="http://127.0.0.1:11434/v1" required></label><label class="field">Model<input type="text" name="model" placeholder="ví dụ qwen3:14b" required></label>` : ""}
      <label class="field">Khoá API<input type="password" name="key" autocomplete="off" placeholder="${p.id === "openai" ? "Để trống nếu chạy trên máy" : "Dán khoá vào đây"}" ${p.id === "openai" ? "" : "required"}></label><label class="field">Tên gợi nhớ<input type="text" name="name" maxlength="60" placeholder="Không bắt buộc"></label>
      <div class="row2"><button class="btn lime">${icon("i-check")}Lưu</button><button type="button" class="btn" id="quit">Huỷ</button>${p.keys ? `<a class="lnk" href="${p.keys}" target="_blank" rel="noreferrer">Lấy khoá ở đâu?</a>` : ""}</div></form>`;
    $("#quit").onclick = () => { st.key = false; draw(true); };
    $("#kf").onsubmit = async (e) => { e.preventDefault(); try { ai = await api(`/api/providers/${p.id}/key`, { method: "POST", body: Object.fromEntries(new FormData(e.target)) }); st.key = false; st.page = 99; toast("Đã lưu"); draw(true); } catch (x) { fail(x); } };
    $("input", $("#kf")).focus();
  };

  // ----- posting channels
  const chan = (a, i) => `<div class="arow rise" style="--i:${i}">${mark(a.platform)}<span><b>${esc(a.name || "Đang chờ đăng nhập…")}</b><small>${esc(a.status === "error" ? a.error || "" : [a.handle, a.topic].filter(Boolean).join(" · "))}</small></span>${a.status === "connecting" ? `<span class="st run">${icon("i-loader", "spin")}Đang nối</span>` : a.status === "ok" ? `<span class="st ok">${icon("i-check")}Sẵn sàng</span>` : `<span class="st bad">Lỗi</span>`}
    ${a.platform === "tiktok" ? `<button class="btn sm icon danger" data-rm="${a.id}" title="Ngắt kết nối">${icon("i-trash", "sm")}</button>` : ""}</div>`;
  const drawTik = () => {
    frame("TikTok", "Mỗi kênh có phiên đăng nhập riêng", `<button class="btn lime" id="addtik">${icon("i-plus")}Kết nối TikTok</button>`);
    list(mine("tiktok"), chan, "Bấm Kết nối, đăng nhập trong cửa sổ Chrome vừa mở");
    $("#addtik").onclick = async () => { try { await api("/api/accounts", { method: "POST", body: { platform: "tiktok" } }); toast("Đăng nhập TikTok trong cửa sổ Chrome vừa mở"); } catch (e) { fail(e); } refresh(true); };
    $$("[data-rm]").forEach((b) => (b.onclick = async () => { if (!(await ask("Ngắt kết nối tài khoản này? Bài đã lên lịch cho nó sẽ bị bỏ.", null, "Đồng ý"))) return; await api(`/api/accounts/${b.dataset.rm}`, { method: "DELETE" }); refresh(true); }));
  };
  const drawTube = () => {
    const sync = muse.sync?.status === "running";
    frame("YouTube qua Muse", `Muse kiểm trùng rồi lên lịch trong Studio · <a href="${esc(muse.thread_url)}" target="_blank" rel="noreferrer" class="lnk">mở thread</a>`, `<button class="btn" id="ck">${icon("i-key")}${muse.cookies ? "Đổi cookie" : "Thêm cookie"}</button><button class="btn lime" id="sync" ${muse.cookies && !sync ? "" : "disabled"}>${icon(sync ? "i-loader" : "i-refresh", sync ? "spin" : "")}${sync ? "Muse đang trả lời" : "Đồng bộ kênh"}</button>`);
    if (st.cookie) {
      $("#alist").innerHTML = `<form class="signin left" id="cf"><label class="field">Cookie muse.ai<textarea name="raw" style="height:140px" placeholder="Cookie-Editor → Export → JSON" required></textarea></label><div class="row2"><button class="btn lime">${icon("i-check")}Lưu</button><button type="button" class="btn" id="quit">Huỷ</button></div></form>`;
      $("#quit").onclick = () => { st.cookie = false; draw(true); };
      $("#cf").onsubmit = async (e) => { e.preventDefault(); try { await api("/api/muse/cookies", { method: "POST", body: { raw: e.target.raw.value } }); st.cookie = false; toast("Đã lưu cookie muse.ai"); refresh(true); } catch (x) { fail(x); } };
    } else list(mine("youtube"), chan, muse.sync?.status === "error" ? esc(muse.sync.error) : "Bấm Đồng bộ kênh để lấy danh sách từ Muse");
    $("#ck").onclick = () => { st.cookie = !st.cookie; draw(true); };
    $("#sync").onclick = async () => { try { await api("/api/muse/sync", { method: "POST", body: { ask: true } }); toast("Đã hỏi Muse danh sách kênh"); } catch (e) { fail(e); } refresh(true); };
  };

  const draw = (still) => {
    if (!here()) return;
    nav();
    st.sel === "tiktok" ? drawTik() : st.sel === "youtube" ? drawTube() : drawAI(P() || (st.sel = "claude", P()));
    if (still) $$("#apane .rise").forEach((x) => x.classList.remove("rise"));
  };
  const refresh = async (force) => {
    const was = JSON.stringify([chans, muse]);
    [chans, muse] = await Promise.all([api("/api/accounts"), api("/api/muse")]);
    if (here() && (force || (was !== JSON.stringify([chans, muse]) && !st.cookie && !st.key && !st.login))) draw(true);
  };
  paint(`${head("Tài khoản")}<div class="accts"><aside class="glass anav" id="anav"></aside><section class="glass apane" id="apane"></section></div>`);
  draw();
  onFit(() => st.key || st.cookie || st.login || draw(true));
  const t = setInterval(() => document.hidden || refresh().catch(() => {}), 4000);
  life.addEventListener("abort", () => clearInterval(t));
}
