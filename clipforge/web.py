"""Routes of the studio, the chat, MCP, the AI page and the autopilot."""
import asyncio
import json
import re
import time
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel

from . import ai_accounts, autopilot, chat, db, logins, providers, studio, tools
from .config import DATA, HOST
from .edit import clone, project, sfx

r = APIRouter()
UPLOADS = DATA / "uploads"


def ok(f, *a, **k):
    try:
        return f(*a, **k)
    except studio.Problem as e:
        raise HTTPException(400, str(e)) from e
    except project.NoSource as e:
        raise HTTPException(409, str(e)) from e


class Any_(BaseModel):
    model_config = {"extra": "allow"}


# ---------- studio ----------
@r.get("/api/catalog")
def catalog():
    return studio.catalog()


@r.get("/api/demo/{kind}/{name}")
def demo(kind: str, name: str):
    try:
        return studio.demo(kind, name)
    except KeyError:
        raise HTTPException(404) from None


@r.get("/api/sfx/{name}")
def sound(name: str):
    if name not in sfx.NAMES:
        raise HTTPException(404)
    return FileResponse(project.cue_file(name), media_type="audio/wav")


@r.get("/api/edit/{cid}")
def edit_view(cid: str):
    return ok(studio.view, cid)


@r.post("/api/edit/{cid}/open")
def edit_open(cid: str):
    return {"state": ok(studio.open_clip, cid)}


class EditIn(BaseModel):
    edit: dict
    note: str = ""


@r.put("/api/edit/{cid}")
def edit_save(cid: str, e: EditIn):
    return ok(studio.commit, cid, e.edit, e.note or "Sửa tay", "Bạn")


class OpsIn(BaseModel):
    ops: list[dict]
    note: str = ""


@r.post("/api/edit/{cid}/ops")
def edit_ops(cid: str, o: OpsIn):
    return ok(studio.change, cid, o.ops, o.note or "Sửa tay", "Bạn")


@r.post("/api/edit/{cid}/preview")
def edit_preview(cid: str, e: EditIn):
    """Compile without saving, for trying things out."""
    clip, _ = ok(studio._ready, cid)
    bad = project.check(e.edit, clip)
    if bad:
        raise HTTPException(400, "; ".join(bad))
    return {"comp": studio.public(project.build(clip, e.edit), clip)}


class RedirectIn(BaseModel):
    wish: str = ""
    style: Optional[str] = None
    full: bool = False


@r.post("/api/edit/{cid}/redirect")
def edit_redirect(cid: str, d: RedirectIn):
    return ok(studio.redirect, cid, d.wish, d.style, d.full, "Đạo diễn")


@r.post("/api/edit/{cid}/restore/{n}")
def edit_restore(cid: str, n: int):
    clip, _ = ok(studio._ready, cid)
    v = project._json(project.folder(clip) / "versions" / f"{n:03d}.json")
    if not v:
        raise HTTPException(404)
    return ok(studio.commit, cid, v["edit"], f"Quay lại bản {n}", "Bạn")


@r.get("/api/edit/{cid}/version/{n}")
def edit_version(cid: str, n: int):
    clip, _ = ok(studio._ready, cid)
    v = project._json(project.folder(clip) / "versions" / f"{n:03d}.json")
    if not v:
        raise HTTPException(404)
    return {"comp": studio.public(project.build(clip, v["edit"]), clip)}


@r.post("/api/edit/{cid}/render")
def edit_render(cid: str):
    return {"message": ok(studio.render, cid)}


@r.get("/api/edit/{cid}/check")
def edit_check(cid: str):
    return ok(studio.review, cid)


@r.get("/api/edit/{cid}/look")
def edit_look(cid: str, t: str = ""):
    return Response(ok(studio.look, cid, [float(x) for x in t.split(",") if x]), media_type="image/jpeg")


# ---------- uploads ----------
@r.post("/api/upload")
async def upload(req: Request, name: str = "video.mp4"):
    UPLOADS.mkdir(exist_ok=True)
    safe = re.sub(r"[^\w\-. ]+", "", name).strip(". ")[-90:] or "video.mp4"
    p = UPLOADS / f"{int(time.time())}-{safe}"
    with open(p, "wb") as f:
        async for chunk in req.stream():
            f.write(chunk)
    return {"url": str(p)}


