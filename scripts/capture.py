"""Save a manual search the project owner has open in Chrome.

    uv run scripts/capture.py <case id> <google|dps>

The owner runs the search by hand. This script only reads the results window that is
already on screen (through Orca computer use, in the background). It never types,
clicks or searches. It finds the window by its title, which must contain the question,
so other windows and tabs are never read.

Writes:
    captures/<system>/<id>.json       metadata, committed
    captures/<system>/raw/<id>.txt    accessibility text of the page (git-ignored)
    captures/<system>/<id>.png        screenshot (git-ignored)
"""

from __future__ import annotations

import json
import re
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from runners.common import load_cases  # noqa: E402
from scripts.redact import redact_tree  # noqa: E402

ORCA = os.environ.get("ORCA_CLI_COMMAND") or "/Applications/Orca.app/Contents/Resources/bin/orca"
APP = "com.google.Chrome"
SYSTEMS = {"google": "Google Search", "dps": "dpsnc.net site search"}


def orca(*args: str) -> dict:
    out = subprocess.run([ORCA, "computer", *args, "--json"], capture_output=True, text=True)
    try:
        data = json.loads(out.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"orca failed: {out.stderr.strip() or out.stdout.strip()}")
    if not data.get("ok"):
        raise SystemExit(f"orca error: {data.get('error')}")
    return data["result"]


def norm(s: str) -> str:
    return " ".join(s.lower().replace("’", "'").split())


TAB = re.compile(r"^\s*(\d+) tab \((?:selected, )?settable\) (.*?), Value: [01]$")


def switch_tab(windows: list[dict], matches) -> bool:
    """If the results page is a background tab, bring that tab to the front of its window.
    This only selects an already-loaded tab; nothing on the page is clicked."""
    for w in windows:
        tree = orca("get-app-state", "--app", APP, "--window-id", str(w["id"]),
                    "--query", "tab", "--no-screenshot")["snapshot"]["treeText"]
        for line in tree.splitlines():
            m = TAB.match(line)
            if m and matches(m[2]):
                orca("click", "--app", APP, "--window-id", str(w["id"]),
                     "--element-index", m[1], "--no-screenshot")
                return True
    return False


ADDRESS = re.compile(r"Address and search bar, Value: (\S+)")


def page_url(window_id: int) -> str:
    tree = orca("get-app-state", "--app", APP, "--window-id", str(window_id),
                "--query", "Address and search bar", "--no-screenshot")["snapshot"]["treeText"]
    m = ADDRESS.search(tree)
    return m[1].rstrip(",") if m else ""


def find_dps_window(prompt: str) -> tuple[dict, str]:
    """The DPS search opens in a pop-up over whatever DPS page you are on, so the window
    title doesn't name the question. Match on the ?q= value in the address bar instead.
    Only windows whose title says DURHAM are read."""
    q = norm(prompt)

    def is_match(url: str) -> bool:
        query = parse_qs(urlsplit("https://" + url.removeprefix("https://")).query).get("q", [""])[0]
        return "dpsnc.net" in url and norm(query) == q

    windows = orca("list-windows", "--app", APP)["windows"]
    hits = []
    for w in windows:
        if "durham" in (w.get("title") or "").lower():
            url = page_url(w["id"])
            if is_match(url):
                hits.append((w, url))
    if not hits:
        # All DPS tabs share one title, so bring each background DPS tab forward in turn
        # and read its address. This only selects already-loaded tabs.
        for w in windows:
            tree = orca("get-app-state", "--app", APP, "--window-id", str(w["id"]),
                        "--query", "tab", "--no-screenshot")["snapshot"]["treeText"]
            count = sum(1 for m in map(TAB.match, tree.splitlines()) if m and "durham" in m[2].lower())
            for pos in range(count):
                # Re-read each time (clicking can renumber tabs) and go by position, since
                # several DPS tabs can have the same title.
                tree = orca("get-app-state", "--app", APP, "--window-id", str(w["id"]),
                            "--query", "tab", "--no-screenshot")["snapshot"]["treeText"]
                durham = [m for m in map(TAB.match, tree.splitlines()) if m and "durham" in m[2].lower()]
                if pos >= len(durham) or "selected, " in durham[pos][0]:
                    continue
                orca("click", "--app", APP, "--window-id", str(w["id"]),
                     "--element-index", durham[pos][1], "--no-screenshot")
                url = page_url(w["id"])
                if is_match(url):
                    w = next(x for x in orca("list-windows", "--app", APP)["windows"] if x["id"] == w["id"])
                    return w, url
    if len(hits) != 1:
        raise SystemExit(
            f"Found {len(hits)} DPS windows searching for this question. Leave exactly one "
            "DPS search for it open in front of its window.")
    return hits[0]


