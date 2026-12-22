from pathlib import Path

import pytest

from kap_agent.ui.dashboard_data import load_fund_usage, load_ipos

DB = Path(__file__).resolve().parents[1] / "data" / "processed" / "kap.db"
pytestmark = pytest.mark.skipif(not DB.exists(), reason="local database not built")


def test_ipos_one_row_per_company_with_millions():
    df = load_ipos(DB)
    assert df["ticker"].is_unique
    row = df[df["ticker"] == "BALSU"].iloc[0]
    assert row["offering_size_m"] == pytest.approx(row["offering_size_try"] / 1e6)


def test_fund_usage_labels_and_status():
    df = load_fund_usage(DB)
    assert set(df["status"]) <= {"verified", "unverified"}
    assert df["label"].notna().all()
    assert df["pct"].between(0, 100).all()
