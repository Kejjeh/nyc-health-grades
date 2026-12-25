"""dohmh.summarize: one record per restaurant from a violation-per-row dataset.

The bugs these prevent: showing an N or Z as if it were a posted letter; showing an old
letter as current when the latest inspection closed the restaurant; a missing coordinate
(written as 0 by the city) placing a restaurant in the Atlantic.
"""
from itertools import permutations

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
    """Temple Court and Ledo Pizza (December 2026): the city put a C back to pending, but a later
    administrative visit, which carries no grade, hid that and the page showed an old A as settled."""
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


def test_the_order_the_city_sends_rows_in_does_not_change_the_record():
    """December 2026: 104 inspection types and 91 addresses changed between two refreshes with no new
    visit behind them, because Socrata returns tied rows in any order and the last (or first) one won."""
    day = "2026-10-01"
    rows = [insp(day, score="13"),
            insp(day, score=None, kind="Administrative Miscellaneous / Initial Inspection",
                 action="No violations were recorded at the time of this inspection."),
            insp(day, score=None, kind="Trans Fat / Initial Inspection")]
    who = [{**WHO[0], "building": "2548", "street": "STEINWAY ST"},
           {**WHO[0], "building": "25-48", "street": "STEINWAY STREET"},
           {**WHO[0], "building": "25-48", "street": "STEINWAY STREET", "phone": None}]
    records = [dohmh.summarize(list(w), list(r))["1"] for w in permutations(who) for r in permutations(rows)]
    assert all(r == records[0] for r in records)
    first = records[0]
    # The type is the visit the shown score came from; the address is the fullest spelling.
    assert (first["inspection_type"], first["score"]) == ("Cycle Inspection / Initial Inspection", 13)
    assert first["outcome"] == "violations"
    assert (first["building"], first["street"], first["phone"]) == ("25-48", "STEINWAY STREET", "2123661182")


def test_an_unscored_day_still_names_the_food_inspection():
    rows = [insp("2026-10-01", score=None, kind=k) for k in
            ("Trans Fat / Initial Inspection", "Pre-permit (Operational) / Initial Inspection",
             "Administrative Miscellaneous / Initial Inspection")]
    for r in permutations(rows):
        assert dohmh.summarize(WHO, list(r))["1"]["inspection_type"] == "Pre-permit (Operational) / Initial Inspection"


def test_two_letters_with_one_grade_date_give_the_later_visit():
    rows = [insp("2026-09-01", "A", "2026-10-01"), insp("2026-10-01", "B", "2026-10-01")]
    assert {dohmh.summarize(WHO, list(r))["1"]["grade"] for r in permutations(rows)} == {"B"}


def test_a_newer_identity_row_still_beats_a_fuller_old_one():
    who = [{**WHO[0], "last_inspected": "2025-01-01T00:00:00.000"},
           {**WHO[0], "dba": "NEW NAME", "phone": None}]
    assert {dohmh.summarize(list(w), [insp("2026-10-01")])["1"]["name"] for w in permutations(who)} == {"NEW NAME"}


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


def test_every_page_is_cut_from_one_fixed_order():
    """Ordered by restaurant and date only, two visits on one day could swap places between page
    requests: one is then dropped at the boundary and the other read twice."""
    s = Pages([[], []])
    dohmh.fetch(s)
    assert len(s.calls) == 2
    for call in s.calls:
        assert set(call["$group"].split(",")) <= set(call["$order"].split(","))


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