# ---------- chat ----------
@r.get("/api/chats")
def chats(clip: str = ""):
    return db.query("SELECT * FROM chats WHERE (?='' OR clip_id=?) AND title<>'' ORDER BY updated DESC LIMIT 500", (clip, clip))


class ChatIn(BaseModel):
    clip: str = ""
    model: str = ""


@r.post("/api/chats")
def chat_new(c: ChatIn):
    return chat.create(c.clip, c.model)


@r.get("/api/chats/{cid}")
def chat_get(cid: str):
    c = db.get("chats", cid)
    if not c:
        raise HTTPException(404)
    events, busy = chat.history(cid)
    return {**c, "events": events, "busy": busy}


@r.delete("/api/chats/{cid}")
def chat_del(cid: str):
    chat.remove(cid)
    return {"ok": True}


class SayIn(BaseModel):
    text: str
    context: str = ""


@r.post("/api/chats/{cid}/say")
def chat_say(cid: str, m: SayIn):
    try:
        chat.session(cid).send(m.text.strip(), m.context)
    except KeyError:
        raise HTTPException(404) from None
    return {"ok": True}


@r.post("/api/chats/{cid}/stop")
def chat_stop(cid: str):
    chat.session(cid).stop()
    return {"ok": True}


class AnswerIn(BaseModel):
    ask: str
    ok: bool


@r.post("/api/chats/{cid}/answer")
def chat_answer(cid: str, a: AnswerIn):
    chat.session(cid).answer(a.ask, a.ok)
    return {"ok": True}


@r.websocket("/ws")
async def ws(sock: WebSocket):
    if not same_site(sock.headers):
        return await sock.close(4403)
    await sock.accept()
    loop, q = asyncio.get_running_loop(), asyncio.Queue()
    push = lambda ev: loop.call_soon_threadsafe(q.put_nowait, ev)  # noqa: E731
    studio.listeners.add(push)

    async def out():
        while True:
            await sock.send_text(json.dumps(await q.get(), ensure_ascii=False))
    task = asyncio.create_task(out())
    try:
        while True:
            await sock.receive_text()                         # the page only listens; pings keep the line open
    except WebSocketDisconnect:
        pass
    finally:
        studio.listeners.discard(push)
        task.cancel()


def same_site(h):
    """Requests from other web pages carry their own Origin: refuse them (this server can edit and post)."""
    o = h.get("origin")
    host = h.get("host", "")
    return (not o or o.split("://", 1)[-1] == host) and (HOST not in ("127.0.0.1", "localhost") or re.match(r"(127\.0\.0\.1|localhost|testserver)(:\d+)?$", host) is not None)


# ---------- MCP ----------
@r.post("/mcp")
async def mcp_post(req: Request):
    try:
        msg = await req.json()
    except ValueError:
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "not JSON"}}, 400)
    many = isinstance(msg, list)
    out = [x for x in [await asyncio.to_thread(tools.mcp, m) for m in (msg if many else [msg])] if x]
    return JSONResponse(out if many else out[0]) if out else Response(status_code=202)


@r.get("/mcp")
def mcp_get():
    return Response(status_code=405)


# ---------- AI wiring ----------
@r.get("/api/quota")
def claude_quota(refresh: bool = False):
    return providers.quota(refresh)


@r.get("/api/providers")
def prov():
    return providers.status()


class RouteIn(BaseModel):
    task: str
    provider: str
    model: str = ""


@r.post("/api/providers/route")
def prov_route(x: RouteIn):
    if x.task not in providers.TASKS or x.provider not in providers.PROVIDERS:
        raise HTTPException(400)
    if x.task == "chat" and not providers.PROVIDERS[x.provider].get("chat"):
        raise HTTPException(400, "Trò chuyện cần Claude")
    providers.save(routes={x.task: x.provider + (f":{x.model}" if x.model else "")})
    return providers.status()


class ProvIn(BaseModel):
    model: str = ""


@r.post("/api/providers/{pid}")
def prov_set(pid: str, x: ProvIn):
    if pid not in providers.PROVIDERS:
        raise HTTPException(404)
    providers.save(providers={pid: {**providers.conf(pid), "model": x.model.strip()}})
    return providers.status()


