"""Fast checks, no GPU, no network: python -m pytest tests -q"""
import json
import os
import tempfile
import time

os.environ.setdefault("CLIPFORGE_DATA", tempfile.mkdtemp(prefix="cftest-"))

import pytest  # noqa: E402

from clipforge import autopilot, db, llm, providers, studio, tools, web  # noqa: E402
from clipforge.config import LENGTHS  # noqa: E402,F401
from clipforge.edit import auto, bank, compile as comp_, direct, picture, qc, scene  # noqa: E402

db.init()
SAY = "so we made six million dollars in one week . and then nobody called us back . that is the part people forget".split()
WORDS = [{"w": w, "s": round(10 + i * .4 + (1.5 if i > 9 else 0), 2), "e": round(10.35 + i * .4 + (1.5 if i > 9 else 0), 2), "i": i} for i, w in enumerate(SAY)]
FACTS = {"w": 1920, "h": 1080, "dur": 40, "scan": [{"t": float(t), "cut": t == 0, "faces": [[.5, .33, .28]]} for t in range(40)], "cam": None, "duo": None, "text": {"captions": None, "static": [], "busy": 0},
         "face_share": 1, "big_face": .28, "duo_share": 0}


def edit(**kw):
    return {"v": 1, "style": "talk", "layout": "face", "src": {"offset": 6}, "keep": [[10, 19]], "hook": {"text": "Six *million* in a week"}, "captions": {"on": "auto"}, "graphics": [], **kw}


# ---------- templates ----------
@pytest.mark.parametrize("bid", sorted(bank.blocks()))
def test_every_template_accepts_its_own_demo(bid):
    b = bank.blocks()[bid]
    assert bank.check_props(b, b.get("demo") or {})[1] == []
    c = studio.demo("block", bid)
    assert c["items"] or c["back"] or c["picture"]["scenes"]


@pytest.mark.parametrize("sid", sorted(bank.styles()))
def test_every_style_compiles(sid):
    c = comp_.build(edit(style=sid), FACTS, WORDS)
    assert c["dur"] == 9 and any(i["id"] == "hook" for i in c["items"]) and any(i["id"].startswith("cap-") for i in c["items"])
    for i in c["items"]:
        assert 0 <= i["at"] and i["at"] + i["dur"] <= c["dur"] + .01


def test_bad_props_are_named():
    b = bank.blocks()["stat"]
    assert "is missing" in bank.check_props(b, {"label": "x"})[1][0]
    assert "longer" in bank.check_props(b, {"value": "1" * 40, "label": "x"})[1][0]


# ---------- compiler ----------
def test_compile_is_deterministic_and_keeps_captions_on_their_words():
    e = edit(keep=[[10, 13], [15, 19]])
    a, b = (json.dumps(comp_.build(e, FACTS, WORDS)) for _ in range(2))
    assert a == b
    tl = comp_.Timeline(e["keep"])
    assert tl.dur == 7 and tl.clip(16) == 4 and tl.source(4) == 16 and not tl.has(14)


def test_graphics_stay_on_their_moment_when_a_cut_moves():
    g = [{"id": "g1", "block": "stat", "t": 17.0, "dur": 1.8, "props": {"value": "6M", "label": "in a week"}}]
    at = lambda keep: next(i["at"] for i in comp_.build(edit(graphics=g, keep=keep), FACTS, WORDS)["items"] if i["id"] == "g1")  # noqa: E731
    assert at([[10, 19]]) == 7 and at([[10, 12], [14, 19]]) == 5


def test_slurs_are_masked():
    assert comp_.mask("retarded") == "r*******"


def test_scene_times_count_from_the_end():
    ks = scene.resolve([[0, 1], [.2, 1.4], [-.3, 1.4], [-0.0, 1]], 3)
    assert [k[0] for k in ks] == [0, .2, 2.7, 3]


def test_old_layout_names_still_mean_something():
    assert set(picture.OLD.values()) <= set(picture.LAYOUTS)


# ---------- director ----------
def ask_director(monkeypatch, answer):
    monkeypatch.setattr(providers, "ask", lambda *a: json.dumps(answer))
    return direct.direct({"title": "x", "topic": "", "text": ""}, WORDS, "x", "en", [bank.style("talk")], True, 9, backend="claude")


def test_director_drops_invented_numbers(monkeypatch):
    r = ask_director(monkeypatch, {"hook": "They made six million", "graphics": [{"block": "stat", "word": 4, "secs": 2, "props": {"value": "$9 billion", "label": "made"}}]})
    assert r["graphics"] == []
    r = ask_director(monkeypatch, {"hook": "They made six million", "graphics": [{"block": "stat", "word": 4, "secs": 2, "props": {"value": "$6M", "label": "made in one week"}}]})
    assert [g["block"] for g in r["graphics"]] == ["stat"]


def test_director_refuses_a_hook_nobody_said(monkeypatch):
    assert "hook" not in ask_director(monkeypatch, {"hook": "They lost 900 people that day"})


def test_numbers_are_understood_in_words():
    assert {"6", "6000000"} <= direct._numbers("six million dollars") and "44000" in direct._numbers("forty four thousand") and "25" in direct._numbers("$25 off")


