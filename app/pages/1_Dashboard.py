"""IPO dashboard: company table, charts and a two-company comparison (SQLite only)."""

from __future__ import annotations

import _bootstrap  # noqa: F401  (must run before kap_agent imports)
import pandas as pd
import plotly.express as px
import streamlit as st

from kap_agent.config import load_settings
from kap_agent.ui.dashboard_data import load_fund_usage, load_ipos
from kap_agent.ui.layout import disclaimer, setup_page
from kap_agent.ui.paths import resolve
from kap_agent.ui.strings import t

NOTE = {
    "en": (
        "Empty cells mean the value is not in the database, never a guess. Fund-use "
        "percentages marked unverified were read from a scanned PDF by one reader only; a "
        "range is shown by its upper bound."
    ),
    "tr": (
        "Boş hücre, değerin veritabanında olmadığı anlamına gelir; tahmin edilmez. "
        "Doğrulanmamış fon kullanımı oranları taranmış PDF'den tek okuyucuyla alındı; "
        "aralıklar üst sınırıyla gösterilir."
    ),
}
COLS = {
    "ticker": "Ticker",
    "name": "Company",
    "sector": "Sector",
    "offer_price": "Offer price (TRY)",
    "offering_size_m": "Offering size (M TRY)",
    "free_float_ratio": "Free float (%)",
    "offering_start": "Offering start",
    "offering_end": "Offering end",
}
PALETTE = ["#1f4e79", "#c0504d", "#4f8a5b", "#d4a017", "#6b5b95", "#2a9d8f", "#8d6e63"]


@st.cache_data(show_spinner=False)
def load(db: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    from pathlib import Path

    return load_ipos(Path(db)), load_fund_usage(Path(db))


def fund_chart(df: pd.DataFrame):
    fig = px.bar(
        df,
        x="pct",
        y="ticker",
        color="label",
        orientation="h",
        pattern_shape="status",
        pattern_shape_map={"verified": "", "unverified": "/"},
        hover_data={"range": True, "status": True, "pct": False},
        labels={"pct": "% of proceeds", "ticker": "", "label": "Use"},
        color_discrete_sequence=PALETTE,
    )
    fig.update_layout(legend_title_text="", margin={"l": 0, "r": 0, "t": 10, "b": 0})
    return fig


def main() -> None:
    lang = setup_page(t("en", "dash_title"))
    st.title(t(lang, "dash_title"))
    disclaimer(lang)
    st.caption(NOTE[lang])

    ipos, funds = load(str(resolve(load_settings().db_path)))

    sectors = sorted(ipos["sector"].dropna().unique())
    chosen = st.multiselect("Sector", sectors)
    view = ipos[ipos["sector"].isin(chosen)] if chosen else ipos
    st.dataframe(
        view[list(COLS)].rename(columns=COLS),
        hide_index=True,
        use_container_width=True,
        column_config={
            "Offer price (TRY)": st.column_config.NumberColumn(format="%.2f"),
            "Offering size (M TRY)": st.column_config.NumberColumn(format="%.1f"),
            "Free float (%)": st.column_config.NumberColumn(format="%.2f"),
        },
    )

    left, right = st.columns(2)
    sized = view.dropna(subset=["offering_size_m"])
    with left:
        st.subheader("Offering size (M TRY)")
        fig = px.bar(
            sized, x="ticker", y="offering_size_m", labels={"ticker": "", "offering_size_m": ""}
        )
        fig.update_traces(marker_color=PALETTE[0])
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("Free float (%)")
        floats = view.dropna(subset=["free_float_ratio"])
        fig = px.bar(
            floats, x="ticker", y="free_float_ratio", labels={"ticker": "", "free_float_ratio": ""}
        )
        fig.update_traces(marker_color=PALETTE[2])
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Use of proceeds (hatched = unverified)")
    st.plotly_chart(
        fund_chart(funds[funds["ticker"].isin(view["ticker"])]), use_container_width=True
    )

    st.subheader("Compare two companies")
    tickers = list(ipos["ticker"])
    a_col, b_col = st.columns(2)
    a = a_col.selectbox("Company A", tickers, index=0)
    b = b_col.selectbox("Company B", tickers, index=min(1, len(tickers) - 1))
    for col, tick in ((a_col, a), (b_col, b)):
        row = ipos[ipos["ticker"] == tick].iloc[0]
        with col:
            st.markdown(f"**{row['name']}**")
            st.metric("Offering size (M TRY)", _fmt(row["offering_size_m"], "{:,.1f}"))
            st.metric("Free float (%)", _fmt(row["free_float_ratio"], "{:.2f}"))
            st.metric("Offer price (TRY)", _fmt(row["offer_price"], "{:.2f}"))
            own = funds[funds["ticker"] == tick][["label", "range", "status"]]
            if own.empty:
                st.caption("No fund-use rows in the database.")
            else:
                st.dataframe(
                    own.rename(columns={"label": "Use", "range": "Share", "status": "Status"}),
                    hide_index=True,
                    use_container_width=True,
                )


def _fmt(value: object, pattern: str) -> str:
    return "–" if pd.isna(value) else pattern.format(value)


main()
