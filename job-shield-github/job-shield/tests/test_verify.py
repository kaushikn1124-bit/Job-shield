import pytest
import requests
from jobshield import verify


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "10.0.0.5", "192.168.1.1", "169.254.169.254"])
def test_private_hosts_are_not_public(host):
    assert verify.is_public_host(host) is False


def test_registered_domain():
    assert verify.registered_domain("jobs.careers.example.com") == "example.com"
    assert verify.registered_domain("hr.acme.co.in") == "acme.co.in"
    assert verify.registered_domain("example.com") == "example.com"


def test_host_of():
    assert verify.host_of("https://www.example.com/apply?x=1") == "example.com"
    assert verify.host_of("HR@Example.com") == "example.com"


class FakeResp:
    def __init__(self, status=200, location=None):
        self.status_code, self.headers = status, ({"Location": location} if location else {})

    def close(self):
        pass


def test_safe_get_blocks_private_first_hop():
    with pytest.raises(verify.UnsafeURL):
        verify.safe_get("http://127.0.0.1/admin")


def test_safe_get_blocks_redirect_to_internal_host(monkeypatch):
    monkeypatch.setattr(verify, "is_public_host", lambda h: h == "example.com")
    monkeypatch.setattr(verify.requests, "get", lambda *a, **k: FakeResp(302, "http://169.254.169.254/latest"))
    with pytest.raises(verify.UnsafeURL):
        verify.safe_get("https://example.com/start")


def test_safe_get_follows_public_redirect(monkeypatch):
    monkeypatch.setattr(verify, "is_public_host", lambda h: True)
    calls = iter([FakeResp(301, "https://careers.example.com/"), FakeResp(200)])
    monkeypatch.setattr(verify.requests, "get", lambda *a, **k: next(calls))
    r, final = verify.safe_get("http://example.com")
    assert r.status_code == 200 and final == "https://careers.example.com/"


def test_internet_checks_flags_private_link():
    points, findings, _ = verify.internet_checks("", "", "http://127.0.0.1/apply")
    assert points == 15 and "public website" in findings[0]


def test_internet_checks_young_domains(monkeypatch):
    monkeypatch.setattr(verify, "safe_get", lambda url, **k: (FakeResp(200), url))
    monkeypatch.setattr(verify, "domain_age_days", lambda d: 20)
    points, findings, facts = verify.internet_checks("Acme Corp", "hr@acme-jobs.com", "https://acme-jobs.com/apply")
    assert points == 20 + 15 and facts["link_domain_age_days"] == 20


def test_internet_checks_unreachable(monkeypatch):
    def boom(*a, **k):
        raise requests.exceptions.ConnectionError()
    monkeypatch.setattr(verify, "safe_get", boom)
    points, findings, _ = verify.internet_checks("", "", "https://nope.example")
    assert points == 10 and "could not be reached" in findings[0]


def test_ai_verify_without_key():
    assert verify.ai_verify("x" * 30, "", "", "", {}) == (None, "No ANTHROPIC_API_KEY set - AI research skipped.")


def test_sanitize_ai_cleans_output():
    out = verify.sanitize_ai({"verdict": "bogus", "confidence": 900, "summary": "s" * 2000,
                              "red_flags": ["a"] * 20, "sources": ["javascript:alert(1)", "https://ok.example"]})
    assert out["verdict"] == "suspicious" and out["confidence"] == 100
    assert len(out["summary"]) == 800 and len(out["red_flags"]) == 8
    assert out["sources"] == ["https://ok.example"]
    assert verify.sanitize_ai("not a dict") is None