def find_window(prompt: str, system: str) -> dict:
    windows = orca("list-windows", "--app", APP)["windows"]
    q = norm(prompt)

    def matches(title: str) -> bool:
        # Chrome shortens long titles with "…" in the middle: "When are … this year? - Google Search"
        t = norm(title.removesuffix(" - Google Search"))
        if "…" in t:
            head, _, tail = t.partition("…")
            return len(head) >= 15 and q.startswith(head) and q.endswith(tail)
        return len(t) >= 15 and (t in q or q in t)

    hits = [w for w in windows if matches(w.get("title") or "")]
    if system == "google":
        hits = [w for w in hits if (w.get("title") or "").endswith("Google Search")]
    if not hits and switch_tab(windows, matches):
        return find_window(prompt, system)
    if len(hits) != 1:
        raise SystemExit(
            f"Found {len(hits)} Chrome windows whose title contains the question. "
            "Leave exactly one results page for this question open in front of its window."
        )
    return hits[0]


LINE = re.compile(r"^\s*\d+ (?P<kind>[a-z ,()]+?)(?: (?P<text>.*))?$")


def _items(tree: str) -> list[tuple[str, str]]:
    out = []
    for raw in tree.splitlines():
        m = LINE.match(raw)
        if m:
            kind, text = m["kind"].strip(), (m["text"] or "").strip()
            if kind.startswith("container,") and text.startswith("Text:"):
                kind, text = "container", text[5:].strip()
            elif kind == "container," :
                kind = "container"
            out.append((kind, text))
    return out


UI_BUTTONS = ("related results", "photo", "show more", "show all", "thumbs up", "thumbs down",
              "share", "copy", "more options", "feedback", "listen", "dive deeper", "ver más")


