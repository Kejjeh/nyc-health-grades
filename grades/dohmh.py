"""The city's restaurant inspection results (DOHMH, NYC Open Data 43nn-pn8j). Free, no key.

Two grouped queries, so a violation-per-row dataset comes back one row per inspection:
who each restaurant is (`camis`, its stable ID) and what each inspection found.
`summarize` reduces them to one record per camis.

Letter grades: A, B and C are what a restaurant posts. Z and P mean a grade is pending
(the restaurant may post "Grade Pending"); N means not yet graded. Only A, B and C are
ever shown as a letter.
"""
from __future__ import annotations

import sys
import time
from datetime import date, timedelta

URL = "https://data.cityofnewyork.us/resource/43nn-pn8j.json"
DATASET = "https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j"
WINDOW_DAYS = 3 * 365      # a grade A restaurant can go a year or more between inspections
PAGE = 50000
LETTERS = ("A", "B", "C")
PENDING = ("Z", "P")
MIN_RESTAURANTS = 15000    # the city inspects ~27,000; far fewer means a broken answer, not a quiet city

_WHO = "camis,dba,boro,building,street,zipcode,phone,cuisine_description,latitude,longitude"
_INSPECTION = "camis,inspection_date,inspection_type,action,score,grade,grade_date"


def since(today: date | None = None) -> str:
    return ((today or date.today()) - timedelta(days=WINDOW_DAYS)).isoformat() + "T00:00:00"


RETRY_WAITS = (10, 30, 60, 120)   # seconds; Socrata answers 503 / 429 when busy


def _get(session, params: dict, sleep=time.sleep):
    """One page, retried while the portal is busy. Anything else fails at once."""
    for wait in (*RETRY_WAITS, None):
        r = session.get(URL, timeout=180, params=params)
        if r.status_code in (429, 500, 502, 503, 504) and wait is not None:
            print(f"DOHMH answered {r.status_code}; retrying in {wait}s", file=sys.stderr)
            sleep(wait)
            continue
        r.raise_for_status()
        return r.json()


def _paged(session, params: dict, sleep=time.sleep) -> list[dict]:
    """Every row of a grouped query, page by page. A page short of PAGE is the last one."""
    rows, offset = [], 0
    while True:
        page = _get(session, {**params, "$limit": PAGE, "$offset": offset}, sleep)
        if not isinstance(page, list):
            raise RuntimeError(f"DOHMH answered with {type(page).__name__}, not rows: {str(page)[:200]}")
        rows += page
        if len(page) < PAGE:
            return rows
        offset += PAGE


def fetch(session, today: date | None = None) -> tuple[list[dict], list[dict]]:
    """(identity rows, inspection rows) for every restaurant inspected in the window.

    Each query is ordered by every column it groups by. Socrata puts tied rows in any order, and a
    different one per request, so a tie on a page boundary could drop a row or return it twice.
    """
    where = f"inspection_date > '{since(today)}'"
    who = _paged(session, {"$select": _WHO + ",max(inspection_date) as last_inspected",
                           "$where": where, "$group": _WHO, "$order": _WHO})
    inspections = _paged(session, {"$select": _INSPECTION, "$where": where, "$group": _INSPECTION,
                                   "$order": _INSPECTION})
    return who, inspections