class FallbackIn(BaseModel):
    order: list[str]


@r.post("/api/providers-fallback")
def prov_fallback(x: FallbackIn):
    providers.save(fallback=[p for p in x.order if p in providers.PROVIDERS])
    return providers.status()


# ---------- AI accounts ----------
AI_ERRORS = (logins.LoginError, providers.ProviderError, ai_accounts.AccountError)


def ai(f, *a, **k):
    try:
        return f(*a, **k)
    except AI_ERRORS as e:
        raise HTTPException(400, str(e)[:240]) from e


class AccountIn(BaseModel):
    account: Optional[str] = None


class KeyIn(BaseModel):
    key: str = ""
    name: str = ""
    base_url: str = ""
    model: str = ""


class CodeIn(BaseModel):
    code: str


@r.post("/api/providers/{pid}/test")
def prov_test(pid: str, x: AccountIn = AccountIn()):
    if pid not in providers.PROVIDERS:
        raise HTTPException(404)
    try:
        return providers.check(pid, x.account)
    except AI_ERRORS as e:
        return {"ok": False, "error": str(e)}


@r.post("/api/providers/{pid}/use")
def prov_use(pid: str, x: AccountIn):
    ai(providers.use, pid, x.account or "")
    return providers.status()


@r.post("/api/providers/{pid}/key")
def prov_key(pid: str, x: KeyIn):
    was = providers.current(pid)
    aid = ai(logins.add_key, pid, x.key, x.name, x.base_url, x.model)
    if not was:
        providers.use(pid, aid)
    return providers.status()


@r.post("/api/providers/{pid}/login")
def prov_login(pid: str):
    if pid == "agy":                                              # Google's page hands the code to an address the owner copies back
        g = ai(ai_accounts.start_login)
        return {"id": "agy-" + g["state"], "provider": pid, "state": "waiting", "url": g["url"], "code": "", "paste": True, "error": "", "account": ""}
    return ai(logins.start, pid).view()


@r.get("/api/logins/{lid}")
def login_view(lid: str):
    return ai(logins.get, lid).view()


@r.post("/api/logins/{lid}")
def login_code(lid: str, x: CodeIn):
    if lid.startswith("agy-"):
        return {"id": lid, "provider": "agy", "state": "ok", "account": ai(ai_accounts.finish_login, x.code, lid[4:])}
    it = ai(logins.get, lid)
    ai(it.paste, x.code)
    return it.view()


@r.delete("/api/logins/{lid}")
def login_stop(lid: str):
    logins.cancel(lid)
    return {"ok": True}


@r.post("/api/logins/{lid}/keep")
def login_keep(lid: str):
    """After a finished sign-in: drop the older login of the same person, start using the account if it is the only one."""
    it = ai(logins.get, lid)
    if it.state != "ok":
        raise HTTPException(400, "Chưa đăng nhập xong")
    was = providers.current(it.pid)
    if it.replaced:
        ai(logins.remove, it.pid, it.replaced)
    if not was or was["id"] in (it.replaced or None, it.dir.name):
        providers.use(it.pid, it.dir.name)
    logins.cancel(lid)
    return providers.status()


@r.delete("/api/providers/{pid}/accounts/{aid}")
def prov_forget(pid: str, aid: str):
    ai(ai_accounts.remove, aid) if pid == "agy" else ai(logins.remove, pid, aid)
    return providers.status()


# ---------- autopilot, styles ----------
@r.get("/api/autopilot")
def ap_get():
    return autopilot.status()


@r.post("/api/autopilot")
def ap_set(x: Any_):
    return ok(autopilot.save, x.model_dump())


class CloneIn(BaseModel):
    url: str
    name: str = ""


@r.post("/api/styles/clone")
def style_clone(c: CloneIn):
    try:
        return clone.make(c.url, c.name)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"Không học được video này: {str(e)[:200]}") from e


@r.delete("/api/styles/{sid}")
def style_del(sid: str):
    if not clone.remove(sid):
        raise HTTPException(400, "Chỉ xoá được phong cách bạn tự tạo")
    return {"ok": True}