def parse_google(tree: str) -> dict:
    """Pull the AI Overview and the ranked web results out of a Google results page.
    Works on English or other-language pages: results are found by shape (a link that
    contains an https address, followed by its title heading), not by heading text."""
    items = _items(tree)
    is_result = [k == "link" and "https://" in t and i + 1 < len(items) and items[i + 1][0] == "heading"
                 for i, (k, t) in enumerate(items)]
    first_result = next((i for i, r in enumerate(is_result) if r), len(items))

    overview = None
    ai = next((i for i, (k, t) in enumerate(items) if k == "heading" and t in ("AI Overview", "Vista creada con IA")), None)
    if ai is not None:
        # Google sometimes puts a web result above the overview, so end at the
        # first result after it.
        next_result = next((i for i in range(ai + 1, len(items)) if is_result[i]), len(items))
        stop = next((i for i in range(ai + 1, next_result)
                     if items[i][0] == "heading" and items[i][1] in ("People also ask", "Preguntas relacionadas")),
                    next_result)
        # Newer layout: the answer, then Google's follow-up offer ("If you need more
        # details, I can help you look up: ..."), then Copy/Share/feedback controls,
        # then a source panel ("3 sites") and the "Ask anything" box.
        def first(pred, start, end):
            return next((i for i in range(start, end) if pred(*items[i])), end)
        box = first(lambda k, t: t.startswith("entry area"), ai + 1, stop)
        controls = first(lambda k, t: (k == "button" and t == "Copy text")
                         or t.startswith("button Good response"), ai + 1, box)
        panel = first(lambda k, t: k == "button" and (t == "About this result"
                      or re.fullmatch(r"\d+ sites?", t) is not None), ai + 1, controls)
        answer_end = first(lambda k, t: k in ("container", "text") and t.startswith("If you")
                           and "I can" in t, ai + 1, panel)
        # Other trailing UI: a follow-up quiz (heading + "radio group" options), a map
        # widget, the "AI can make mistakes" footer, a "Web results" heading, and
        # follow-up offers ("If you want ...", "Let me know and I can ...").
        tail = first(lambda k, t: (k == "radio" and t.startswith("group "))
                     or (k == "button" and t == "Expand map")
                     or t.startswith("AI can make mistakes")
                     or (k == "heading" and t == "Web results")
                     or (k in ("container", "text") and t.startswith("Let me know and I can")),
                     ai + 1, answer_end)
        # "If you want ..." can be answer content ("If you want Pre-K at a Montessori
        # magnet, apply ..."), so cut there only when it is an offer or the last paragraph.
        for i in range(ai + 1, tail):
            k, t = items[i]
            if k in ("container", "text") and t.startswith(("If you want", "If you'd like")):
                rest = [t2 for k2, t2 in items[i + 1:tail] if t2 and k2 in ("text", "container")]
                if not rest or any(w in t.lower() for w in ("let me know", "tell me")):
                    tail = i
                    break
        if tail < answer_end and items[tail][0] == "radio":
            while tail > ai + 1 and items[tail - 1][0] in ("heading", "container"):
                tail -= 1
        answer_end = tail
        text = [t for k, t in items[ai + 1:answer_end] if t and (
            k in ("text", "container", "heading")
            or (k == "button" and not any(u in t.lower() for u in UI_BUTTONS)))]
        links = [t for k, t in items[ai + 1:answer_end] + items[panel:box] if k == "link" and t]
        overview = {"text": " ".join(text), "source_links": list(dict.fromkeys(links))}

    results = []
    for i, r in enumerate(is_result):
        if not r:
            continue
        title = items[i + 1][1]
        site_url = items[i + 2][1] if i + 2 < len(items) and items[i + 2][0] == "container" else ""
        site, _, crumb = site_url.partition("https://")
        snippet = next((t2 for k2, t2 in items[i + 3:i + 6] if k2 == "container" and t2 != site_url), "")
        results.append({"rank": len(results) + 1, "title": title, "site": site.strip(),
                        "display_url": "https://" + crumb.strip(), "snippet": snippet})
    spanish = any(t in ("Resultados web", "Preguntas relacionadas") for k, t in items if k == "heading")
    return {"page_language": "es" if spanish else "en", "ai_overview": overview, "web_results": results,
            "people_also_ask": any(k == "heading" and t in ("People also ask", "Preguntas relacionadas")
                                   for k, t in items)}


SOURCE_UI = re.compile(r"^(Terms|Privacy|Feedback|Directions to .*|Visit .* website|Learn more|Show all)$")
PREVIEW = re.compile(r"Link preview\. Site: (?P<site>.+?)\. Title: (?P<title>.+?)\.?$")


def _domain(display_url: str) -> str:
    """'https://www.dpsnc.net › page › x' -> 'www.dpsnc.net'"""
    return display_url.removeprefix("https://").split(" ", 1)[0].split("›", 1)[0].strip()


def site_domains(captures: list[dict]) -> dict[str, str]:
    """Site name -> base domain (dpsnc.net, not dsa.dpsnc.net), from the web results of every
    Google capture. Only names that always point to one base domain are kept."""
    seen: dict[str, set[str]] = {}
    for results in captures:
        for w in results.get("web_results") or []:
            d = ".".join(_domain(w.get("display_url") or "").split(".")[-2:])
            if w.get("site") and d:
                seen.setdefault(w["site"].strip().lower(), set()).add(d)
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def resolve_sources(results: dict, domains: dict[str, str]) -> None:
    """The accessibility tree gives the overview's source links as titles, not addresses.
    Match each to a web result on the same page (title or site name) or to a known site
    name, and say how. Sets ai_overview['sources']."""
    ov = results.get("ai_overview")
    if not ov:
        return
    def norm(t):
        return re.sub(r"\s*(\.\.\.|…)\s*$", "", t).strip().lower()
    web = results.get("web_results") or []
    out = []
    for label in ov.get("source_links") or []:
        if SOURCE_UI.match(label):
            continue
        rec = {"label": label, "site": None, "domain": None, "breadcrumb": None, "how": "unresolved"}
        pv = PREVIEW.search(label)
        if pv:
            rec["label"], rec["site"] = pv["title"], pv["site"]
        n = norm(rec["label"])
        cut = re.compile(r"(\.\.\.|…)\s*$")
        def same(w):
            t = norm(w["title"])
            return bool(n) and (t == n or (cut.search(rec["label"]) and t.startswith(n))
                                or (cut.search(w["title"]) and n.startswith(t)))
        hit = next((w for w in web if same(w)), None)
        if hit:
            rec.update(site=hit["site"], domain=_domain(hit["display_url"]), breadcrumb=hit["display_url"],
                       how="matched a web result on the page")
        else:
            site = rec["site"] or next((w["site"] for w in web if w["site"].strip().lower() == n), None) \
                or (rec["label"] if n in domains else None)
            if not site and re.fullmatch(r"(www\.)?[a-z0-9-]+(\.[a-z0-9-]+)+", n):
                rec.update(domain=n, how="label is a domain")
                out.append(rec)
                continue
            if not site:
                m = re.search(r" [-|–] ([^-|–]+)$", rec["label"])
                site = m[1].strip() if m and m[1].strip().lower() in domains else None
            if site and site.strip().lower() in domains:
                rec.update(site=site, domain=domains[site.strip().lower()], how="site name")
        out.append(rec)
    ov["sources"] = out


