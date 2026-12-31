"""Remove personal contact details from captured and exported text.

Keeps office contacts that appear in the answer keys (data/ground_truth/*.yaml) and DPS's
main 919-560 exchange and toll-free numbers. Removes every other email address and phone number, such as
staff emails and school board members' own phones that AI answers sometimes repeat.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]*)*")
# A separator or parentheses after the area code, and not inside a URL-encoded path ("%202025-2028")
PHONE = re.compile(r"(?<![\w%])(?:\(\d{3}\) ?|\d{3}[-. ])\d{3}-\d{4}\b")
# DPS's main office exchange, and toll-free lines (hotlines, not people)
KEEP = re.compile(r"^\(?(?:919\)?[-. ]?560|8(?:00|88|77|66|55|44|33)\)?[-. ]?\d{3})-\d{4}$")


def _digits(p: str) -> str:
    return re.sub(r"\D", "", p)


def allowlist() -> tuple[set[str], set[str]]:
    text = json.dumps([yaml.safe_load(p.read_text()) for p in sorted((ROOT / "data" / "ground_truth").glob("*.yaml"))])
    return {e.rstrip(".").lower() for e in EMAIL.findall(text)}, {_digits(p) for p in PHONE.findall(text)}


_EMAILS, _PHONES = allowlist()

# Staff names (teachers, assistants, site managers) and similar details from staff-directory snippets.
# Kept in a git-ignored file, because a public list of them would publish them.
_NAMES_FILE = ROOT / "data" / "private" / "redact_names.txt"
NAMES = [l.strip() for l in _NAMES_FILE.read_text().splitlines()
         if l.strip() and not l.startswith("#")] if _NAMES_FILE.exists() else []


def _email(m: re.Match) -> str:
    core = m[0].rstrip(".")
    return m[0] if core.lower() in _EMAILS else "[email address removed]" + m[0][len(core):]


def redact(text: str) -> str:
    for n in NAMES:
        text = re.sub(re.escape(n), "[name removed]" if n[:1].isalpha() else "[address removed]", text, flags=re.I)
    text = EMAIL.sub(_email, text)
    return PHONE.sub(lambda m: m[0] if KEEP.search(m[0]) or _digits(m[0]) in _PHONES
                     else "[phone number removed]", text)


def redact_tree(obj):
    """Redact every string in a JSON-like structure."""
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, list):
        return [redact_tree(x) for x in obj]
    if isinstance(obj, dict):
        return {k: redact_tree(v) for k, v in obj.items()}
    return obj


def leaks(text: str) -> list[str]:
    """Contact details that redact() would remove."""
    return [n for n in NAMES if n.lower() in text.lower()] + [e for e in EMAIL.findall(text) if e.rstrip(".").lower() not in _EMAILS] + [
        p for p in PHONE.findall(text) if not (KEEP.search(p) or _digits(p) in _PHONES)]
