"""Combines the rule engine and the text model into one risk score."""
from __future__ import annotations

import threading

from . import model as ml
from . import rules

_lock = threading.Lock()
_state = {"model": None, "loaded": False}


def get_model():
    """Load (or train) the model once, lazily and thread-safely."""
    with _lock:
        if not _state["loaded"]:
            try:
                _state["model"] = ml.load(auto_train=True)
            except Exception:
                _state["model"] = None
            _state["loaded"] = True
        return _state["model"]


def verdict_for(score: float) -> str:
    if score >= 60:
        return "LIKELY FAKE"
    if score >= 30:
        return "SUSPICIOUS"
    return "LOOKS LEGIT"


def ai_risk(ai: dict) -> float:
    """Turn an AI verdict + confidence into a 0-100 risk number."""
    conf = max(0, min(100, int(ai.get("confidence", 50))))
    verdict = ai.get("verdict", "suspicious")
    if verdict == "fake":
        return float(conf)
    if verdict == "legit":
        return float(100 - conf)
    return 50.0


def blend(local_score: float, ai: dict | None) -> float:
    """Final score: 35% local checks + 65% AI risk (local only if no AI result)."""
    if not ai:
        return round(local_score, 1)
    return round(0.35 * local_score + 0.65 * ai_risk(ai), 1)


def check(text: str, email: str = "", url: str = "") -> dict:
    """Local screening: rules + ML model, averaged 50:50 (rules only if no model)."""
    rule_score, reasons = rules.analyze(text, email, url)
    model = get_model()
    if model is not None:
        ml_score = ml.fake_probability(model, text) * 100
        score = 0.5 * ml_score + 0.5 * rule_score
    else:
        ml_score, score = None, float(rule_score)
    return {"verdict": verdict_for(score), "score": round(score, 1),
            "ml_score": None if ml_score is None else round(ml_score, 1),
            "rule_score": rule_score, "reasons": reasons}
