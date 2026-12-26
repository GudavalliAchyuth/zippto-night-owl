from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

DASHBOARD = ROOT / "data" / "dashboard"

PROCESSED = ROOT / "data" / "processed"

REPORTS = ROOT / "reports"


@st.cache_data
def load_dashboard_orders():

    return pd.read_parquet(

        DASHBOARD / "dashboard_orders.parquet"

    )


@st.cache_data
def load_store_nights():

    return pd.read_parquet(

        DASHBOARD / "store_nights.parquet"

    )


@st.cache_data
def load_repeat_summary():

    return pd.read_csv(

        DASHBOARD / "overall_repeat_summary.csv"

    )


@st.cache_data
def load_processed(filename):

    return pd.read_csv(

        PROCESSED / filename

    )


@st.cache_data
def load_report(filename):

    return pd.read_csv(

        REPORTS / filename

    )
