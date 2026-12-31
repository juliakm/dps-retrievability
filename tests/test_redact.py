import scripts.redact as r
from scripts.redact import leaks, redact


def test_removes_staff_email_and_personal_phone():
    t = "Email Jane_Doe@dpsnc.net or call 919-555-0142."
    out = redact(t)
    assert "Jane_Doe" not in out and "555-0142" not in out
    assert leaks(out) == []


def test_keeps_office_contacts():
    t = "Call (919) 560-2059 or email Multilingual.ResourceCenter@dpsnc.net."
    assert redact(t) == t


def test_removes_cut_off_email():
    assert "cacciabaudo" not in redact("Assistant · marelle_cacciabaudo@dpsnc. Read more")


def test_removes_other_area_codes_keeps_toll_free():
    out = redact("Chair: 984-340-0176. Hotline: 1-800-555-0199.")
    assert "340-0176" not in out and "800-555-0199" in out


def test_leaves_years_in_urls_alone():
    t = "files/Calendars%202026-2027%20and%202027-2028.pdf"
    assert redact(t) == t


def test_removes_listed_names(monkeypatch):
    monkeypatch.setattr(r, "NAMES", ["Pat Example", "12 Sample Rd"])
    out = r.redact("Pat Example. Teacher. 12 Sample Rd.")
    assert out == "[name removed]. Teacher. [address removed]."
    assert r.leaks(out) == []
