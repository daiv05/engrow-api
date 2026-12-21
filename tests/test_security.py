import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import settings
from app.core.security import create_access_token, create_reset_token, decode_token


def _register(client, email="a@example.com"):
    response = client.post("/auth/register", json={"email": email, "password": "supersecret1"})
    assert response.status_code == 201
    return response.json()


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _plan_payload():
    return {"name": "Plan", "created_at": 1, "updated_at": 1}


def test_decode_rejects_alg_none_and_wrong_signature():
    forged = jwt.encode({"sub": "1", "type": "access", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, "", algorithm="none")
    with pytest.raises(jwt.PyJWTError):
        decode_token(forged, "access")
    wrong = jwt.encode({"sub": "1", "type": "access", "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, "x" * 40, algorithm="HS256")
    with pytest.raises(jwt.PyJWTError):
        decode_token(wrong, "access")


def test_decode_rejects_expired_and_wrong_type():
    expired = jwt.encode(
        {"sub": "1", "type": "access", "iat": datetime.now(timezone.utc) - timedelta(hours=2), "exp": datetime.now(timezone.utc) - timedelta(hours=1)},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    with pytest.raises(jwt.PyJWTError):
        decode_token(expired, "access")
    with pytest.raises(jwt.PyJWTError):
        decode_token(create_reset_token(1), "access")
    assert decode_token(create_access_token(7), "access") == 7


def test_reset_token_cannot_be_replayed(client):
    _register(client)
    token = create_reset_token(1)
    first = client.post("/auth/reset-password", json={"token": token, "new_password": "anotherpass1"})
    assert first.status_code == 200
    time.sleep(1.1)
    second = client.post("/auth/reset-password", json={"token": token, "new_password": "thirdpass123"})
    assert second.status_code == 400


def test_refresh_token_revoked_after_password_reset(client):
    auth = _register(client)
    time.sleep(1.1)
    client.post("/auth/reset-password", json={"token": create_reset_token(auth["user"]["id"]), "new_password": "anotherpass1"})
    response = client.post("/auth/refresh", json={"refresh_token": auth["refresh_token"]})
    assert response.status_code == 401


def test_short_password_rejected(client):
    response = client.post("/auth/register", json={"email": "s@example.com", "password": "short"})
    assert response.status_code == 422


def test_cannot_attach_records_to_foreign_plan(client):
    owner = _register(client, "owner@example.com")
    attacker = _register(client, "attacker@example.com")
    plan = client.post("/plans", json=_plan_payload(), headers=_headers(owner["access_token"])).json()
    headers = _headers(attacker["access_token"])

    block = {"plan_id": plan["id"], "date": "2026-01-01", "type": "Reading", "duration_minutes": 10, "created_at": 1}
    assert client.post("/blocks", json=block, headers=headers).status_code == 404
    assert client.post("/writing", json={"plan_id": plan["id"], "date": "2026-01-01", "created_at": 1}, headers=headers).status_code == 404
    assert client.post("/reviews", json={"plan_id": plan["id"], "month": "2026-01", "created_at": 1}, headers=headers).status_code == 404
    assert client.post("/resource-categories", json={"plan_id": plan["id"], "name": "x", "created_at": 1}, headers=headers).status_code == 404


def test_cannot_use_foreign_category(client):
    owner = _register(client, "owner@example.com")
    attacker = _register(client, "attacker@example.com")
    owner_headers = _headers(owner["access_token"])
    attacker_headers = _headers(attacker["access_token"])
    owner_plan = client.post("/plans", json=_plan_payload(), headers=owner_headers).json()
    attacker_plan = client.post("/plans", json=_plan_payload(), headers=attacker_headers).json()
    category = client.post("/resource-categories", json={"plan_id": owner_plan["id"], "name": "x", "created_at": 1}, headers=owner_headers).json()

    resource = {"plan_id": attacker_plan["id"], "category_id": category["id"], "title": "t", "created_at": 1}
    assert client.post("/resources", json=resource, headers=attacker_headers).status_code == 404


def test_other_users_block_not_accessible(client):
    owner = _register(client, "owner@example.com")
    attacker = _register(client, "attacker@example.com")
    owner_headers = _headers(owner["access_token"])
    plan = client.post("/plans", json=_plan_payload(), headers=owner_headers).json()
    block = client.post(
        "/blocks",
        json={"plan_id": plan["id"], "date": "2026-01-01", "type": "Reading", "duration_minutes": 10, "created_at": 1},
        headers=owner_headers,
    ).json()
    headers = _headers(attacker["access_token"])
    assert client.put(f"/blocks/{block['id']}", json={"notes": "x"}, headers=headers).status_code == 404
    assert client.delete(f"/blocks/{block['id']}", headers=headers).status_code == 404


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fcm.googleapis.com/fcm/send/abc",
        "https://169.254.169.254/latest/meta-data",
        "https://fcm.googleapis.com.evil.example/x",
        "https://localhost/x",
        "https://user@fcm.googleapis.com/x",
    ],
)
def test_push_subscribe_rejects_untrusted_endpoints(client, endpoint):
    auth = _register(client)
    body = {"endpoint": endpoint, "keys": {"p256dh": "a", "auth": "b"}}
    response = client.post("/push/subscribe", json=body, headers=_headers(auth["access_token"]))
    assert response.status_code == 422


def test_docs_disabled_by_default(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