def test_tighten_removes_silence_and_never_speech():
    keep = direct.tighten(WORDS, 10, 19.5)
    assert len(keep) == 2 and all(any(a <= (w["s"] + w["e"]) / 2 <= b for a, b in keep) for w in WORDS if w["e"] < 19.4)


# ---------- operations ----------
def test_operations():
    e = studio.apply(edit(), [{"do": "add", "block": "stat", "word": 4, "props": {"value": "6M", "label": "x"}}, {"do": "cut", "from": 10, "to": 12}, {"do": "hook", "text": "New"}], WORDS)
    assert e["graphics"][0]["t"] == pytest.approx(WORDS[4]["s"] - .08) and len(e["keep"]) == 2 and e["hook"]["text"] == "New"
    e = studio.apply(e, [{"do": "keep", "from": 10, "to": 12}], WORDS)
    assert len(e["keep"]) == 1
    with pytest.raises(studio.Problem):
        studio.apply(edit(), [{"do": "remove", "id": "nope"}], WORDS)
    with pytest.raises(studio.Problem):
        studio.apply(edit(), [{"do": "add", "block": "stat"}], WORDS)


def test_cut_words_are_noticed_and_repaired():
    e = edit(keep=[[10.2, 13.7]])
    found = qc.speech_checks(e, WORDS)
    assert {f["kind"] for f in found} == {"cut-in", "cut-out"}
    e, done = qc.fix(e, WORDS, found)
    assert len(done) == 2 and qc.speech_checks(e, WORDS) == []


# ---------- AI plug board ----------
def test_next_provider_takes_over(monkeypatch):
    def fake(pid, model, prompt, timeout):
        if pid == "claude":
            raise providers.ProviderError("Claude đã hết hạn mức")
        return '{"picks": 1}'
    monkeypatch.setattr(providers, "ask", fake)
    monkeypatch.setattr(providers, "chain", lambda task: [("claude", ""), ("agy", "")])
    assert llm.run("clone", {}, lambda o: (o, [])) == {"picks": 1}


def test_salvage_reads_messy_json():
    assert llm.salvage('Sure!\n```json\n{"a": [1,2,],}\n```') == {"a": [1, 2]}


def test_plain_errors():
    assert "hết hạn mức" in providers.plain("You've hit your limit", "Claude")


# ---------- doors ----------
def test_mcp_speaks_the_protocol():
    r = tools.mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})["result"]
    assert r["capabilities"]["tools"] == {}
    listed = tools.mcp({"id": 2, "method": "tools/list"})["result"]["tools"]
    assert len(listed) == len(tools.TOOLS) and all(t["inputSchema"]["type"] == "object" for t in listed)
    bad = tools.mcp({"id": 3, "method": "tools/call", "params": {"name": "get_clip", "arguments": {"clip": "nope"}}})["result"]
    assert bad["isError"] and "nope" in bad["content"][0]["text"]
    assert tools.mcp({"method": "notifications/initialized"}) is None


def test_publishing_always_asks():
    assert {n for n, t in tools.TOOLS.items() if t["ask"]} == {"schedule_posts", "send_to_drive", "set_autopilot"}


def test_other_web_pages_are_refused():
    assert web.same_site({"host": "127.0.0.1:7860"}) and web.same_site({"host": "127.0.0.1:7860", "origin": "http://127.0.0.1:7860"})
    assert not web.same_site({"host": "127.0.0.1:7860", "origin": "https://evil.example"}) and not web.same_site({"host": "evil.example", "origin": "http://evil.example"})


# ---------- autopilot ----------
def test_autopilot_is_off_and_needs_a_source():
    assert autopilot.status()["on"] is False
    with pytest.raises(studio.Problem):
        autopilot.save({"on": True})
    assert autopilot.status()["on"] is False


def test_autopilot_takes_free_slots_only():
    a = autopilot.next_slot(["20:00", "22:00"], "acc")
    db.insert("posts", id=db.new_id("post"), account_id="acc", scheduled_at=a, status="scheduled")
    b = autopilot.next_slot(["20:00", "22:00"], "acc")
    assert a > time.time() and b > a


def test_first_cut_without_any_ai(monkeypatch):
    clip = {"id": "c", "job_id": "j", "idx": 1, "start": 10, "end": 19, "title": "T", "hook": "Six million", "topic": ""}
    monkeypatch.setattr(auto.project, "facts", lambda c: FACTS)
    monkeypatch.setattr(auto.project, "words", lambda c: WORDS)
    monkeypatch.setattr(auto.project, "_json", lambda p, d=None: {"offset": 6, "dur": 20, "language": "en"})
    monkeypatch.setattr(auto.direct, "direct", lambda *a, **k: (_ for _ in ()).throw(llm.LLMError("offline")))
    e, warn = auto.draft(clip, {"mode": "auto", "layout": "auto", "options": {}, "title": "x"})
    assert "mặc định" in warn and e["layout"] == "face" and e["hook"]["text"] == "Six million" and comp_.build(e, FACTS, WORDS)["items"]


