"""The restaurants the owner's other sites know, with their Google place_ids.

Read from what each site publishes on GitHub Pages, so this repo needs no checkout of
the others and calls no Google API. Each source becomes candidate rows
{place_id, name, phone, address, zip, borough, lat, lng, site}; `match` decides which
DOHMH record each place_id is.
"""
from __future__ import annotations

from .names import zip_from_address

PAGES = "https://kejjeh.github.io"

# site key (as in nyc-deals' links.json) -> published file. Earlier sources win a conflict:
# NYC Eats carries a phone and full Google address for every row, so it goes first.
SOURCES = {
    "eats": "/nyc-eats/data/restaurants.json",
    "roster": "/nyc-restaurants/data/venues.json",
    "deal": "/nyc-deals/data.json",
    "omakase": "/omakase/omakase/data.json",
    "italian": "/omakase/italian/data.json",
    "pizza": "/omakase/pizza/data.json",
    "ramen": "/omakase/ramen/data.json",
    "bagels": "/omakase/bagels/data.json",
    "dimsum": "/omakase/dimsum/data.json",
}
# A source that answers with fewer rows than this is broken, not small. 0 for the Deals, which can be empty.
MIN_ROWS = {"eats": 5000, "roster": 1000, "deal": 0, "omakase": 50, "italian": 50,
            "pizza": 300, "ramen": 40, "bagels": 15, "dimsum": 30}

_BOROUGH = {"the bronx": "Bronx", "bronx": "Bronx", "manhattan": "Manhattan", "brooklyn": "Brooklyn",
            "queens": "Queens", "staten island": "Staten Island"}


def borough(name) -> str | None:
    return _BOROUGH.get(str(name or "").strip().lower())


def _rows(key: str, data) -> list[dict]:
    """A site's payload -> its restaurant rows."""
    if key == "eats":
        return data["restaurants"]
    if key == "roster":
        return data["venues"]
    if key == "deal":
        return data["deals"] + data.get("happy_hours", [])
    return data  # the omakase repo's cuisine lists: a list


def candidates(key: str, data) -> list[dict]:
    """Rows with a place_id, in one shape. A row without a place_id cannot be linked to and is skipped."""
    out = []
    for r in _rows(key, data):
        pid = r.get("id") if key == "eats" else r.get("place_id")
        if not pid:
            continue
        address = r.get("address")
        out.append({
            "place_id": pid, "site": key,
            "name": r.get("restaurant") if key == "deal" else r.get("name"),
            "phone": r.get("phone"), "address": address,
            "zip": r.get("zip") or zip_from_address(address),
            "borough": borough(r.get("borough")),
            "lat": r.get("lat"), "lng": r.get("lng"),
        })
    return out


def fetch_all(session) -> dict[str, list[dict]]:
    """site key -> candidate rows, from the live Pages sites. A short answer stops the build."""
    out = {}
    for key, path in SOURCES.items():
        r = session.get(PAGES + path, timeout=120)
        r.raise_for_status()
        rows = candidates(key, r.json())
        if len(rows) < MIN_ROWS[key]:
            raise RuntimeError(f"{key}: {len(rows)} rows with a place_id from {path}, expected at least {MIN_ROWS[key]}")
        out[key] = rows
    return out
