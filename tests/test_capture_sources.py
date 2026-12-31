from scripts.capture import resolve_sources, site_domains


def _results():
    return {
        "ai_overview": {"text": "x", "source_links": [
            "2026-2027 District Calendars - Durham Public Schools",
            "KidsBooked",
            "Durham Public Schools",
            "DPS Board Members roster",
            "Terms",
            "Directions to George Watts Elementary School",
            "Home page. Link preview. Site: Durham Public Schools. Title: Home | Durham School of the Arts.",
        ]},
        "web_results": [
            {"rank": 1, "title": "2026-2027 District Calendars | DURHAM", "site": "Durham Public Schools",
             "display_url": "https://www.dpsnc.net › page › 2026-2027-district-cale..."},
            {"rank": 2, "title": "DPS 2026–27 Calendars", "site": "KidsBooked",
             "display_url": "https://kidsbooked.com › Blog"},
            {"rank": 3, "title": "Home | Durham School of the Arts", "site": "Durham Public Schools",
             "display_url": "https://dsa.dpsnc.net"},
        ],
    }


def test_resolve_sources():
    r = _results()
    resolve_sources(r, site_domains([r]))
    got = {s["label"]: (s["how"], s["domain"]) for s in r["ai_overview"]["sources"]}
    assert "Terms" not in got and not any(k.startswith("Directions") for k in got)
    assert got["2026-2027 District Calendars - Durham Public Schools"] == ("site name", "dpsnc.net")
    assert got["KidsBooked"] == ("site name", "kidsbooked.com")
    assert got["Durham Public Schools"] == ("site name", "dpsnc.net")
    assert got["DPS Board Members roster"] == ("unresolved", None)
    assert got["Home | Durham School of the Arts"] == ("matched a web result on the page", "dsa.dpsnc.net")


def test_short_label_does_not_prefix_match_a_longer_title():
    r = {"ai_overview": {"source_links": ["Durham Public Schools"]},
         "web_results": [{"title": "Durham Public Schools Calendar 2025- 2026", "site": "northcarolinaschools.us",
                          "display_url": "https://cdn.northcarolinaschools.us › printables"}]}
    resolve_sources(r, {"durham public schools": "dpsnc.net"})
    assert r["ai_overview"]["sources"][0]["domain"] == "dpsnc.net"
