import re
from collections import Counter

import pytest

from backend.models.passes import CustomPass, PassGoal
from backend.services.pass_catalog import listed_passes

OWN = {"name": "Hausberg", "elevation_m": 812, "region": "ZH", "kind": "pass"}


def _by_key(client) -> dict:
    return {p["key"]: p for p in client.get("/api/passes").get_json()}


def test_pass_list_holds_all_199_entries_with_unique_stable_keys():
    passes = listed_passes()
    assert Counter(p["kind"] for p in passes) == {"pass": 182, "sackgasse": 17}
    assert len({p["key"] for p in passes}) == len({p["name"] for p in passes}) == 199
    assert all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p["key"]) for p in passes)
    assert not any(p["key"].startswith("eigen-") for p in passes)


def test_pass_links_lead_only_to_the_two_known_sites():
    for p in listed_passes():
        assert p["url_paesse_info"] is None or p["url_paesse_info"].startswith("https://www.paesse.info/")
        assert p["url_quaeldich"] is None or p["url_quaeldich"].startswith("https://www.quaeldich.de/")


def test_list_is_sorted_by_elevation_and_starts_without_goals(client):
    passes = client.get("/api/passes").get_json()
    assert len(passes) == 199 and passes[0]["key"] == "umbrailpass"
    heights = [p["elevation_m"] for p in passes]
    assert heights == sorted(heights, reverse=True)
    assert {p["status"] for p in passes} == {"offen"}


def test_goal_can_be_set_twice_and_removed(client):
    for _ in range(2):
        response = client.put("/api/passes/furkapass/goal", json={"goal": True})
        assert response.status_code == 200 and response.get_json()["status"] == "ziel"
    assert [k for k, p in _by_key(client).items() if p["status"] == "ziel"] == ["furkapass"]
    assert client.put("/api/passes/furkapass/goal", json={"goal": False}).get_json()["status"] == "offen"
    assert PassGoal.query.count() == 0


@pytest.mark.parametrize("body", [{}, {"goal": "ja"}, {"goal": 1}, []])
def test_goal_rejects_anything_but_true_or_false(client, body):
    assert client.put("/api/passes/furkapass/goal", json=body).status_code == 400


def test_goal_on_unknown_pass_returns_404(client):
    assert client.put("/api/passes/gibt-es-nicht/goal", json={"goal": True}).status_code == 404
    assert PassGoal.query.count() == 0


def test_own_pass_is_created_as_goal_and_deleted_with_it(client):
    response = client.post("/api/passes", json=OWN)
    created = response.get_json()
    assert response.status_code == 201
    assert created["custom"] is True and created["status"] == "ziel"
    assert _by_key(client)[created["key"]]["name"] == "Hausberg"
    assert client.delete(f"/api/passes/{created['key']}").status_code == 204
    assert created["key"] not in _by_key(client)
    assert PassGoal.query.count() == CustomPass.query.count() == 0


@pytest.mark.parametrize("change", [
    {"name": " "}, {"name": "x" * 81}, {"name": None}, {"region": ""}, {"region": "x" * 21},
    {"elevation_m": 99}, {"elevation_m": 4001}, {"elevation_m": "812"}, {"elevation_m": True},
    {"elevation_m": 812.5}, {"kind": "strasse"}, {"kind": []},
])
def test_own_pass_rejects_invalid_values(client, change):
    response = client.post("/api/passes", json={**OWN, **change})
    assert response.status_code == 400 and response.get_json()["error"]
    assert CustomPass.query.count() == 0


def test_own_pass_must_not_repeat_an_existing_name(client):
    assert client.post("/api/passes", json={**OWN, "name": "furkapass"}).status_code == 409
    client.post("/api/passes", json=OWN)
    assert client.post("/api/passes", json=OWN).status_code == 409


def test_key_of_a_deleted_own_pass_is_never_reused(client):
    first = client.post("/api/passes", json=OWN).get_json()["key"]
    client.delete(f"/api/passes/{first}")
    assert client.post("/api/passes", json=OWN).get_json()["key"] != first


def test_own_pass_region_is_stored_in_upper_case(client):
    assert client.post("/api/passes", json={**OWN, "region": "gr-i"}).get_json()["region"] == "GR-I"


def test_listed_pass_cannot_be_deleted(client):
    assert client.delete("/api/passes/furkapass").status_code == 400
    assert client.delete("/api/passes/eigen-99").status_code == 404


def test_reset_clears_goals_and_own_passes(client):
    client.post("/api/passes", json=OWN)
    client.put("/api/passes/furkapass/goal", json={"goal": True})
    assert client.post("/api/admin/reset", json={"confirm": "ZURÜCKSETZEN"}).status_code == 200
    assert PassGoal.query.count() == CustomPass.query.count() == 0
    assert len(_by_key(client)) == 199
