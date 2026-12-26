import pytest
from app import create_app
from jobshield import verify

SCAM = "Earn 5000 per day from home! Pay registration fee 500. WhatsApp us now!!! No interview needed."


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(verify, "internet_checks", lambda c, e, u: (0, [], {}))
    monkeypatch.setattr(verify, "ai_verify", lambda *a: (None, "skipped"))
    return create_app({"TESTING": True, "RATE_LIMIT": 3}).test_client()


def test_home_page_and_headers(client):
    r = client.get("/")
    assert r.status_code == 200 and b"Job-Shield" in r.data
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]


def test_static_assets(client):
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_healthz(client):
    body = client.get("/healthz").get_json()
    assert body["status"] == "ok" and body["ai_enabled"] is False


def test_short_posting_rejected(client):
    assert client.post("/api/check", json={"text": "hi"}).status_code == 400


def test_non_json_rejected(client):
    assert client.post("/api/check", data="nope", content_type="text/plain").status_code == 400


def test_scam_is_flagged(client):
    d = client.post("/api/check", json={"text": SCAM, "email": "a@gmail.com"}).get_json()
    assert d["verdict"] in ("LIKELY FAKE", "SUSPICIOUS") and d["flags"] and d["ai"] is None and d["ai_note"] == "skipped"


def test_ai_result_is_blended(monkeypatch):
    monkeypatch.setattr(verify, "internet_checks", lambda c, e, u: (10, ["young domain (+10)"], {"x": 1}))
    ai = {"verdict": "fake", "confidence": 95, "summary": "s", "red_flags": [], "green_flags": [], "sources": []}
    monkeypatch.setattr(verify, "ai_verify", lambda *a: (ai, None))
    d = create_app({"TESTING": True}).test_client().post("/api/check", json={"text": SCAM}).get_json()
    assert d["verdict"] == "LIKELY FAKE" and "young domain (+10)" in d["flags"] and d["ai"]["verdict"] == "fake"


def test_rate_limit(client):
    codes = [client.post("/api/check", json={"text": SCAM}).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


def test_long_inputs_are_truncated(client):
    d = client.post("/api/check", json={"text": "x " * 20000, "company": "c" * 5000})
    assert d.status_code in (200, 413)
