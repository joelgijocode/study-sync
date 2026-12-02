import uuid

import pytest
from pydantic import ValidationError

from app.core.config import Settings

from .conftest import API, make_token


def test_missing_token_returns_error_envelope(client):
    r = client.get(f"{API}/me")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


@pytest.mark.parametrize("token_kwargs", [
    {"exp_in": -10},                              # expired
    {"aud": "anon"},                              # wrong audience
    {"iss": "https://evil.example.com/auth/v1"},  # wrong issuer
    {"secret": "not-the-real-secret-0123456789abcdef"},  # bad signature
])
def test_rejects_invalid_tokens(client, token_kwargs):
    r = client.get(f"{API}/me", headers={"authorization": f"Bearer {make_token(**token_kwargs)}"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


def test_garbage_and_wrong_scheme(client):
    for header in ("Bearer not-a-jwt", f"Basic {make_token()}", "Bearer"):
        assert client.get(f"{API}/me", headers={"authorization": header}).status_code == 401


def test_valid_supabase_token_creates_profile(client):
    uid = uuid.uuid4()
    r = client.get(f"{API}/me", headers={"authorization": f"Bearer {make_token(uid, email='a@uw.edu')}"})
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == str(uid) and body["email"] == "a@uw.edu"
    assert body["onboarding"]["completed"] is False


def test_dev_token_round_trip(client):
    r = client.post(f"{API}/dev/token", json={"email": "Dev@UW.edu"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get(f"{API}/me", headers={"authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "dev@uw.edu"
    # deterministic id per email
    again = client.post(f"{API}/dev/token", json={"email": "dev@uw.edu"}).json()
    assert again["user_id"] == r.json()["user_id"]


def test_production_refuses_dev_auth():
    with pytest.raises(ValidationError):
        Settings(app_env="production", dev_auth_enabled=True, supabase_url="https://x.supabase.co")
    with pytest.raises(ValidationError):
        Settings(app_env="production", dev_auth_enabled=False, supabase_url=None, supabase_jwt_secret=None)


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"
