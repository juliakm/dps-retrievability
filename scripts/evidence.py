"""Collect the evidence for the diagnosis (PLAN.md section 6), one record per question.

    uv run python scripts/evidence.py     -> data/diagnosis/evidence.json

For each question: final scores per system, whether each AI run's web search returned the
answer-key page (result_urls) and whether it cited it, the domains it cited, where the key
page ranked in Google's web results and in DPS site search, and older-year pages that ranked
above it. No answer text is copied; only URLs, ranks, scores and the scorers' short notes.

Page matching for Google and DPS search is by the key URL's last path segment (Google shows a
cut-off breadcrumb; DPS shows the page title), so it is marked "match": "slug" and is a lead
to confirm, not proof.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scoring.sheet import RUNS, clean_url  # noqa: E402

GT = ROOT / "data" / "ground_truth"
OUT = ROOT / "data" / "diagnosis" / "evidence.json"
# Pages whose title doesn't follow their address (checked by eye in the captures).
TITLE_FOR_SLUG = {"enrollment-sm": "Enrollment"}
YEAR = re.compile(r"20(\d\d)-?(?:20)?(\d\d)")


def norm_url(u: str) -> str:
    """DPS serves each district page on every school subdomain too
    (neal.dpsnc.net/o/dps/page/x = www.dpsnc.net/page/x), so fold those together."""
    p = urlsplit(clean_url(u))
    path = p.path.rstrip("/").lower()
    host = p.netloc.lower().removeprefix("www.")
    if host.endswith("dpsnc.net") and path.startswith("/o/dps/"):
        host, path = "dpsnc.net", path.removeprefix("/o/dps")
    return host + path


def dps_copies(urls: list[str]) -> dict[str, list[str]]:
    """District pages that showed up under more than one address."""
    seen: dict[str, set[str]] = {}
    for u in urls:
        p = urlsplit(u)
        if p.netloc.endswith("dpsnc.net"):
            seen.setdefault(norm_url(u), set()).add(p.netloc.lower())
    return {k: sorted(v) for k, v in seen.items() if len(v) > 1}


def slug(u: str) -> str:
    return urlsplit(u).path.rstrip("/").rsplit("/", 1)[-1].lower()


def g_match(w: dict, key_url: str) -> bool:
    """Does a Google result's shortened address ("https://host › a › b...") point at key_url?
    Google drops the /o/ of school-site copies and cuts long parts with "...". Every shown part
    must match the key's path; a cut-off part only has to be a prefix. If Google cut the address
    before the key's last part, the result title must contain that last part's words."""
    shown = [p.strip() for p in w.get("display_url", "").split("›")]
    if not shown or not shown[0]:
        return False
    host = re.sub(r"^https?://(www\.)?", "", shown[0]).lower()
    k = urlsplit(key_url)
    if host != k.netloc.lower().removeprefix("www."):
        return False
    path = [x.lower() for x in k.path.strip("/").split("/") if x]
    # Google shows /o/<site>/page/x either as "<site> › page › x" or as "page › x".
    variants = [[x for x in path if x != "o"]]
    if len(path) > 2 and path[0] == "o":
        variants.append(path[2:])
    parts = [x.lower() for x in shown[1:] if x]
    return any(_parts_match(parts, kp, w) for kp in variants)


def _parts_match(parts: list[str], kparts: list[str], w: dict) -> bool:
    if not parts or len(parts) > len(kparts):
        return False
    for i, p in enumerate(parts):
        cut = re.search(r"(\.\.\.|…)$", p)
        p = re.sub(r"(\.\.\.|…)$", "", p)
        if not (kparts[i].startswith(p) if cut and i == len(parts) - 1 else kparts[i] == p):
            return False
    if len(parts) < len(kparts):
        title = words(w.get("title", ""))
        return all(t in title for t in words(kparts[-1].replace("-", " ")).split())
    return True


def words(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def base(host: str) -> str:
    return ".".join(host.split(".")[-2:])


def school_years(text: str) -> set[str]:
    return {f"20{a}-{b}" for a, b in YEAR.findall(text) if int(b) == int(a) + 1}


def main() -> int:
    specs = {p.stem: yaml.safe_load(p.read_text()) for p in sorted(GT.glob("*.yaml"))}
    scores = defaultdict(lambda: defaultdict(list))
    for r in json.loads((ROOT / "scoring" / "scores.json").read_text())["scores"]:
        scores[r["case_id"]][r["system"]].append(
            {"repeat": r["repeat"], **{k: r[k] for k in ("Correctness", "Response type", "Freshness",
                                                          "Disqualifying error present?")},
             "note": r.get("correction") or r.get("owner_note") or r.get("claude_note") or ""})
    out = {}
    for cid, s in specs.items():
        keys = [x["url"] for x in s.get("sources") or []]
        key_norm = {norm_url(u) for u in keys}
        key_slugs = {slug(u) for u in keys if slug(u)}
        this_year = (s.get("context") or {}).get("this_school_year")
        rec = {"question": s["prompt"], "category": cid.split("-")[0], "key_sources": keys,
               "unverifiable": s.get("frozen_from") == "unverifiable", "scores": scores[cid], "ai": {}}

        for system, folder in RUNS.items():
            runs = []
            for p in sorted(folder.glob(f"{cid}__r*.json")):
                d = json.loads(p.read_text())
                sm = d.get("summary") or {}
                seen = [norm_url(u) for u in sm.get("result_urls") or []]
                cited = [norm_url(u) for u in sm.get("cited_urls") or []]
                runs.append({
                    "repeat": d["repeat"],
                    "searches": sm.get("search_queries") or [],
                    "search_returned_key_page": bool(key_norm & set(seen)),
                    "cited_key_page": bool(key_norm & set(cited)),
                    "cited_domains": sorted({base(c.split("/")[0]) for c in cited}),
                    "cited_other_year_pages": sorted({c for c in cited
                                                      if this_year and school_years(c) - {this_year}}),
                    "error": d.get("error"),
                    "dps_page_copies_in_results": dps_copies(sm.get("result_urls") or []),
                })
            rec["ai"][system] = runs

        g_path = ROOT / "captures" / "google" / f"{cid}.json"
        if g_path.exists():
            g = json.loads(g_path.read_text())["results"]
            web = g.get("web_results") or []
            key_rank = next((w["rank"] for w in web if any(g_match(w, k) for k in keys)), None)
            ov = g.get("ai_overview") or {}
            rec["google"] = {
                "overview_shown": bool(ov),
                "overview_source_domains": dict(Counter(base(x["domain"]) if x.get("domain") else "unresolved"
                                                        for x in ov.get("sources") or [])),
                "key_page_rank": key_rank, "match": "slug",
                "top5": [f"{w['rank']}. {w['title']} ({w['display_url'].removeprefix('https://')})" for w in web[:5]],
                "non_dps_in_top5": [w["rank"] for w in web[:5] if "dpsnc.net" not in w["display_url"]],
                "other_year_above_key": [w["rank"] for w in web[:(key_rank or 6) - 1]
                                         if this_year and school_years(w["title"] + w["display_url"]) - {this_year}],
            }

        d_path = ROOT / "captures" / "dps" / f"{cid}.json"
        if d_path.exists():
            d = json.loads(d_path.read_text())["results"]
            res = d.get("results") or []
            def d_title(r):
                return words(r.get("title") or r.get("text") or "")
            titles = {words(TITLE_FOR_SLUG.get(k, k.replace("-", " "))) for k in key_slugs}
            key_rank = next((r["rank"] for r in res
                             if any(t and (d_title(r) == t or d_title(r).startswith(t + " ")) for t in titles)), None)
            rec["dps_search"] = {
                "results_found": d.get("results_found"), "default_filters": d.get("url_filters"),
                "key_page_rank": key_rank, "match": "slug",
                "top5": [f"{r['rank']}. [{r['type']}] {(r.get('title') or r.get('text') or '')[:70]}" for r in res[:5]],
                "types_top10": dict(Counter(r["type"] for r in res[:10])),
                "other_year_above_key": [r["rank"] for r in res[:(key_rank or 11) - 1]
                                         if this_year and school_years(r.get("title") or r.get("text") or "") - {this_year}],
            }
        out[cid] = rec
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(out)} questions -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
