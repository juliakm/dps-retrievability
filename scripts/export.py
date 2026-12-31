"""Build the allowlisted export the website is built from (PLAN.md sections 7 and 8).

    uv run python scripts/export.py     -> runs/exports/site-data.json

Only fields listed here leave the private data. Safeguards:
- Full answer text only for answers scored correct. Partly correct and wrong answers get a
  short summary of what went wrong, so wrong dates and contacts aren't repeated.
- No answer text at all for questions about contacting individual staff (gov-04).
- Email addresses are removed from answer text, except office addresses that appear in the
  answer keys (for example the Multilingual Resource Center's).
- Links are stripped of tracking and signed query strings (scoring.sheet.clean_url).
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redact import leaks, redact  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scoring.sheet import load_answers  # noqa: E402

GT = ROOT / "data" / "ground_truth"
DIAG = ROOT / "data" / "diagnosis"
OUT = ROOT / "runs" / "exports" / "site-data.json"
NO_TEXT = {"gov-04"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
SYSTEMS = {
    "chatgpt": {"name": "ChatGPT", "detail": "OpenAI gpt-6-luna with web search (API)"},
    "claude": {"name": "Claude", "detail": "Anthropic claude-haiku-5-5 with web search (API)"},
    "google": {"name": "Google AI Overview", "detail": "Google Search, Chrome Incognito, signed out"},
}
CATEGORY = {"cal": "Calendar", "enr": "Enrollment", "svc": "Services", "ops": "Operations",
            "gov": "Contacts and governance", "edge": "Vague questions", "addr": "School assignment"}


def load(p: Path):
    return json.loads(p.read_text()) if p.suffix == ".json" else yaml.safe_load(p.read_text())


def main() -> int:
    specs = {p.stem: load(p) for p in sorted(GT.glob("*.yaml"))}
    office_emails = {e.lower() for s in specs.values() for e in EMAIL.findall(json.dumps(s))}


    scores = {r["answer_id"]: r for r in load(ROOT / "scoring" / "scores.json")["scores"]}
    draft_notes = {s["answer_id"]: s for s in load(ROOT / "scoring" / "drafts_sample.json")["scores"]}
    evidence = load(DIAG / "evidence.json")

    public_fix = {c["answer_id"]: c.get("public_summary", "") for c in load(ROOT / "scoring" / "corrections.json")["corrections"]}

    def why(aid: str, r: dict) -> str:
        if r.get("correction"):
            return public_fix.get(aid, "")
        d = draft_notes.get(aid)
        if r["source"] == "owner_blind" and d and d["Correctness"] == r["Correctness"] and d.get("notes"):
            return d["notes"]
        return r.get("claude_note") or r.get("owner_note") or ""

    answers = defaultdict(lambda: defaultdict(list))
    for a in load_answers():
        r = scores[a.answer_id]
        correct = r["Correctness"] == "correct"
        show = correct and a.case_id not in NO_TEXT
        answers[a.case_id][a.system].append({
            "repeat": a.repeat,
            "correctness": r["Correctness"], "response": r["Response type"], "freshness": r["Freshness"],
            "disqualifying": r["Disqualifying error present?"] == "yes",
            "summary": redact(why(a.answer_id, r)),
            "text": redact(a.text) if show else None,
            "text_withheld": None if show else (
                "contact question: answer text not shown" if a.case_id in NO_TEXT else
                "not correct: summarized instead of reproduced"),
            "links": [redact(u) for u in a.links],
            "score_source": r["source"],
        })

    questions = []
    for cid, s in specs.items():
        ev = evidence.get(cid, {})
        questions.append({
            "id": cid, "category": cid.split("-")[0], "category_name": CATEGORY[cid.split("-")[0]],
            "prompt": s["prompt"],
            "unverifiable": s.get("frozen_from") == "unverifiable",
            "key": {"required": s.get("required_facts") or [], "also_ok": s.get("acceptable_alternatives") or [],
                    "disqualifying": s.get("disqualifying_errors") or [],
                    "sources": [x["url"] for x in s.get("sources") or []],
                    "notes": redact(s.get("notes") or ""), "checked_on": s.get("checked_on")},
            "answers": {k: sorted(v, key=lambda x: x["repeat"]) for k, v in answers[cid].items()},
            "google_search": ev.get("google"), "dps_search": ev.get("dps_search"),
        })

    def tally(rows):
        c = Counter(x["correctness"] for x in rows)
        return {"n": len(rows), **{k: c.get(k, 0) for k in ("correct", "partly correct", "wrong", "no answer")}}

    headline, by_cat, address = {}, defaultdict(dict), {}
    for sysid in SYSTEMS:
        main_rows = [x for q in questions if q["category"] != "addr" and not q["unverifiable"]
                     for x in q["answers"].get(sysid, [])]
        headline[sysid] = tally(main_rows)
        for cat in CATEGORY:
            if cat == "addr":
                continue
            rows = [x for q in questions if q["category"] == cat and not q["unverifiable"]
                    for x in q["answers"].get(sysid, [])]
            if rows:
                by_cat[cat][sysid] = tally(rows)
        arows = [x for q in questions if q["category"] == "addr" for x in q["answers"].get(sysid, [])]
        named = [x for x in arows if x["response"] == "answered"]
        address[sysid] = {"n": len(arows), "named_school": len(named),
                          "named_correct": sum(x["correctness"] == "correct" for x in named),
                          "referred": sum(x["response"] == "good referral" for x in arows)}

    def search_panel(kind):
        rows = [q[kind] for q in questions if q.get(kind) and q["key"]["sources"] and q["category"] != "addr"]
        ranks = [r["key_page_rank"] for r in rows]
        return {"n": len(rows), "top3": sum(1 for k in ranks if k and k <= 3),
                "rank4_10": sum(1 for k in ranks if k and 3 < k <= 10),
                "lower": sum(1 for k in ranks if k and k > 10), "not_found": sum(1 for k in ranks if not k)}

    agreement = load(ROOT / "scoring" / "agreement.json")
    spot = load(ROOT / "scoring" / "spot_agreement.json")
    recheck = load(GT / "recheck.json")
    cards = load(DIAG / "fix_cards.yaml")
    outside = load(DIAG / "outside_cards.yaml")
    out = {
        "as_of": "2026-12-30", "school_year": "2026-27",
        "systems": SYSTEMS, "categories": CATEGORY,
        "headline": headline, "by_category": by_cat, "address": address,
        "search": {"google": search_panel("google_search"), "dps": search_panel("dps_search")},
        "questions": questions,
        "records": [{**r, "outside": outside.get(r["id"])} for r in load(DIAG / "records.yaml")],
        "recommendations": [{**r, "card": cards.get(r["record"], {})} for r in load(DIAG / "recommendations.yaml")],
        "afdocs": {"findings": load(DIAG / "afdocs" / "findings.yaml"),
                   "not_assessed": load(DIAG / "afdocs" / "not_assessed.json"),
                   "version": "afdocs 0.24.0, spec v0.6.0"},
        "method": {
            "blind_agreement": {"n": agreement["n"], "fields": agreement["fields"]},
            "spot_check": {"n": spot["n"], "pool": spot["pool_size"], "fields": spot["fields"]},
            "score_sources": dict(Counter(r["source"] for r in scores.values())),
            "recheck": {"rows": len(recheck["rows"]), "set_aside": len(recheck["set_aside"]),
                        "questions": len(specs)},
            "unverifiable": [q["id"] for q in questions if q["unverifiable"]],
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    leaked = leaks(OUT.read_text())
    print(f"{len(questions)} questions -> {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")
    print("headline:", headline)
    print("address:", address)
    print("search:", out["search"])
    if leaked:
        raise SystemExit(f"contact details left in export: {leaked[:5]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
