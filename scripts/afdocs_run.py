"""Run AFDocs on the frozen answer-key source pages (PLAN.md section 6a).

    uv run python scripts/afdocs_run.py      -> data/diagnosis/afdocs/

Pinned: afdocs 0.24.0 (spec v0.6.0). Only the answer-key pages are checked (--urls, curated
sampling), never a crawl. Requests are spaced out. If the site answers with a bot challenge,
that is recorded as the finding; nothing tries to get past it.

Pages AFDocs can't assess (PDFs, Google Drive files, the City's map tool, other hosts) are
listed in not_assessed.json instead.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
GT = ROOT / "data" / "ground_truth"
OUT = ROOT / "data" / "diagnosis" / "afdocs"
AFDOCS = "afdocs@0.24.0"
SPEC = "v0.6.0"
CHECKS = [
    "bot-protection-interference", "auth-gate-detection", "rendering-strategy",
    "page-size-html", "page-size-transfer", "content-start-position", "single-fetch-completeness",
    "tabbed-content-serialization", "section-header-quality", "http-status-codes", "redirect-behavior",
]


def source_pages() -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    html, other = {}, {}
    for p in sorted(GT.glob("*.yaml")):
        s = yaml.safe_load(p.read_text())
        for src in s.get("sources") or []:
            u = src["url"]
            lower = u.lower()
            is_doc = ".pdf" in lower or "/documents/" in lower or "drive.google.com" in lower \
                or "files-backend" in lower
            bucket = html if ("dpsnc.net" in lower and not is_doc) else other
            bucket.setdefault(u, []).append(s["id"])
    return html, other


def main() -> int:
    html, other = source_pages()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "not_assessed.json").write_text(json.dumps(
        {u: {"questions": sorted(set(q)) if len(set(q)) < 6 else f"{len(set(q))} address questions",
             "why": ("PDF or document file" if ".pdf" in u.lower() or "/documents/" in u.lower()
                     or "files-backend" in u.lower() else
                     "Google Drive file" if "drive.google.com" in u else
                     "interactive map tool (City of Durham)" if "maps.durhamnc.gov" in u else "other host")}
         for u, q in other.items()}, indent=2) + "\n")
    urls = sorted(html)
    started = datetime.now(ZoneInfo("America/New_York")).isoformat(timespec="seconds")
    cmd = ["npx", "-y", AFDOCS, "check", urls[0], "--urls", ",".join(urls), "--checks", ",".join(CHECKS),
           "--format", "json", "--max-concurrency", "2", "--request-delay", "1000",
           "--network-context", "developer-machine", "--verbose"]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd="/tmp")
    try:
        report = json.loads(r.stdout)
    except json.JSONDecodeError:
        report = {"raw_stdout": r.stdout[-5000:]}
    (OUT / "report.json").write_text(json.dumps(
        {"afdocs": AFDOCS, "spec": SPEC, "run_at": started, "checks": CHECKS,
         "urls": {u: sorted(set(html[u])) for u in urls}, "exit_code": r.returncode,
         "stderr_tail": r.stderr[-3000:], "report": report}, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(urls)} pages checked, {len(other)} not assessed -> {OUT.relative_to(ROOT)} (exit {r.returncode})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
