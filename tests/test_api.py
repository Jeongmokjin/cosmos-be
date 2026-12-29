import unicodedata
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select, text

from app import security
from app.db import SessionLocal
from app.models import Section, UnlockAttempt


def create(client, payload, **changes):
    return client.post("/api/planets", json={**payload, **changes})


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def editable(payload, **changes):
    body = {k: v for k, v in payload.items() if k not in ("name", "password")}
    return {**body, **changes}


def test_create_then_read_by_name(client, payload):
    created = create(client, payload)
    assert created.status_code == 201
    assert "secret-pw" not in created.text
    assert "password" not in created.text
    planet = client.get("/api/planets/목진-1").json()
    assert planet["name"] == "목진-1"
    assert [s["title"] for s in planet["sections"]] == ["기술", "대학"]
    assert planet["appearance"] == payload["appearance"]


def test_decomposed_hangul_and_case_reach_the_same_planet(client, payload):
    create(client, payload, name="Mok별")
    assert client.get("/api/planets/" + unicodedata.normalize("NFD", "mOK별")).status_code == 200
    assert create(client, payload, name=unicodedata.normalize("NFD", "MOK별")).status_code == 409


@pytest.mark.parametrize("pair", [("가나", "까나"), ("별", "뼐"), ("행성", "행썽")])
def test_similar_hangul_names_are_different_planets(client, payload, pair):
    assert [create(client, payload, name=n).status_code for n in pair] == [201, 201]


@pytest.mark.parametrize(
    "name",
    ["", "  ", "a b", "-a", "a-", "a--b", "a/b", "a.b", "ㅋㅋ", "🪐", "API", "create", "가" * 21],
)
def test_rejects_unusable_names(client, payload, name):
    assert create(client, payload, name=name).status_code == 422


def test_name_check(client, payload):
    create(client, payload)
    assert client.get("/api/names/새별").json()["available"] is True
    assert client.get("/api/names/목진-1").json()["available"] is False
    assert client.get("/api/names/create").json()["available"] is False


def test_simultaneous_creation_leaves_one_planet(client, payload):
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: create(client, payload).status_code, range(8)))
    assert sorted(codes) == [201] + [409] * 7


def test_only_the_password_holder_can_edit(client, payload):
    create(client, payload)
    other = create(client, payload, name="남의별").json()["token"]
    body = editable(payload, tagline="바뀜")
    url = "/api/planets/목진-1"
    assert client.put(url, json=body).status_code == 401
    assert client.put(url, json=body, headers=auth(other)).status_code == 401
    assert client.put(url, json=body, headers=auth("not-a-token")).status_code == 401
    assert client.delete(url, headers=auth(other)).status_code == 401
    assert client.post(url + "/unlock", json={"password": "wrong-pw"}).status_code == 403

    token = client.post(url + "/unlock", json={"password": "secret-pw"}).json()["token"]
    assert client.put(url, json=body, headers=auth(token)).status_code == 200
    assert client.get(url).json()["tagline"] == "바뀜"


def test_expired_token_is_rejected(client, payload, monkeypatch):
    planet = create(client, payload).json()["planet"]
    monkeypatch.setattr(security.settings, "edit_token_minutes", -1)
    expired = security.issue_edit_token(planet["id"])
    response = client.put("/api/planets/목진-1", json=editable(payload), headers=auth(expired))
    assert response.status_code == 401


def test_update_replaces_sections_without_orphans(client, payload):
    token = create(client, payload).json()["token"]
    body = editable(payload, sections=[{"kind": "stratum", "title": "하나만"}])
    updated = client.put("/api/planets/목진-1", json=body, headers=auth(token)).json()
    assert [s["title"] for s in updated["sections"]] == ["하나만"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Section)) == 1


def test_delete_removes_planet_and_frees_name(client, payload):
    token = create(client, payload).json()["token"]
    assert client.delete("/api/planets/목진-1", headers=auth(token)).status_code == 204
    assert client.get("/api/planets/목진-1").status_code == 404
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Section)) == 0
    assert create(client, payload).status_code == 201


def test_wrong_passwords_are_limited_even_in_parallel(client, payload):
    create(client, payload)

    def guess(_):
        url = "/api/planets/목진-1/unlock"
        return client.post(url, json={"password": "wrong-pw"}).status_code

    with ThreadPoolExecutor(10) as pool:
        codes = list(pool.map(guess, range(10)))
    assert sorted(codes) == [403] * 5 + [429] * 5


@pytest.mark.parametrize("link", ["javascript:alert(1)", "ftp://a.com", "그냥글자"])
def test_rejects_unsafe_links(client, payload, link):
    sections = [{"kind": "continent", "title": "x", "link": link}]
    assert create(client, payload, sections=sections).status_code == 422


def test_limits_sections_per_kind(client, payload):
    nine = [{"kind": "continent", "title": str(i)} for i in range(9)]
    assert create(client, payload, sections=nine).status_code == 422


def test_validation_error_does_not_echo_password(client, payload):
    response = create(client, payload, password="abc")
    assert response.status_code == 422
    assert "abc" not in response.text


def test_list_pages_through_every_planet_once(client, payload):
    names = [f"별{i}" for i in range(5)]
    for name in names:
        create(client, payload, name=name)
    seen, cursor = [], 0
    while cursor is not None:
        page = client.get(f"/api/planets?limit=2&cursor={cursor}").json()
        seen += [p["name"] for p in page["items"]]
        cursor = page["next_cursor"]
    assert seen == names


def test_limit_ends_after_a_minute_and_success_clears_it(client, payload):
    create(client, payload)
    url = "/api/planets/목진-1/unlock"
    for _ in range(6):
        last = client.post(url, json={"password": "wrong-pw"})
    assert last.status_code == 429
    assert client.post(url, json={"password": "secret-pw"}).status_code == 429
    with SessionLocal() as db:
        db.execute(text("UPDATE unlock_attempts SET window_start = NOW() - INTERVAL 61 SECOND"))
        db.commit()
    assert client.post(url, json={"password": "secret-pw"}).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(UnlockAttempt)) == 0


def test_planet_ids_increase_by_one(client, payload):
    """은하 위치가 번호로 정해지므로 번호가 크게 건너뛰면 행성이 멀리 떨어진다."""
    ids = [create(client, payload, name=f"별{i}").json()["planet"]["id"] for i in range(4)]
    assert ids == list(range(ids[0], ids[0] + 4))
    assert ids[0] < 1000
