# 🛡️ Job-Shield

**AI-powered fake job & internship detector.** Paste a posting and get a 0–100 risk score, a verdict (*Looks Legit / Suspicious / Likely Fake*) and a list of the red flags behind it, before you share personal details or pay anyone.

[![CI](https://github.com/YOUR-USERNAME/job-shield/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR-USERNAME/job-shield/actions)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue) ![License](https://img.shields.io/badge/license-MIT-green)

| Input | Scam-style result | Genuine-style result |
|---|---|---|
| ![home](docs/screenshots/home.png) | ![scam](docs/screenshots/result-scam.png) | ![legit](docs/screenshots/result-legit.png) |

## How it works

1. **Rule engine** (`jobshield/rules.py`): scam patterns (fees, Aadhaar/OTP requests, WhatsApp-only contact, "no interview", unrealistic earnings, urgency…) plus email/link checks. Each rule adds points *and a reason*.
2. **Text model** (`jobshield/model.py`): TF-IDF (1–2 grams) + class-balanced Logistic Regression trained on `data/sample_jobs.csv`.
3. **Local score** = 50% model + 50% rules (rules only if no model).
4. **Live internet checks** (`jobshield/verify.py`): is the apply link reachable, HTTPS, valid certificate; how old are the link and email domains (RDAP). Redirects are re-validated so the server can't be tricked into fetching internal addresses.
5. **AI research** (optional): Claude with web search looks for the company, its careers page and scam reports, and returns sources. Needs `ANTHROPIC_API_KEY`.
6. **Final score** = 35% local + 65% AI risk (local only without a key). ≥60 Likely Fake, 30–59 Suspicious, <30 Looks Legit.

Works fully offline without an API key (steps 1–3); the page shows a note that AI research was skipped.

## Quick start

Requires **Python 3.11 or 3.12 (64-bit)**.

```bash
git clone https://github.com/YOUR-USERNAME/job-shield.git
cd job-shield
python -m venv venv
# Windows PowerShell:  venv\Scripts\activate      Mac/Linux:  source venv/bin/activate
pip install -r requirements.txt
python app.py            # open http://localhost:5000
```

The model trains itself from `data/sample_jobs.csv` on first start (or run `python -m jobshield.model`).

To enable AI research: `cp .env.example .env` and put your key in `ANTHROPIC_API_KEY`.

> **Windows tip:** if `pip` tries to compile something (e.g. a CMake error), your Python is probably too new or 32-bit. Create the venv with `py -3.12 -m venv venv`.

### Optional Streamlit UI (local screening only)
```bash
pip install -r requirements-streamlit.txt
streamlit run streamlit_app.py
```

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | – | Enables AI web research |
| `CLAUDE_MODEL` | `claude-sonnet-5-5` | Model used for research |
| `RATE_LIMIT_PER_MIN` | `6` | Checks per client per minute |
| `TRUST_PROXY` | – | Set `1` behind a reverse proxy so client IPs are correct |
| `PORT` | `5000` | Port for `python app.py` |

## API

`POST /api/check` with JSON `{"text": "...", "company": "", "email": "", "url": ""}` →
`{"verdict", "score", "local_score", "flags": [...], "ai": {...} | null, "ai_note", "facts"}`.
`GET /healthz` → `{"status": "ok"}`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## Deploy

- **Render:** push to GitHub → *New → Blueprint* → select the repo (`render.yaml` is included). Add `ANTHROPIC_API_KEY` in the dashboard.
- **Railway / Heroku-style hosts:** the `Procfile` runs `gunicorn app:app`.
- **Docker:** `docker build -t job-shield . && docker run -p 8000:8000 -e ANTHROPIC_API_KEY=... job-shield` (Dockerfile not tested in CI).

The rate limiter is in-memory, so the Procfile uses one worker with threads. Use a shared store (e.g. Redis) before scaling to several workers.

## Project structure

```
app.py                 Flask app (routes, rate limit, security headers)
streamlit_app.py       optional Streamlit UI
jobshield/             rules.py · model.py · detector.py · verify.py
templates/ static/     web page, CSS, JS (no inline scripts; CSP-friendly)
data/sample_jobs.csv   tiny demo dataset (24 rows)
tests/                 pytest suite
```

## Limitations (please read)

- The bundled dataset has **24 hand-written examples**. It demonstrates the pipeline and is **not** accurate. Retrain on a large dataset such as EMSCAD (columns `text`, `label`; 1 = fake) with `python -m jobshield.model path/to/data.csv`.
- Weights and thresholds were chosen by judgement, not tuned.
- AI research can be wrong, slow and costs money per request.
- This is a screening aid, **not proof** that a company is or isn't fraudulent. Don't publicly accuse anyone based on a score.
- Postings are not stored, but they are sent to the AI service when a key is configured.

## License

MIT, see [LICENSE](LICENSE).
