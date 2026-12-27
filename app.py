"""Streamlit entry point. Keep the original page URLs for shared links."""
import streamlit as st

pages = [
    st.Page("src/overview.py", title="Executive Overview", default=True),
    st.Page("pages/01_Night_Operations.py", title="Night Operations", url_path="Night_Operations"),
    st.Page("pages/02_AB_Experiment.py", title="A/B Experiment", url_path="AB_Experiment"),
    st.Page("pages/03_Customer_Analytics.py", title="Customer Analytics", url_path="Customer_Analytics"),
    st.Page("pages/04_Answers_and_Quality.py", title="Answers and Quality", url_path="Answers_and_Quality"),
    st.Page("pages/05_Demand_and_Behaviour.py", title="Demand and Behaviour", url_path="Demand_and_Behaviour"),
]
st.navigation(pages).run()