def _coord(v) -> float | None:
    """DOHMH writes a missing coordinate as 0, a point in the Atlantic. Treat it as missing."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return round(f, 5) if f else None


def _score(v) -> int | None:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def outcome(action: str | None) -> str | None:
    """The DOHMH action sentence, in a word."""
    a = (action or "").lower()
    if "re-closed" in a:
        return "re-closed"
    if "re-opened" in a:
        return "reopened"
    if "closed" in a:
        return "closed"
    if "no violations" in a:
        return "no violations"
    if "violations were cited" in a:
        return "violations"
    return None


# Two kinds of visit on one day (a cycle inspection and an administrative one) are two rows, and a
# restaurant whose address is spelled two ways is two identity rows. These keys choose between them
# by what the rows say, so the same city data always gives the same record.
_OUTCOMES = ("closed", "re-closed", "reopened", "violations", "no violations")
_FOOD_VISITS = ("Cycle Inspection", "Pre-permit", "Inter-Agency")


def _identity_key(rec: dict) -> tuple:
    """Latest seen, then the fullest record, then the longest spelling ("AVENUE" over "AVE")."""
    return (rec["seen"], sum(v not in (None, "") for v in rec.values()),
            len(rec["building"]) + len(rec["street"]), [str(v) for v in rec.values()])


def _type_key(row: dict) -> tuple:
    """The visit the shown score came from, then a food inspection over a side visit."""
    score, kind = _score(row.get("score")), row.get("inspection_type") or ""
    return (-1 if score is None else score, kind.startswith(_FOOD_VISITS), kind)


def summarize(who: list[dict], inspections: list[dict]) -> dict[str, dict]:
    """camis -> one record: who it is, its latest inspection, and its posted grade.

    `grade` is the letter on the most recent graded inspection (A/B/C only).
    `pending` is true when the latest inspection that carries a grade at all has a Z or P. Compliance,
    reopening and administrative visits often carry none, and do not settle a grade that is pending.
    `closed_on` is the date of the latest inspection when that inspection closed it.
    A restaurant with no inspection rows (inspected only before the window) is left out.
    """
    ident: dict[str, dict] = {}
    for r in who:
        camis = r.get("camis")
        if not camis:
            continue
        rec = {
            "camis": camis, "name": (r.get("dba") or "").strip(), "borough": r.get("boro") or None,
            "building": (r.get("building") or "").strip(), "street": (r.get("street") or "").strip(),
            "zip": (r.get("zipcode") or "").strip() or None, "phone": r.get("phone") or None,
            "cuisine": r.get("cuisine_description") or None,
            "lat": _coord(r.get("latitude")), "lng": _coord(r.get("longitude")),
            "seen": (r.get("last_inspected") or "")[:10],
        }
        old = ident.get(camis)
        if old is None or _identity_key(rec) > _identity_key(old):
            ident[camis] = rec

    by_camis: dict[str, list[dict]] = {}
    for r in inspections:
        if r.get("camis") and (r.get("inspection_date") or "")[:4] > "1900":
            by_camis.setdefault(r["camis"], []).append(r)

    out: dict[str, dict] = {}
    for camis, rows in by_camis.items():
        if camis not in ident:
            continue
        rows.sort(key=lambda r: (r["inspection_date"], r.get("grade_date") or ""))
        last_day = rows[-1]["inspection_date"][:10]
        latest = [r for r in rows if r["inspection_date"][:10] == last_day]
        graded = [r for r in rows if r.get("grade") in LETTERS and r.get("grade_date")]
        best = max(graded, key=lambda r: (r["grade_date"], r["inspection_date"], r["grade"])) if graded else None
        marked = [r for r in rows if r.get("grade") in LETTERS + PENDING]
        marked_day = marked[-1]["inspection_date"][:10] if marked else None
        closing = [outcome(r.get("action")) for r in latest]
        rec = dict(ident[camis])
        rec.pop("seen")
        rec.update({
            "last_inspected": last_day,
            "inspection_type": max(latest, key=_type_key).get("inspection_type") or None,
            "outcome": next((o for o in _OUTCOMES if o in closing), None),
            "score": max((s for s in (_score(r.get("score")) for r in latest) if s is not None), default=None),
            "grade": best["grade"] if best else None,
            "grade_date": best["grade_date"][:10] if best else None,
            "pending": any(r["grade"] in PENDING for r in marked if r["inspection_date"][:10] == marked_day),
            "closed_on": last_day if any(o in ("closed", "re-closed") for o in closing) else None,
            "inspections": len({r["inspection_date"][:10] for r in rows}),
        })
        out[camis] = rec
    return out


def label(rec: dict) -> str | None:
    """The badge the other sites show, or None when there is nothing to say yet."""
    if rec.get("closed_on"):
        return f"Closed by the Health Dept {rec['closed_on']}"
    if rec.get("grade"):
        return f"Health grade {rec['grade']}"
    if rec.get("pending"):
        return "Health grade pending"
    return None