DATES = re.compile(r"(?:\s*Published:\s*(?P<pub>[A-Z][a-z]{2} \d{2}, \d{4})?)?(?:\s*Updated:\s*(?P<upd>[A-Z][a-z]{2} \d{2}, \d{4})?)?\s*$")
TYPES = ("Live feed", "Events", "News")


def parse_dps(tree: str, url: str = "") -> dict:
    """Pull the ranked results out of the dpsnc.net search pop-up. Each result is a
    container one level below the results list: an optional type link (Live feed, Events,
    News), the site it belongs to, helpful/not-helpful buttons, then either a text block
    ("<title> <snippet>... Published: ... Updated: ...") or an event (title, date, place)."""
    lines = tree.splitlines()
    found = next((i for i, l in enumerate(lines) if re.search(r"\d+ text \d+ results? found for ", l)), None)
    out = {"results_found": None, "filters": {}, "url_filters": {}, "results": [], "end_of_results": False}
    if url:
        qs = parse_qs(urlsplit("https://" + url.removeprefix("https://")).query)
        out["url_filters"] = {k: v for k, v in qs.items() if k != "q"}
    for l in lines:
        m = re.search(r"Open (\w+) filter options, (\d+) selected", l)
        if m:
            out["filters"][m[1]] = int(m[2])
    if found is None:
        return out
    out["results_found"] = int(re.search(r"(\d+) results? found", lines[found])[1])
    depth = None
    blocks: list[list[str]] = []
    for l in lines[found + 1:]:
        tabs = len(l) - len(l.lstrip("\t"))
        body = l.strip()
        if "This is the end of the search results" in body:
            out["end_of_results"] = True
            break
        if depth is None and re.match(r"\d+ container$", body) and tabs > 0:
            # the first container after the count wraps the list; its children are results
            depth = tabs + 1
            continue
        if depth is None:
            continue
        if tabs < depth:
            break
        if tabs == depth:
            blocks.append([])
        elif blocks:
            blocks[-1].append(body)
    for b in blocks:
        links = [re.sub(r"^\d+ link ", "", x) for x in b if re.match(r"\d+ link ", x)]
        if not links:
            continue
        kind = links[0] if links[0] in TYPES else "Page"
        site = links[1] if kind != "Page" and len(links) > 1 else links[0]
        r = {"rank": len(out["results"]) + 1, "type": kind, "site": site}
        text = next((re.sub(r"^\d+ container, Text: ", "", x) for x in b if re.match(r"\d+ container, Text: ", x)), "")
        if text:
            m = DATES.search(text)
            if m:
                r["published"], r["updated"] = m["pub"], m["upd"]
                text = text[:m.start()]
            r["text"] = text.strip()
        if kind == "Events":
            rest = links[2:]
            r["title"] = rest[0] if rest else ""
            r["event_date"] = next((re.sub(r"^\d+ text ", "", x) for x in b
                                    if re.match(r"\d+ text [A-Z][a-z]{2} \d{1,2}, \d{4}", x)), "")
            if not r.get("published"):
                r["published"] = next((re.sub(r"^\d+ text Published: ", "", x) for x in b
                                       if re.match(r"\d+ text Published: ", x)), None)
            # Some events come as one text block: "<title> Nov 19, 2026 from 6:30 PM to 9:30 PM <place>"
            m = re.match(r"(?P<title>.+?) (?P<date>[A-Z][a-z]{2} \d{1,2}, \d{4}(?: from [\d:]+ [AP]M to [\d:]+ [AP]M)?)",
                         r.get("text", ""))
            if not r["title"] and m:
                r["title"], r["event_date"] = m["title"], m["date"]
        out["results"].append(r)
    return out