def test_exports_can_read_personal_templates_and_nothing_else():
    from clipforge.config import DATA, ROOT
    from clipforge.edit.stage import _Handler
    mine = DATA / "blocks" / "mine" / "block.js"
    mine.parent.mkdir(parents=True, exist_ok=True)
    mine.write_text("x")
    (DATA / "secrets").mkdir(exist_ok=True)
    (DATA / "secrets" / "k.json").write_text("{}")
    h = _Handler.__new__(_Handler)
    assert h.translate_path("/blocks/mine/block.js?v=1") == str(mine.resolve())
    assert h.translate_path("/blocks/stat/block.js") == str(ROOT / "blocks/stat/block.js")
    for p in ("/secrets/k.json", "/blocks/../secrets/k.json", "/clipforge/app.py", "/blocks/../clipforge/app.py"):
        assert h.translate_path(p) == str(ROOT / "404")


def test_uploaded_file_keeps_its_own_name(tmp_path):
    from clipforge.pipeline import fetch
    p = tmp_path / "1798017603-My video.mp4"
    p.write_bytes(b"x")
    assert fetch.probe(str(p))["title"] == "My video"


def test_claude_quota_is_read_from_the_cli():
    t = "Current session: 13% used · 10m of 5h · resets Dec 24, 1:20pm (Asia/Ho_Chi_Minh)\nCurrent week (all models): 2% used · day 2 of 7 · resets Dec 30, 6am (Asia/Ho_Chi_Minh)\n"
    assert providers.read_quota(t) == {"session": {"used": 13, "resets": "13:20 ngày 24/12"}, "week": {"used": 2, "resets": "06:00 ngày 30/12"}}
    assert "session" not in providers.read_quota("Current week (all models): 96% used · resets Dec 28, 2pm (x)")
    assert providers.read_quota("Estimated cost: $0") == {}


def test_lists_come_in_pages():
    from clipforge import app
    for i in range(7):
        db.insert("jobs", id=f"pj{i}", title=f"v{i}", mode="auto" if i else "podcast", status="done", options={}, created=i)
        db.insert("clips", id=f"pc{i}", job_id=f"pj{i}", idx=1, start=0, end=9, title=f"c{i}", score=50 + i, status="ready")
    a, b, last = (app.list_clips(page=p, size=3) for p in (1, 2, 99))
    assert [c["id"] for c in a["items"]] == ["pc6", "pc5", "pc4"] and [c["id"] for c in b["items"]] == ["pc3", "pc2", "pc1"]
    assert a["total"] == 7 and last["page"] == 3 and len(last["items"]) == 1 and a["modes"] == {"auto": 6, "podcast": 1}
    assert app.list_clips(mode="podcast")["total"] == 1 and {c["id"] for c in app.list_clips(ids="pc1,pc2")} == {"pc1", "pc2"}
    assert app.list_jobs(page=1, size=2)["total"] == 7 and app.list_jobs(page=1, size=2)["items"][0]["clips"] == 1


def test_every_ai_keeps_several_accounts(tmp_path, monkeypatch):
    from clipforge import logins
    monkeypatch.setattr(logins, "ROOT", tmp_path / "ai")
    for k in logins.KINDS.values():
        monkeypatch.setitem(k, "machine", tmp_path / "machine")
        monkeypatch.setitem(k, "found", tmp_path / "found")
    (tmp_path / "found/work").mkdir(parents=True)
    (tmp_path / "found/work/.credentials.json").write_text("{}")
    assert [a["id"] for a in logins.accounts("claude")] == ["@work"] and providers.current("claude") is None      # never taken without asking
    a, b = logins.add_key("gemini", "k" * 20), logins.add_key("gemini", "z" * 20, "Dự phòng")
    assert providers.active("gemini") == a
    providers.use("gemini", b)
    e = logins.env("gemini", b)
    assert providers.active("gemini") == b and e["GEMINI_API_KEY"] == "z" * 20 and e["GEMINI_CLI_HOME"].endswith(b)
    assert (tmp_path / "ai/gemini" / b / "key").stat().st_mode & 0o77 == 0
    logins.remove("gemini", b)
    assert providers.active("gemini") == a
    for bad in ("@work", "", "a_../../..", "@../x"):
        with pytest.raises(logins.LoginError):
            logins.remove("claude", bad)
    with pytest.raises(logins.LoginError):
        logins.add_key("grok", "short")
    s = logins.add_key("openai", "", "", "http://127.0.0.1:11434/v1", "qwen3:14b")
    assert logins.meta("openai", s)["model"] == "qwen3:14b"


def test_one_line_titles_are_measured_when_they_are_cut_to_their_box():
    """A line that hides its overflow must carry data-nowrap, or the fitting never sees that it is too long."""
    import re
    from clipforge.config import ROOT
    for f in (ROOT / "blocks").glob("hook-*/block.js"):
        s = f.read_text(encoding="utf-8")
        for name in re.findall(r"\.(\w+)\{(?=[^}]*overflow:hidden)(?=[^}]*white-space:nowrap)", s):
            assert re.search(rf'class="{name}"[^>]*data-nowrap', s), f"{f.parent.name}: .{name}"
