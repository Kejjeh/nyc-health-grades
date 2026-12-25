"""Which DOHMH record (camis) is each place_id? A miss is reported, never guessed.

The phone and name-in-ZIP rules are copied from Kejjeh/nyc-eats `nyceats/spine.py`
(`SpineIndex.match`), so a restaurant NYC Eats grades gets the same record here, with
one change: records sharing a phone and building (a hotel's switchboard) are tried
most-similar name first, so the bar's grade never lands on the dining room.
Two more rules serve sources that carry no phone or ZIP: a similar name within 75 m
(the award roster has coordinates), and, for the Omakase lists that carry only a
name and borough, a near-exact name that only one record in the borough has.
"""
from __future__ import annotations

import math
from collections import defaultdict

from .names import SIMILARITY_THRESHOLD, building_number, name_similarity, normalize, phone_digits

NEAR_M = 75.0
TILE = 0.002   # degrees; the lookup grid for the distance rule
BOROUGH_ONLY = 0.95   # the name-and-borough rule needs a near-exact name...
MIN_NAME = 6          # ...of some length, so "Sushi" or "Pho" alone never decides


def _metres(lat1, lng1, lat2, lng2) -> float:
    dy = (lat2 - lat1) * 111_320.0
    dx = (lng2 - lng1) * 111_320.0 * math.cos(math.radians(lat1))
    return math.hypot(dx, dy)


def _bldg(s: dict) -> str:
    return s["building"].replace("-", "")


class Index:
    def __init__(self, records: list[dict]):
        self.by_phone: dict[str, list[dict]] = defaultdict(list)
        self.by_zip: dict[str, list[dict]] = defaultdict(list)
        self.by_borough: dict[str, list[dict]] = defaultdict(list)
        self.by_tile: dict[tuple, list[dict]] = defaultdict(list)
        # Newest first: a new owner or a renewal gets a new permit, and the old one stays in the data for up
        # to three years. Where a rule ranks two permits equally, the one inspected last is the current one.
        for s in sorted(records, key=lambda r: r.get("last_inspected") or "", reverse=True):
            if phone_digits(s.get("phone")):
                self.by_phone[phone_digits(s["phone"])].append(s)
            if s.get("zip"):
                self.by_zip[s["zip"]].append(s)
            if s.get("borough"):
                self.by_borough[s["borough"]].append(s)
            if s.get("lat") and s.get("lng"):
                self.by_tile[(int(s["lat"] / TILE), int(s["lng"] / TILE))].append(s)

    def match(self, c: dict) -> tuple[dict | None, str]:
        """(record, how) or (None, why not) for one candidate row."""
        name, zip_code = c.get("name"), c.get("zip")
        bldg = building_number(c.get("address"))
        digits = phone_digits(c.get("phone"))
        same_phone = sorted(self.by_phone.get(digits or "", []),
                            key=lambda s: (s["zip"] != zip_code, _bldg(s) != bldg, -name_similarity(name, s["name"])))
        for s in same_phone:
            if zip_code and s["zip"] and s["zip"] != zip_code:
                continue  # a chain's central number: the branch in another ZIP is another restaurant
            if name_similarity(name, s["name"]) >= 0.5 or (bldg and _bldg(s) == bldg and s["zip"] == zip_code):
                return s, "phone"
        if zip_code:
            cands = [s for s in self.by_zip.get(zip_code, []) if name_similarity(name, s["name"]) >= SIMILARITY_THRESHOLD]
            same_bldg = [s for s in cands if bldg and _bldg(s) == bldg]
            if len(same_bldg) == 1:
                return same_bldg[0], "name+building"
            if len(cands) == 1 and not bldg:
                return cands[0], "name in zip"
            if len(cands) > 1 and not same_bldg:
                return None, f"{len(cands)} similar names in this ZIP, none at this building"
        lat, lng = c.get("lat"), c.get("lng")
        if lat and lng:
            ti, tj = int(lat / TILE), int(lng / TILE)
            near = [s for di in (-1, 0, 1) for dj in (-1, 0, 1) for s in self.by_tile.get((ti + di, tj + dj), [])
                    if _metres(lat, lng, s["lat"], s["lng"]) <= NEAR_M
                    and name_similarity(name, s["name"]) >= SIMILARITY_THRESHOLD]
            if len({s["camis"] for s in near}) == 1:
                return near[0], "name within 75 m"
            if near:
                return None, f"{len(near)} similar names within 75 m"
        if not zip_code and not (lat and lng) and c.get("borough") and len(normalize(name)) >= MIN_NAME:
            cands = [s for s in self.by_borough.get(c["borough"], [])
                     if name_similarity(name, s["name"]) >= BOROUGH_ONLY]
            if len(cands) == 1:
                return cands[0], "unique name in borough"
            if cands:
                return None, f"{len(cands)} similar names in {c['borough']}"
        return None, "no inspection record with a similar name nearby"


