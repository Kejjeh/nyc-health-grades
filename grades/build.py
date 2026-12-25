"""Matched records -> the two published files.

docs/grades.json      the family index every site's family.js merges in (site key "grade"):
                      {site: {name, url}, places: {place_id: {label, grade}}}. Kept small:
                      every page of every site loads it.
docs/data/places.json this site's own rows, one per matched place_id, packed by column (`pack`).
                      nyc-food reads it too (hub/sources.py `unpack_columns`).
"""
from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime, timezone

from . import dohmh, paths
from .jsonio import read_json, write_json


def write_rows(path, data: dict, rows_key: str) -> None:
    """Compact JSON, one member of `rows_key` per line: small to load, readable in a diff."""
    def dump(v):
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    rows_ = data[rows_key]
    head = ",\n".join(f"{dump(k)}:{dump(v)}" for k, v in sorted(data.items()) if k != rows_key)
    if isinstance(rows_, dict):
        body = "{\n" + ",\n".join(f"{dump(k)}:{dump(v)}" for k, v in sorted(rows_.items())) + "\n}"
    else:
        body = "[\n" + ",\n".join(dump(r) for r in rows_) + "\n]"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("{" + head + ",\n" + dump(rows_key) + ":" + body + "}\n", encoding="utf-8")
    os.replace(tmp, path)

# What a card, a filter or nyc-food reads. How each place was matched is in the match report.
PAGE_FIELDS = ("place_id", "name", "address", "borough", "zip", "cuisine", "grade", "grade_date", "pending",
               "closed_on", "last_inspected", "inspection_type", "score")
# Fields with few distinct values: stored once each, most used first, with an index per row.
REPEATED = {"borough", "zip", "cuisine", "grade", "grade_date", "pending", "closed_on", "last_inspected",
            "inspection_type", "score"}


def pack(rows_: list[dict]) -> dict:
    """Rows -> one column per field, sorted by name: `[value per row]`, or for a REPEATED field
    `{"values": [...], "at": [index per row]}`. Like values side by side compress to about half
    the size of a list of rows. `unpack` in docs/app.js reads it."""
    rows_ = sorted(rows_, key=lambda r: (r["name"], r["place_id"]))
    out = {}
    for f in PAGE_FIELDS:
        col = [r[f] for r in rows_]
        if f in REPEATED:
            values = [v for v, _ in sorted(Counter(col).items(), key=lambda vn: (-vn[1], str(vn[0])))]
            at = {v: i for i, v in enumerate(values)}
            col = {"values": values, "at": [at[v] for v in col]}
        out[f] = col
    return out


SITE = {"name": "NYC health grades", "url": "https://kejjeh.github.io/nyc-health-grades/#place={place_id}"}
MAX_SHRINK = 0.20


def rows(found: dict[str, dict]) -> list[dict]:
    out = []
    for pid, v in found.items():
        r = v["record"]
        out.append({
            "place_id": pid, "camis": r["camis"], "name": r["name"], "borough": r["borough"],
            "address": " ".join(x for x in (r["building"], r["street"].title()) if x) or None, "zip": r["zip"],
            "cuisine": r["cuisine"], "grade": r["grade"], "grade_date": r["grade_date"], "pending": r["pending"],
            "closed_on": r["closed_on"], "last_inspected": r["last_inspected"], "inspection_type": r["inspection_type"],
            "outcome": r["outcome"], "score": r["score"], "inspections": r["inspections"],
            "label": dohmh.label(r), "how": v["how"], "sites": v["sites"],
        })
    return sorted(out, key=lambda x: x["place_id"])


def index(rows_: list[dict], generated_at: str) -> dict:
    return {
        "_doc": "place_id -> the city's health inspection grade. Merged into every family site by docs/family.js "
                "(site key 'grade'). Built by `python -m grades build` from NYC Open Data 43nn-pn8j. Do not hand-edit.",
        "generated_at": generated_at, "source": dohmh.DATASET, "site": SITE,
        "places": {r["place_id"]: {"label": r["label"], "grade": r["grade"]} for r in rows_ if r["label"]},
    }


def check_shrink(new_count: int, old: dict | None, allow: bool = False) -> None:
    """Refuse to publish far fewer grades than last time: that is an upstream outage, not news."""
    if not old or allow:
        return
    before = len(old.get("places", {}))
    if before and new_count < before * (1 - MAX_SHRINK):
        raise SystemExit(f"refusing to publish: {new_count} graded places, down from {before} "
                         f"(over {MAX_SHRINK:.0%}). Re-run later, or pass --allow-shrink after checking why.")


def write(found: dict[str, dict], report: dict, *, allow_shrink: bool = False, now: datetime | None = None) -> dict:
    generated_at = (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat()
    rs = rows(found)
    idx = index(rs, generated_at)
    check_shrink(len(idx["places"]), read_json(paths.GRADES, default={}) if paths.GRADES.exists() else None, allow_shrink)
    meta = {
        "generated_at": generated_at, "source": dohmh.DATASET, "window_days": dohmh.WINDOW_DAYS,
        "matched": len(rs), "with_badge": len(idx["places"]),
        "grades": dict(sorted(Counter(r["grade"] or "none" for r in rs).items())),
        "pending": sum(r["pending"] for r in rs), "closed_by_dohmh": sum(bool(r["closed_on"]) for r in rs),
        "by_site": dict(sorted(Counter(s for r in rs for s in r["sites"]).items())),
    }
    write_rows(paths.GRADES, idx, "places")
    write_rows(paths.PLACES, {"meta": meta, "places": pack(rs)}, "places")
    # Per place: what a look at a wrong match or grade needs and no page reads.
    matched_to = {r["place_id"]: f"{r['camis']} {r['how']} {'+'.join(r['sites'])}; {r['inspections']} inspections, "
                                 f"last outcome {r['outcome']}" for r in rs}
    write_json(paths.REPORT, {**report, "generated_at": generated_at, "matched_to": matched_to})
    return {**meta, "match": {k: v for k, v in report.items() if k not in ("sources_disagree", "one_record_two_place_ids")},
            "sources_disagree": len(report["sources_disagree"]), "one_record_two_place_ids": len(report["one_record_two_place_ids"])}
