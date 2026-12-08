"""Where everything lives, relative to the repo root."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
GRADES = DOCS / "grades.json"            # the family index: {site, places: {place_id: {label, grade}}}
PLACES = DOCS / "data" / "places.json"   # this site's own rows, one per matched place_id
REPORT = ROOT / "data" / "match_report.json"