def match_all(sources: dict[str, list[dict]], records: list[dict]) -> tuple[dict[str, dict], dict]:
    """place_id -> {record, how, sites}, and a report of what did not match and why.

    Each place_id is matched from every source that lists it. Sources that disagree on
    the record leave it unmatched. When two place_ids land on one record, only those named
    like the record keep it: a grade must not travel to a neighbour.
    """
    idx = Index(records)
    found: dict[str, dict] = {}
    sites: dict[str, list[str]] = defaultdict(list)
    names: dict[str, str | None] = {}
    misses: dict[str, str] = {}
    conflicts: list[str] = []
    for key, rows in sources.items():
        for c in rows:
            pid = c["place_id"]
            names.setdefault(pid, c.get("name"))
            if key not in sites[pid]:
                sites[pid].append(key)
            rec, how = idx.match(c)
            if rec is None:
                misses.setdefault(pid, how)
                continue
            old = found.get(pid)
            if old is None:
                found[pid] = {"record": rec, "how": how}
            elif old is not False and old["record"]["camis"] != rec["camis"]:
                found[pid] = False
                conflicts.append(pid)
    found = {p: v for p, v in found.items() if v}
    on_camis: dict[str, list[str]] = defaultdict(list)
    for pid, v in found.items():
        on_camis[v["record"]["camis"]].append(pid)
    shared = {camis: pids for camis, pids in on_camis.items() if len(pids) > 1}
    for pids in shared.values():
        # One permit can cover two Google listings (a duplicate listing; a bar and dining room on one
        # kitchen permit). Only a listing named like the permit keeps it; a differently named
        # neighbour that came in on a shared phone or building is dropped.
        for pid in pids:
            if name_similarity(names[pid], found[pid]["record"]["name"]) < SIMILARITY_THRESHOLD:
                found.pop(pid)
    shared = {c: p for c, p in shared.items() if any(x not in found for x in p)}
    for pid, v in found.items():
        v["sites"] = sites[pid]
    dropped_shared = {p for ps in shared.values() for p in ps if p not in found}
    unmatched = {p: why for p, why in misses.items() if p not in found and p not in conflicts
                 and p not in dropped_shared}
    counts: dict[str, int] = defaultdict(int)
    for v in found.values():
        counts[v["how"]] += 1
    report = {
        "place_ids": len(sites), "matched": len(found), "matched_by": dict(sorted(counts.items())),
        "unmatched": len(unmatched), "sources_disagree": sorted(conflicts),
        "one_record_two_place_ids": {c: {"kept": sorted(x for x in p if x in found),
                                         "dropped": sorted(x for x in p if x not in found)}
                                     for c, p in sorted(shared.items())},
    }
    why: dict[str, int] = defaultdict(int)
    for w in unmatched.values():
        why[w if "similar names" not in w else "several similar names"] += 1
    report["unmatched_why"] = dict(sorted(why.items(), key=lambda kv: -kv[1]))
    return found, report
