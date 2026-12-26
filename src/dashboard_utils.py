from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

COLORS = {
    "day": "#38BDF8",
    "night": "#818CF8",
    "control": "#60A5FA",
    "free_delivery": "#34D399",
    "positive": "#34D399",
    "negative": "#F87171",
    "neutral": "#94A3B8"
}


def load_css():

    css_path = ROOT / "assets" / "style.css"

    if css_path.exists():

        st.markdown(
            f"<style>{css_path.read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True
        )


def indian_number(value, decimals=0):

    negative = value < 0

    formatted = f"{abs(value):.{decimals}f}"

    parts = formatted.split(".")

    integer = parts[0]

    if len(integer) > 3:

        last_three = integer[-3:]

        remaining = integer[:-3]

        groups = []

        while remaining:

            groups.insert(0, remaining[-2:])

            remaining = remaining[:-2]

        integer = ",".join(groups + [last_three])

    if decimals > 0:

        integer += "." + parts[1]

    return ("-" if negative else "") + integer


def format_currency(value, decimals=2):

    sign = "-" if value < 0 else ""

    return sign + "₹" + indian_number(abs(value), decimals)


def safe_divide(numerator, denominator):

    if denominator == 0:

        return 0

    return numerator / denominator


def dashboard_header(title, subtitle):

    st.markdown(
        f"""
        <div class="dashboard-header">
            <div class="dashboard-title">{title}</div>
            <div class="dashboard-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def style_chart(fig, height=380):

    fig.update_layout(

        template="plotly_dark",

        paper_bgcolor="#151F32",

        plot_bgcolor="#151F32",

        font=dict(
            family="Arial",
            color="#F1F5F9",
            size=12
        ),

        height=height,

        margin=dict(
            l=35,
            r=25,
            t=55,
            b=35
        ),

        legend=dict(
            orientation="h",
            y=-0.18
        ),

        hoverlabel=dict(
            bgcolor="#1E293B",
            font_color="#FFFFFF"
        )

    )

    fig.update_xaxes(
        gridcolor="#263247"
    )

    fig.update_yaxes(
        gridcolor="#263247"
    )

    return fig
