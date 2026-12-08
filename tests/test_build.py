"""build: the family index stays small and in links.json's shape, and an outage can't empty it."""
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


def test_published_files_are_compact_valid_json_one_place_per_line(tmp_path, monkeypatch):
    import json
    for name in ("GRADES", "PLACES", "REPORT"):
        monkeypatch.setattr(paths, name, tmp_path / f"{name}.json")
    build.write(found(3), {"sources_disagree": [], "one_record_two_place_ids": {}})
    text = (tmp_path / "GRADES.json").read_text()
    assert len(json.loads(text)["places"]) == 3 and text.count("\n") >= 4 and ": " not in text
    assert len(json.loads((tmp_path / "PLACES.json").read_text())["places"]) == 3
