import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import capture  # noqa: E402

T = "\t"
TREE = "\n".join([
    f"{T*4}29 pop up button Open Schools filter options, 1 selected",
    f"{T*5}32 text 3 results found for When is spring break?",
    f"{T*5}33 container",
    f"{T*6}34 container",
    f"{T*7}35 link Durham Public Schools",
    f"{T*7}40 container, Text: 2026-2027 District Calendars The calendars... Published: Jan 16, 2026 Updated: Aug 27, 2026",
    f"{T*6}41 container",
    f"{T*7}42 link Events",
    f"{T*7}44 link Durham Public Schools",
    f"{T*7}61 container",
    f"{T*8}62 link Board of Education Work Session",
    f"{T*8}64 text Jan 14, 2027 from 5:30 PM to 9:30 PM",
    f"{T*8}68 text Published: Jul 06, 2026",
    f"{T*6}79 container",
    f"{T*7}80 link Durham Public Schools",
    f"{T*7}85 container, Text: Events dpsnc.net/events Updated: Jun 25, 2024",
    f"{T*5}577 text This is the end of the search results",
])


def test_parse_dps_results():
    out = capture.parse_dps(TREE, "dpsnc.net/?q=When+is+spring+break%3F&secondary_organizations=25110")
    assert out["results_found"] == 3 and out["end_of_results"]
    assert out["filters"] == {"Schools": 1}
    assert out["url_filters"] == {"secondary_organizations": ["25110"]}
    page, event, page2 = out["results"]
    assert page["type"] == "Page" and page["text"].startswith("2026-2027 District Calendars")
    assert (page["published"], page["updated"]) == ("Jan 16, 2026", "Aug 27, 2026")
    assert event["type"] == "Events" and event["title"] == "Board of Education Work Session"
    assert event["event_date"].startswith("Jan 14, 2027") and event["published"] == "Jul 06, 2026"
    assert page2["text"] == "Events dpsnc.net/events" and page2["updated"] == "Jun 25, 2024"
