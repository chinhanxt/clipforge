"""Measure a language model on real jobs, without downloading or rendering anything.

    .venv/bin/python -m clipforge.eval --llm agy --job job_dbcaca57ffbe [--job ...] [--translate vi]

Re-uses the job folder (transcript.json, audio.wav, info.json), builds the same candidates as a real run,
then runs rank + copy (+ translate) on the chosen backend. Report per job:
  calls / json_ok / passed first try / fallback used / seconds, the picked clips,
  and overlap with the clips already in the library for that job (the reference run).
Saved to data/eval/<job>__<llm>.json. Calls run one at a time.
"""
import argparse
import json
import time

from . import db, templates
from .config import DATA, JOBS, LENGTHS
from .pipeline import fetch, judge, render, run, signals, transcribe


def _iou(a, b):
    inter = max(0.0, min(a[1], b[1]) - max(a[0], b[0]))
    union = max(a[1], b[1]) - min(a[0], b[0])
    return inter / union if union > 0 else 0.0


def evaluate(job_id, backend, translate_to=None, mode=None):
    job = db.get("jobs", job_id)
    if not job:
        raise SystemExit(f"no job {job_id}")
    d = JOBS / job_id
    info = json.loads((d / "info.json").read_text(encoding="utf-8"))
    tr = json.loads((d / "transcript.json").read_text(encoding="utf-8"))
    words, spoken = tr["words"], tr["language"]
    mode, n = mode or job["mode"], int(job["max_clips"] or 8)
    min_len, max_len = LENGTHS.get(job["length"], LENGTHS["30to60"])
    cap_lang = job["cap_lang"] or spoken
    loud = signals.loudness_db(transcribe.read_pcm(d / "audio.wav"))
    sig = signals.build(mode, loud, words, info.get("_raw_heatmap"), job["start"], fetch.chat_series(None, job["start"], len(loud)))
    dur = float(len(loud))
    cuts = [c["start"] - job["start"] for c in info.get("_chapters") or [] if 0 < c["start"] - job["start"] < dur]

    templates.load()
    cands = run.find_moments(mode, sig, words, dur, n, min_len, max_len, cuts, backend)
    stats = []
    t0 = time.time()
    clips, warn = run.choose(mode, cands, n, info.get("title", ""), cap_lang, backend, stats)
    trans = None
    if translate_to and clips:
        size = templates.get("caption", templates.for_tone("caption", mode, clips[0].get("tone", "")), mode)["style"].get("words", 3)
        groups = render.caption_groups(words, clips[0]["start"], clips[0]["end"], size=size)
        lines = [" ".join(w["w"] for w in g) for g in groups]
        try:
            got = judge.translate({"0": lines}, translate_to, backend, stats).get("0")
            trans = {"lines": len(lines), "out": got[:6]} if got else {"lines": len(lines), "error": "wrong line count"}
        except judge.LLMError as e:
            trans = {"lines": len(lines), "error": str(e)[:200]}
    total = round(time.time() - t0, 1)

    ref = [(c["start"], c["end"], c["title"]) for c in db.query("SELECT start, end, title FROM clips WHERE job_id=? ORDER BY score DESC", (job_id,))]
    picked = []
    for c in clips:
        best = max(ref, key=lambda r: _iou((c["start"], c["end"]), r[:2]), default=None)
        picked.append({"start": c["start"], "end": c["end"], "score": c["score"], "tone": c.get("tone", ""),
                       "title": c.get("title", ""), "hook": c.get("hook", ""), "caption": c.get("caption", ""),
                       "reason": c.get("reason", ""),
                       "ref_overlap": round(_iou((c["start"], c["end"]), best[:2]), 2) if best else None,
                       "ref_title": best[2] if best else None})
    tasks = {}
    for s in stats:
        t = tasks.setdefault(s["task"].split("_")[0], {"calls": 0, "json_ok": 0, "first_try": 0, "seconds": 0.0, "errors": []})
        t["calls"] += 1
        t["json_ok"] += s["json_ok"]
        t["first_try"] += s["attempt"] == 1 and not s["errors"]
        t["seconds"] = round(t["seconds"] + s["seconds"], 1)
        t["errors"] += s["errors"]
    report = {"job": job_id, "llm": backend, "mode": mode, "candidates": len(cands), "seconds": total,
              "fallback": warn, "tasks": tasks, "translate": trans, "clips": picked,
              "ref_hits": sum(1 for p in picked if (p["ref_overlap"] or 0) >= 0.3), "ref_count": len(ref)}
    out = DATA / "eval"
    out.mkdir(exist_ok=True)
    (out / f"{job_id}__{backend}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job", action="append", required=True)
    ap.add_argument("--llm", action="append", choices=["claude", "agy"])
    ap.add_argument("--translate", help="also test subtitle translation into this language on the first clip")
    ap.add_argument("--mode", choices=["auto", "podcast", "gaming", "sports"], help="override the job's video type")
    a = ap.parse_args()
    for backend in a.llm or ["claude"]:
        for job_id in a.job:
            r = evaluate(job_id, backend, a.translate, a.mode)
            print(f"\n== {job_id} · {backend} · {r['mode']} · {r['candidates']} candidates · {r['seconds']}s")
            for name, t in r["tasks"].items():
                print(f"  {name:<9} calls {t['calls']}  json_ok {t['json_ok']}/{t['calls']}  first-try {t['first_try']}  {t['seconds']}s"
                      + (f"  errors: {'; '.join(t['errors'][:3])}" if t["errors"] else ""))
            print(f"  fallback: {r['fallback'] or 'none'}")
            print(f"  overlap with library clips: {r['ref_hits']}/{len(r['clips'])} picks (library has {r['ref_count']})")
            for c in r["clips"]:
                print(f"   {c['score']:>3} {c['tone']:<6} {c['start']:7.1f}-{c['end']:7.1f}  {c['title'][:60]}  | hook: {c['hook'][:40]}")
            if r["translate"]:
                print(f"  translate: {r['translate']}")


if __name__ == "__main__":
    main()
