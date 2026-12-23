"""clipforge <command>: the terminal door. Everything that touches clips goes through the running server's tools."""
import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

from .config import HOST, PORT, ROOT

URL = f"http://{HOST}:{PORT}"


def rpc(msg):
    req = urllib.request.Request(URL + "/mcp", json.dumps(msg).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        body = r.read()
    return json.loads(body) if body else None


def tool(name, **args):
    try:
        r = rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": {k: v for k, v in args.items() if v is not None}}})["result"]
    except urllib.error.URLError:
        sys.exit("ClipForge chưa chạy. Bật bằng ./run.sh")
    text = "\n".join(c.get("text", "") for c in r["content"])
    if r["isError"]:
        sys.exit(text)
    return text


def make(a):
    first = tool("make_clips", url=a.url, clips=a.clips, length=a.length, style=a.style, start=a.start, end=a.end, caption_language=a.captions, full_edit=a.full)
    jid = first.split()[1]
    print(first)
    last = ""
    while True:
        with urllib.request.urlopen(f"{URL}/api/jobs/{jid}") as r:
            j = json.load(r)
        now = f"{j['progress']}% {j['step']}"
        if now != last:
            print(now, flush=True)
            last = now
        if j["status"] in ("done", "failed", "cancelled"):
            break
        time.sleep(2)
    if j["status"] != "done":
        sys.exit(j["error"] or j["status"])
    for c in j["clips"]:
        print(f"{c['score']:3} {c['status']:7} {c['id']}  {c['title']}\n    {c['file'] or c['error']}")


def mcp(_):
    """MCP over stdio for clients that cannot speak HTTP: every line is passed on to the server."""
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        try:
            out = rpc(msg)
        except urllib.error.URLError:
            out = {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32000, "message": "ClipForge is not running; start it with ./run.sh"}} if msg.get("id") is not None else None
        if out:
            print(json.dumps(out, ensure_ascii=False), flush=True)


def doctor(_):
    from . import providers
    from .edit import bank
    ok = True

    def line(good, name, note=""):
        nonlocal ok
        ok &= bool(good) or name.startswith("(")
        print(("ok   " if good else "THIẾU"), name, note)
    for b, why in (("ffmpeg", "cắt và xuất video"), ("ffprobe", ""), ("google-chrome", "vẽ đồ hoạ"), ("node", "yt-dlp cần để tải YouTube")):
        line(shutil.which(b), b, why)
    enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout if shutil.which("ffmpeg") else ""
    line("h264_nvenc" in enc, "(NVENC)", "không có thì dùng CPU, chậm hơn")
    line(shutil.disk_usage(ROOT).free > 5 * 2 ** 30, "ổ đĩa", f"còn {shutil.disk_usage(ROOT).free / 2 ** 30:.1f} GB")
    line(len(bank.blocks()) and len(bank.styles()), "kho mẫu", f"{len(bank.blocks())} mẫu, {len(bank.styles())} phong cách")
    for p in providers.status()["providers"]:
        line(p["ready"], f"(AI {p['name']})")
    try:
        urllib.request.urlopen(URL + "/api/system", timeout=3)
        line(True, "máy chủ", URL)
    except OSError:
        line(False, "(máy chủ)", "chưa chạy: ./run.sh")
    sys.exit(0 if ok else 1)


def sheet(a):
    from .edit import sheet as s
    s.main([a.out, *a.styles])


def main():
    p = argparse.ArgumentParser(prog="clipforge", description="Video dài thành clip dọc, dựng bằng mẫu, điều khiển bằng AI.")
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make", help="tạo clip từ một link hoặc file")
    m.add_argument("url")
    m.add_argument("-n", "--clips", type=int, default=6)
    m.add_argument("-l", "--length", default="30to60", choices=["under30", "30to60", "60to90", "90to180"])
    m.add_argument("-s", "--style", default="auto")
    m.add_argument("--start", type=float)
    m.add_argument("--end", type=float)
    m.add_argument("--captions", help="ngôn ngữ phụ đề, ví dụ vi")
    m.add_argument("--full", action="store_true", help="mở mọi hiệu ứng")
    m.set_defaults(f=make)
    for name, tname, hlp in (("jobs", "list_jobs", "hàng đợi"), ("clips", "list_clips", "các clip"), ("styles", "list_styles", "phong cách")):
        sub.add_parser(name, help=hlp).set_defaults(f=lambda a, t=tname: print(tool(t)))
    b = sub.add_parser("blocks", help="các mẫu theo loại")
    b.add_argument("kind", choices=["graphic", "effect", "hook", "caption", "transition"])
    b.set_defaults(f=lambda a: print(tool("list_templates", kind=a.kind)))
    r = sub.add_parser("render", help="xuất lại một clip")
    r.add_argument("clip")
    r.set_defaults(f=lambda a: print(tool("render_clip", clip=a.clip)))
    c = sub.add_parser("clone-style", help="học phong cách từ một video")
    c.add_argument("video")
    c.add_argument("--name", default="")
    c.set_defaults(f=lambda a: print(tool("clone_style", video=a.video, name=a.name)))
    s = sub.add_parser("sheet", help="ảnh xem nhanh các phong cách")
    s.add_argument("out")
    s.add_argument("styles", nargs="*")
    s.set_defaults(f=sheet)
    sub.add_parser("mcp", help="MCP qua stdio").set_defaults(f=mcp)
    sub.add_parser("doctor", help="kiểm tra máy").set_defaults(f=doctor)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
