"""Job-Shield web app (Flask). Run: ``python app.py``  |  Production: ``gunicorn app:app``."""
from __future__ import annotations

import os
import threading
import time
from collections import defaultdict, deque

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()
from jobshield import __version__, detector, verify  # noqa: E402


class RateLimiter:
    """Simple in-memory sliding-window limiter (per process)."""

    def __init__(self, per_minute: int):
        self.per_minute, self.hits, self.lock = per_minute, defaultdict(deque), threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.time()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= self.per_minute:
                return False
            q.append(now)
            if len(self.hits) > 10000:  # keep memory bounded
                for k in [k for k, v in self.hits.items() if not v]:
                    del self.hits[k]
            return True


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        RATE_LIMIT=int(os.getenv("RATE_LIMIT_PER_MIN", "6")),
        MAX_TEXT=8000,
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    if os.getenv("TRUST_PROXY") == "1":  # behind Render / Railway / nginx
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
    limiter = RateLimiter(app.config["RATE_LIMIT"])

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        return resp

    @app.get("/")
    def home():
        return render_template("index.html", version=__version__)

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok", version=__version__, ai_enabled=bool(os.getenv("ANTHROPIC_API_KEY")))

    @app.post("/api/check")
    def api_check():
        if not limiter.allow(request.remote_addr or "unknown"):
            return jsonify(error="Too many requests. Please wait a minute."), 429
        d = request.get_json(silent=True)
        if not isinstance(d, dict):
            return jsonify(error="Send a JSON object."), 400
        field = lambda k, n: str(d.get(k) or "").strip()[:n]
        text, company, email, url = field("text", app.config["MAX_TEXT"]), field("company", 200), field("email", 200), field("url", 500)
        if len(text) < 20:
            return jsonify(error="Please paste the full posting."), 400

        base = detector.check(text, email, url)
        points, net_findings, facts = verify.internet_checks(company, email, url)
        local = min(base["score"] + points, 100)
        ai, ai_note = verify.ai_verify(text, company, email, url, facts)
        score = detector.blend(local, ai)
        return jsonify(verdict=detector.verdict_for(score), score=score, local_score=round(local, 1),
                       flags=base["reasons"] + net_findings, ai=ai, ai_note=ai_note, facts=facts)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1", port=int(os.getenv("PORT", "5000")))
