"""dohmh.summarize: one record per restaurant from a violation-per-row dataset.

The bugs these prevent: showing an N or Z as if it were a posted letter; showing an old
letter as current when the latest inspection closed the restaurant; a missing coordinate
(written as 0 by the city) placing a restaurant in the Atlantic.
"""
from grades import dohmh

WHO = [{"camis": "1", "dba": "JOE'S PIZZA ", "boro": "Manhattan", "building": "7", "street": "CARMINE STREET",
        "zipcode": "10014", "phone": "2123661182", "cuisine_description": "Pizza", "latitude": "0",
        "longitude": "-73.0", "last_inspected": "2026-10-01T00:00:00.000"}]


def insp(date, grade=None, grade_date=None, action="Violations were cited in the following area(s).", score="10",
         camis="1", kind="Cycle Inspection / Initial Inspection"):
    return {"camis": camis, "inspection_date": date + "T00:00:00.000", "action": action, "score": score,
            "grade": grade, "grade_date": grade_date and grade_date + "T00:00:00.000", "inspection_type": kind}


def test_the_letter_is_the_latest_posted_one_and_pending_is_separate():
    rec = dohmh.summarize(WHO, [insp("2025-03-01", "A", "2025-03-01"), insp("2026-10-01", "Z", "2026-10-01", score="20")])["1"]
    assert (rec["grade"], rec["grade_date"], rec["pending"]) == ("A", "2025-03-01", True)
    assert rec["last_inspected"] == "2026-10-01" and rec["score"] == 20 and rec["inspections"] == 2
    assert dohmh.label(rec) == "Health grade A"


def test_n_and_z_are_never_a_letter():
    rec = dohmh.summarize(WHO, [insp("2026-10-01", "N"), insp("2026-11-01", "Z", "2026-11-01")])["1"]
    assert rec["grade"] is None and rec["pending"] is True
    assert dohmh.label(rec) == "Health grade pending"


def test_a_later_visit_with_no_grade_does_not_end_a_pending_grade():
    """Temple Court, African Pride and Ledo Pizza (December 2026): the city withdrew a C, but a later
    compliance or administrative visit, which never carries a grade, hid that the grade was pending."""
    kind = "Administrative Miscellaneous / Initial Inspection"
    waiting = [insp("2026-07-01", "Z", "2026-07-01", score="30"), insp("2026-09-10", score=None, kind=kind)]
    rec = dohmh.summarize(WHO, waiting)["1"]
    assert (rec["grade"], rec["pending"], rec["last_inspected"]) == (None, True, "2026-09-10")
    assert dohmh.label(rec) == "Health grade pending"
    older_letter = dohmh.summarize(WHO, [insp("2024-11-21", "A", "2024-11-21"), *waiting])["1"]
    assert (older_letter["grade"], older_letter["pending"]) == ("A", True)
    # A letter given after the Z does end it, whatever visits follow.
    decided = dohmh.summarize(WHO, [waiting[0], insp("2026-08-15", "B", "2026-08-15"), waiting[1]])["1"]
    assert (decided["grade"], decided["pending"]) == ("B", False)


def test_a_closure_on_the_latest_inspection_outranks_the_letter():
    rows = [insp("2025-01-01", "A", "2025-01-01"),
            insp("2026-11-02", action="Establishment Closed by DOHMH. Violations were cited in the following area(s) and those requiring immediate action were addressed.")]
    rec = dohmh.summarize(WHO, rows)["1"]
    assert rec["closed_on"] == "2026-11-02" and rec["outcome"] == "closed"
    assert dohmh.label(rec) == "Closed by the Health Dept 2026-11-02"
    reopened = dohmh.summarize(WHO, rows + [insp("2026-11-05", action="Establishment re-opened by DOHMH.", score=None)])["1"]
    assert reopened["closed_on"] is None and reopened["outcome"] == "reopened" and dohmh.label(reopened) == "Health grade A"


def test_identity_is_cleaned_and_unknowns_stay_null():
    rec = dohmh.summarize(WHO, [insp("2026-10-01", score=None)])["1"]
    assert rec["name"] == "JOE'S PIZZA" and rec["lat"] is None and rec["lng"] == -73.0
    assert rec["score"] is None and rec["grade"] is None and dohmh.label(rec) is None


def test_never_inspected_placeholder_rows_and_unknown_restaurants_are_left_out():
    assert dohmh.summarize(WHO, [insp("1900-01-01")]) == {}
    assert dohmh.summarize(WHO, [insp("2026-10-01", camis="2")]) == {}


class Pages:
    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def get(self, url, timeout, params):
        self.calls.append(params)
        page = self.pages[len(self.calls) - 1]

        class R:
            status_code = 200

            def raise_for_status(self):
                pass

            def json(self):
                return page
        return R()


def test_paging_reads_until_a_short_page(monkeypatch):
    monkeypatch.setattr(dohmh, "PAGE", 2)
    s = Pages([[1, 2], [3, 4], [5]])
    assert dohmh._paged(s, {"$select": "x"}) == [1, 2, 3, 4, 5]
    assert [c["$offset"] for c in s.calls] == [0, 2, 4]


class Busy:
    """Answers each status in turn, then rows."""
    def __init__(self, statuses):
        self.statuses, self.n = list(statuses), 0

    def get(self, url, timeout, params):
        self.n += 1
        code = self.statuses.pop(0) if self.statuses else 200

        class R:
            status_code = code

            def raise_for_status(self):
                if code >= 400:
                    raise RuntimeError(code)

            def json(self):
                return [{"camis": "1"}]
        return R()


def test_a_busy_portal_is_retried_and_a_bad_query_is_not():
    waits = []
    assert dohmh._paged(Busy([503, 429]), {}, sleep=waits.append) == [{"camis": "1"}]
    assert waits == [10, 30]
    import pytest
    with pytest.raises(RuntimeError):
        dohmh._paged(Busy([400]), {}, sleep=waits.append)
    with pytest.raises(RuntimeError):
        dohmh._paged(Busy([503] * 5), {}, sleep=lambda s: None)
