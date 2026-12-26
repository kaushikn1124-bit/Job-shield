"""Rule-based red-flag checks for job / internship postings."""
import re
from urllib.parse import urlparse

FREE_EMAIL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com",
              "rediffmail.com", "proton.me", "protonmail.com"}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rb.gy"}
SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".work", ".buzz", ".icu")

# (label, regex, points)
RULES = [
    ("Asks you to pay money (fee / deposit / kit)",
     r"\b(registration|security|training|processing|joining|kit|refundable)\s+(fee|deposit|amount|charges?)\b", 30),
    ("Asks for sensitive info upfront (ID, bank, OTP)",
     r"\b(aadhaar|aadhar|pan card|bank account|otp|passport|ssn|card number|cvv)\b", 25),
    ("Contact only via WhatsApp / Telegram",
     r"\b(whatsapp|telegram|signal)\b", 15),
    ("No interview / guaranteed selection",
     r"\b(no interview|without interview|directly selected|instant(ly)? (hired|selected|joining)|guaranteed (job|placement|selection))\b", 20),
    ("Unrealistic earnings claim",
     r"\b(earn|income)\b[^.]{0,40}\b(per day|daily|per week|per hour)\b|\bearn (lakhs?|thousands?)\b|\bget rich\b", 20),
    ("Urgency / pressure tactics",
     r"\b(apply immediately|limited (seats|slots|vacancies)|urgent(ly)? hiring|hurry|last chance|today only)\b", 10),
    ("'Too easy' work claims",
     r"\b(no experience (needed|required)|no skills? (needed|required)|simple (typing|data entry)|copy[- ]paste)\b", 10),
    ("Excessive hype punctuation", r"!{3,}", 5),
]


def analyze(text: str, email: str = "", url: str = ""):
    """Return (score 0-100, list of reasons)."""
    score, reasons = 0, []
    low = text.lower()

    for label, pattern, pts in RULES:
        if re.search(pattern, low):
            score += pts
            reasons.append(f"{label} (+{pts})")

    if len(text.split()) < 40:
        score += 10
        reasons.append("Very short / vague description (+10)")

    email = email.strip().lower()
    if "@" in email:
        domain = email.split("@")[-1]
        if domain in FREE_EMAIL:
            score += 15
            reasons.append(f"Recruiter uses a free email domain: {domain} (+15)")

    url = url.strip()
    if url:
        parsed = urlparse(url if "//" in url else "//" + url)
        host = (parsed.hostname or "").lower()
        if host in SHORTENERS:
            score += 15
            reasons.append("Link is a URL shortener (+15)")
        if host.endswith(SUSPICIOUS_TLDS):
            score += 10
            reasons.append(f"Suspicious domain ending: {host} (+10)")
        if parsed.scheme == "http":
            score += 5
            reasons.append("Link is not HTTPS (+5)")

    return min(score, 100), reasons