def reparse() -> int:
    """Re-read every saved Google capture's page text with the current parser."""
    paths = sorted((ROOT / "captures" / "google").glob("*.json"))
    metas = [json.loads(p.read_text()) for p in paths]
    for meta, meta_path in zip(metas, paths):
        meta["results"] = parse_google((meta_path.parent / meta["page_text"]).read_text())
    domains = site_domains([m["results"] for m in metas])
    for meta, meta_path in zip(metas, paths):
        resolve_sources(meta["results"], domains)
        meta["results"] = redact_tree(meta["results"])
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
        print(meta["case_id"], meta["results"]["page_language"], len(meta["results"]["web_results"]), "results")
    for meta_path in sorted((ROOT / "captures" / "dps").glob("*.json")):
        meta = json.loads(meta_path.read_text())
        meta["results"] = redact_tree(parse_dps((meta_path.parent / meta["page_text"]).read_text(), meta.get("page_url", "")))
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
        print(meta["case_id"], "dps", len(meta["results"]["results"]), "results")
    return 0


def tick(case_id: str, system: str) -> None:
    """Mark the search done in captures/QUERIES.md (Google is the 3rd column, DPS the 4th)."""
    path = ROOT / "captures" / "QUERIES.md"
    lines = path.read_text().splitlines()
    for n, line in enumerate(lines):
        if line.startswith(f"| {case_id} |"):
            cells = line.split("|")
            cells[-3 if system == "google" else -2] = " [x] "
            lines[n] = "|".join(cells)
    path.write_text("\n".join(lines) + "\n")


def main() -> int:
    if sys.argv[1:] == ["reparse"]:
        return reparse()
    if len(sys.argv) != 3 or sys.argv[2] not in SYSTEMS:
        raise SystemExit(__doc__)
    case_id, system = sys.argv[1], sys.argv[2]
    case = next((c for c in load_cases() if c.id == case_id), None)
    if case is None:
        raise SystemExit(f"unknown case id: {case_id}")

    if system == "dps":
        win, url = find_dps_window(case.prompt)
    else:
        win, url = find_window(case.prompt, system), ""
    state = orca("get-app-state", "--app", APP, "--window-id", str(win["id"]))
    snap = state.get("snapshot") or {}

    out_dir = ROOT / "captures" / system
    (out_dir / "raw").mkdir(parents=True, exist_ok=True)
    (out_dir / "raw" / f"{case_id}.txt").write_text(snap.get("treeText") or "")
    shot = (state.get("screenshot") or {}).get("path")
    if shot:
        shutil.copy(shot, out_dir / f"{case_id}.png")

    meta = {
        "case_id": case_id,
        "system": SYSTEMS[system],
        "query": case.prompt,
        "captured_at": datetime.now(ZoneInfo("America/New_York")).isoformat(timespec="seconds"),
        "window_title": win.get("title"),
        "page_url": url or None,
        "browser": "Google Chrome, Incognito, signed out (per owner)",
        "screenshot": f"{case_id}.png" if shot else None,
        "page_text": f"raw/{case_id}.txt",
        "truncated": bool((snap.get("truncation") or {}).get("truncated")),
        "results": redact_tree(parse_google(snap.get("treeText") or "") if system == "google"
                               else parse_dps(snap.get("treeText") or "", url)),
    }
    if system == "google":
        others = [json.loads(p.read_text())["results"] for p in out_dir.glob("*.json") if p.stem != case_id]
        resolve_sources(meta["results"], site_domains(others + [meta["results"]]))
    (out_dir / f"{case_id}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    tick(case_id, system)
    print(f"saved {system} capture for {case_id}" + ("" if shot else " (no screenshot)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
