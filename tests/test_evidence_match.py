import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from evidence import g_match  # noqa: E402


def w(display, title=""):
    return {"display_url": display, "title": title}


def test_short_slug_and_cut_off_part():
    assert g_match(w("https://www.dpsnc.net › page › faqs"), "https://www.dpsnc.net/page/faqs")
    assert g_match(w("https://dsa.dpsnc.net › durhamschoolofthearts › page › a..."),
                   "https://dsa.dpsnc.net/o/durhamschoolofthearts/page/about-us/")


def test_school_copy_without_site_segment():
    assert g_match(w("https://www.dpsnc.net › page › bell-schedule"),
                   "https://www.dpsnc.net/o/durhamschooloftechnology/page/bell-schedule/")


def test_no_false_prefix_or_other_host():
    assert not g_match(w("https://d16k74nzx9emoe.cloudfront.net › 2026-2..."),
                       "https://www.dpsnc.net/page/2026-2027-district-calendars")
    assert not g_match(w("https://www.dpsnc.net › northern › page › bell-schedule"),
                       "https://www.dpsnc.net/page/bell-schedule/")


def test_address_cut_before_last_part_needs_title():
    key = "https://www.dpsnc.net/o/lyonsfarmelementary/staff"
    assert g_match(w("https://www.dpsnc.net › lyonsfarmelemen...", "Lyons Farm Elementary School Staff"), key)
    assert not g_match(w("https://www.dpsnc.net › lyonsfarmelemen...", "Lyons Farm Elementary School"), key)
