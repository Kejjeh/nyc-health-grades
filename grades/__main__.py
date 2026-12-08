"""python -m grades build [--allow-shrink]

Free and network-only: NYC Open Data and the family's own GitHub Pages files. No Google call.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import requests

from . import build, dohmh, match, sources


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m grades")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="fetch inspections and the family's places, match, write docs/")
    b.add_argument("--allow-shrink", action="store_true", help="publish even if far fewer places have a grade")
    a = ap.parse_args(argv)

    session = requests.Session()
    session.headers["User-Agent"] = "nyc-health-grades (github.com/Kejjeh/nyc-health-grades)"
    if os.environ.get("SOCRATA_APP_TOKEN"):  # optional: a free NYC Open Data app token raises the rate limit
        session.headers["X-App-Token"] = os.environ["SOCRATA_APP_TOKEN"]
    who, inspections = dohmh.fetch(session)
    records = dohmh.summarize(who, inspections)
    if len(records) < dohmh.MIN_RESTAURANTS:
        print(f"refusing: DOHMH gave {len(records)} restaurants, expected at least {dohmh.MIN_RESTAURANTS}", file=sys.stderr)
        return 1
    found, report = match.match_all(sources.fetch_all(session), list(records.values()))
    print(json.dumps({"dohmh_restaurants": len(records), **build.write(found, report, allow_shrink=a.allow_shrink)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
