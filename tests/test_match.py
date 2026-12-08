"""match: which inspection record is each place_id. A miss is reported, never guessed.

Prevents: a grade travelling to the wrong restaurant through a shared switchboard phone,
a chain's other branch in the same ZIP, or two Google listings landing on one record.
"""
from grades import match, sources


def rec(camis, name, zip_="10014", building="7", phone=None, borough="Manhattan", lat=None, lng=None):
    return {"camis": camis, "name": name, "zip": zip_, "building": building, "street": "X", "phone": phone,
            "borough": borough, "lat": lat, "lng": lng}


def cand(pid, name, **kw):
    base = {"place_id": pid, "site": "eats", "name": name, "phone": None, "address": None, "zip": None,
            "borough": None, "lat": None, "lng": None}
    return {**base, **kw}


RECS = [
    rec("1", "JOE'S PIZZA", phone="2123661182"),
    rec("2", "HOTEL BAR", phone="2125550000", building="100"),
    rec("3", "HOTEL RESTAURANT", phone="2125550000", building="100"),
    rec("4", "SHAKE SHACK", zip_="10010", building="1"),
    rec("5", "SHAKE SHACK", zip_="10010", building="200"),
    rec("6", "LE BERNARDIN", zip_="10019", building="155", lat=40.76142, lng=-73.98176),
    rec("7", "SUSHI NAKAZAWA", zip_="10014", building="23"),
    rec("8", "SUSHI NAKA", zip_="11201", building="9", borough="Brooklyn"),
]
IDX = match.Index(RECS)


def test_phone_with_a_similar_name_wins_and_a_switchboard_needs_the_name():
    assert IDX.match(cand("p", "Joe's Pizza", phone="(212) 366-1182"))[0]["camis"] == "1"
    got, how = IDX.match(cand("p", "Hotel Restaurant", phone="212-555-0000", zip="10014", address="100 Main St"))
    assert (got["camis"], how) == ("3", "phone")


def test_a_chain_matches_only_at_its_own_building():
    assert IDX.match(cand("p", "Shake Shack", zip="10010", address="200 Park Ave S"))[0]["camis"] == "5"
    got, why = IDX.match(cand("p", "Shake Shack", zip="10010", address="50 Other St"))
    assert got is None and "similar names" in why


def test_coordinates_match_a_similar_name_close_by():
    got, how = IDX.match(cand("p", "Le Bernardin", lat=40.76150, lng=-73.98170))
    assert (got["camis"], how) == ("6", "name within 75 m")
    assert IDX.match(cand("p", "Le Bernardin", lat=40.70, lng=-73.90))[0] is None


def test_name_and_borough_alone_need_a_near_exact_unique_name():
    assert IDX.match(cand("p", "Sushi Nakazawa", borough="Manhattan"))[0]["camis"] == "7"
    assert IDX.match(cand("p", "Shake Shack", borough="Manhattan"))[0] is None   # two branches
    assert IDX.match(cand("p", "Pizza", borough="Manhattan"))[0] is None          # too short to decide


def test_disagreeing_sources_and_two_place_ids_on_one_record_are_left_out():
    srcs = {
        "eats": [cand("A", "Joe's Pizza", phone="2123661182"), cand("B", "Sushi Nakazawa", borough="Manhattan"),
                 cand("C", "Le Bernardin", lat=40.76142, lng=-73.98176)],
        "roster": [cand("A", "Joe's Pizza", phone="2123661182", site="roster"),
                   cand("B", "Shake Shack", zip="10010", address="1 Madison", site="roster"),
                   cand("D", "Le Bernardin", lat=40.76142, lng=-73.98176, site="roster")],
    }
    found, report = match.match_all(srcs, RECS)
    assert set(found) == {"A"} and found["A"]["sites"] == ["eats", "roster"]
    assert report["sources_disagree"] == ["B"]
    assert report["one_record_two_place_ids"] == {"6": ["C", "D"]}


def test_each_sites_payload_reads_into_one_shape():
    eats = {"restaurants": [{"id": "E1", "name": "N", "phone": "1", "address": "7 Carmine St, New York, NY 10014, USA",
                             "zip": "10014", "borough": "Manhattan", "lat": 1, "lng": 2}, {"id": None, "name": "x"}]}
    roster = {"venues": [{"place_id": "R1", "name": "N", "address": "155 W. 51st St., New York, NY 10019", "borough": "The Bronx"}]}
    deals = {"deals": [{"place_id": "D1", "restaurant": "N", "address": "1 A St, New York, NY 10001"}]}
    omakase = [{"place_id": "O1", "name": "N", "borough": "Brooklyn"}, {"place_id": None, "name": "y"}]
    assert [c["place_id"] for c in sources.candidates("eats", eats)] == ["E1"]
    r = sources.candidates("roster", roster)[0]
    assert (r["zip"], r["borough"]) == ("10019", "Bronx")
    assert sources.candidates("deal", deals)[0]["name"] == "N"
    o = sources.candidates("omakase", omakase)
    assert len(o) == 1 and o[0]["zip"] is None and o[0]["borough"] == "Brooklyn"
