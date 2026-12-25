"""build: the family index stays small and in links.json's shape, and an outage can't empty it."""
import json
import shutil
import subprocess

import pytest

from grades import build, paths


def found(n, grade="A"):
    r = {"camis": "1", "name": "X", "borough": "Queens", "building": "1", "street": "MAIN ST", "zip": "11101",
         "cuisine": None, "grade": grade, "grade_date": "2026-01-01", "pending": False, "closed_on": None,
         "last_inspected": "2026-01-01", "inspection_type": None, "outcome": None, "score": 5, "inspections": 1}
    return {f"ChIJplace{i:06d}": {"record": dict(r, camis=str(i)), "how": "phone", "sites": ["eats"]} for i in range(n)}


def test_index_shape_matches_what_family_js_merges():
    idx = build.index(build.rows(found(2) | {"ChIJnogradeyet": {"record": dict(found(1)["ChIJplace000000"]["record"], grade=None),
                                                                 "how": "phone", "sites": ["eats"]}}), "t")
    assert idx["site"]["url"].endswith("#place={place_id}")
    assert idx["places"]["ChIJplace000000"] == {"label": "Health grade A", "grade": "A"}
    assert "ChIJnogradeyet" not in idx["places"]


def test_publishing_far_fewer_grades_is_refused(tmp_path, monkeypatch):
    for name in ("GRADES", "PLACES", "REPORT"):
        monkeypatch.setattr(paths, name, tmp_path / f"{name}.json")
    report = {"sources_disagree": [], "one_record_two_place_ids": {}}
    build.write(found(100), report)
    with pytest.raises(SystemExit):
        build.write(found(70), report)
    build.write(found(70), report, allow_shrink=True)
    build.write(found(60), report)  # 70 -> 60 is under 20%


def test_published_files_are_compact_valid_json(tmp_path, monkeypatch):
    for name in ("GRADES", "PLACES", "REPORT"):
        monkeypatch.setattr(paths, name, tmp_path / f"{name}.json")
    build.write(found(3), {"sources_disagree": [], "one_record_two_place_ids": {}})
    text = (tmp_path / "GRADES.json").read_text()
    assert len(json.loads(text)["places"]) == 3 and text.count("\n") >= 4 and ": " not in text
    assert json.loads((tmp_path / "PLACES.json").read_text())["places"]["place_id"] == list(found(3))
    assert json.loads((tmp_path / "REPORT.json").read_text())["matched_to"]["ChIJplace000002"] == \
        "2 phone eats; 1 inspections, last outcome None"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH")
def test_the_page_gets_back_every_value_that_was_packed():
    """places.json was a list of rows, 0.5 MB to download; packed by column it is a bit over half that.
    A wrong index here would print one restaurant's grade on another."""
    rows = build.rows(found(3) | found_differing())
    script = "import {unpack} from './docs/app.js'; let s=''; for await (const c of process.stdin) s+=c;" \
             "console.log(JSON.stringify(unpack(JSON.parse(s))))"
    run = subprocess.run(["node", "--input-type=module", "-e", script], cwd=paths.ROOT, text=True,
                         input=json.dumps(build.pack(rows)), capture_output=True, check=True)
    want = sorted(({f: r[f] for f in build.PAGE_FIELDS} for r in rows), key=lambda r: (r["name"], r["place_id"]))
    assert json.loads(run.stdout) == want


def found_differing():
    """Values that could be confused: score 0, 1 and None, pending True and False, no zip, an accent."""
    base = found(1)["ChIJplace000000"]["record"]
    over = [{"name": "CAFÉ É", "score": 0, "pending": True, "grade": "B"}, {"score": None, "zip": None, "grade": None},
            {"name": "A", "score": 1, "closed_on": "2026-12-01", "borough": "Bronx"}]
    return {f"ChIJother{i}": {"record": {**base, **o}, "how": "phone", "sites": ["eats"]} for i, o in enumerate(over)}
