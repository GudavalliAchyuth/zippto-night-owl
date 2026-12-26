import pandas as pd
import streamlit as st
from src.dashboard_data import DASHBOARD
from src.dashboard_utils import indian_number


@st.cache_data
def histograms():
    return pd.read_parquet(DASHBOARD / 'frequencies.parquet')


def distribution(data, filters):
    mask = sum(1 << (int(w)-1) for w in filters['weeks'])
    selected = data[data.city.isin(filters['cities']) & data.arm.isin(filters['groups'])
                    & (data.band == filters['hour_band']) & (data['mask'] == mask)]
    return selected[['1','2','3','4','5','6+']].sum()


def engagement(filters, chart=False):
    counts = distribution(histograms(), filters)
    customers = counts.sum()
    repeats = customers - counts['1']
    a, b, c = st.columns(3)
    a.metric('Customers', indian_number(customers))
    b.metric('Repeat customers', indian_number(repeats))
    c.metric('Repeat rate', f'{100*repeats/customers:.2f}%' if customers else '—')
    st.caption(f"{filters['hour_band']} · Two or more deliveries among customers with at least one in the selection. Each customer counts once across weeks.")
    if chart:
        st.bar_chart(counts.rename('Customers'), x_label='Orders per customer', color='#818CF8')
