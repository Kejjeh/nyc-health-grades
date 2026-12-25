"""Run `python -m grades ...` with the network answered from a file. Used by verify.mjs.

    python offline.py <folder holding a copy of grades/> <answers.json> build [--allow-shrink]

Only `requests.Session.get` is replaced. An address the answers don't have stops the run.
"""
import json
import re
import runpy
import sys
from datetime import date

import requests

root, answers, *args = sys.argv[1:]
world = json.load(open(answers, encoding="utf-8"))


class Answer:
    status_code = 200

    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self.body


def get(self, url, params=None, **_):
    if url == "https://data.cityofnewyork.us/resource/43nn-pn8j.json":
        cutoff = date.fromisoformat(re.search(r"inspection_date > '(\d{4}-\d\d-\d\d)", params["$where"]).group(1))
        if not 1093 <= (date.today() - cutoff).days <= 1097:
            raise SystemExit(f"offline: the build asked for inspections since {cutoff}, not three years")
        rows = world["who" if "dba" in params["$select"] else "inspections"]
        return Answer(rows[params["$offset"]:params["$offset"] + params["$limit"]])
    path = url.removeprefix("https://kejjeh.github.io")
    if path in world["sources"]:
        return Answer(world["sources"][path])
    raise SystemExit(f"offline: unknown address {url}")


requests.Session.get = get
sys.path[0] = root          # the copy of the package, not this folder
sys.argv = ["grades", *args]
runpy.run_module("grades", run_name="__main__")
