"""Streamlit AppTest smoke tests: each page renders without an exception."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
DB = Path(__file__).resolve().parents[1] / "data" / "processed" / "kap.db"


@pytest.mark.parametrize("page", ["Home.py", "pages/2_About.py"])
def test_page_renders(page):
    at = AppTest.from_file(str(APP / page), default_timeout=60).run()
    assert not at.exception
    assert any(
        "not investment advice" in c.value or "yatırım tavsiyesi" in c.value for c in at.caption
    )


@pytest.mark.skipif(not DB.exists(), reason="local database not built")
def test_dashboard_renders():
    at = AppTest.from_file(str(APP / "pages/1_Dashboard.py"), default_timeout=60).run()
    assert not at.exception


def test_example_button_shows_cached_answer():
    at = AppTest.from_file(str(APP / "Home.py"), default_timeout=60).run()
    example = at.sidebar.button[0]
    example.click().run()
    assert not at.exception
    assert any("Pre-computed" in c.value for c in at.caption)
