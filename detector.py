"""Combines the ML model and the rule engine into one verdict."""
import model as ml
import rules

_model = ml.load()


def check(text: str, email: str = "", url: str = ""):
    rule_score, reasons = rules.analyze(text, email, url)

    if _model is not None:
        ml_score = ml.fake_probability(_model, text) * 100
        final = 0.5 * ml_score + 0.5 * rule_score
    else:
        ml_score, final = None, float(rule_score)

    if final >= 60:
        verdict = "LIKELY FAKE"
    elif final >= 30:
        verdict = "SUSPICIOUS"
    else:
        verdict = "LOOKS LEGIT"

    return {"verdict": verdict, "score": round(final, 1),
            "ml_score": None if ml_score is None else round(ml_score, 1),
            "rule_score": rule_score, "reasons": reasons}
