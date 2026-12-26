import pytest
from jobshield import rules

LONG = " ".join(["word"] * 60)


@pytest.mark.parametrize("text,fragment", [
    ("Pay a refundable registration fee of 999", "pay money"),
    ("Send your Aadhaar and OTP to confirm", "sensitive"),
    ("Contact us on WhatsApp", "WhatsApp"),
    ("Directly selected without interview", "interview"),
    ("Earn 5000 per day from home", "earnings"),
    ("Apply immediately, limited slots", "Urgency"),
    ("No experience required, simple typing work", "too easy"),
    ("Join now!!!", "hype"),
])
def test_each_rule_fires(text, fragment):
    score, reasons = rules.analyze(text + " " + LONG)
    assert score > 0
    assert any(fragment.lower() in r.lower() for r in reasons)


def test_clean_long_text_scores_zero():
    assert rules.analyze(LONG) == (0, [])


def test_short_text_penalty():
    score, reasons = rules.analyze("Hiring a developer")
    assert score == 10 and "short" in reasons[0].lower()


def test_free_email_and_link_checks():
    score, _ = rules.analyze(LONG, email="hr@gmail.com", url="http://bit.ly/x")
    assert score == 15 + 15 + 5  # free email + shortener + http


def test_suspicious_tld():
    score, reasons = rules.analyze(LONG, url="https://jobs.example.xyz")
    assert score == 10 and "xyz" in reasons[0]


def test_score_is_capped_at_100():
    text = ("Pay registration fee. Send Aadhaar and OTP. WhatsApp only. No interview. "
            "Earn 5000 per day. Apply immediately. No experience required!!! ")
    assert rules.analyze(text, "a@gmail.com", "http://bit.ly/a")[0] == 100


def test_known_scam_score():
    text = "Earn 5000 per day from home! Pay registration fee 500. WhatsApp us now!!!"
    assert rules.analyze(text, "a@gmail.com")[0] == 95
