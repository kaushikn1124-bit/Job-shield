from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest


def test_streamlit_app_scores_a_scam():
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "streamlit_app.py"), default_timeout=30).run()
    at.text_area[0].set_value("Earn 5000 per day. Pay registration fee. WhatsApp only. No interview. Send Aadhaar.").run()
    at.button[0].click().run()
    assert not at.exception
    assert any("LIKELY FAKE" in s.value or "SUSPICIOUS" in s.value for s in at.subheader)
