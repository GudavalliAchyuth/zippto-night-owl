import streamlit as st


def sidebar_filters(data, night_only=False):

    st.sidebar.title("🌙 Zippto Night Owl")

    st.sidebar.caption(
        "Business Intelligence & Decision Support"
    )

    st.sidebar.divider()

    st.sidebar.subheader("Dashboard Filters")

    cities = sorted(
        data["city"].unique().tolist()
    )

    groups = sorted(
        data["experiment_group"].unique().tolist()
    )

    weeks = sorted(
        data["launch_week"].unique().tolist()
    )

    selected_cities = st.sidebar.multiselect(

        "City",

        cities,

        default=cities,

        key="filter_cities"

    )

    if night_only:
        selected_band = "Night"
        st.sidebar.caption("Hour band · Night only")
    else:
        selected_band = st.sidebar.selectbox(
            "Hour Band", ["All Hours", "Day", "Night"], key="filter_hour_band"
        )

    selected_weeks = st.sidebar.multiselect(

        "Launch Week",

        weeks,

        default=weeks,

        format_func=lambda week: f"Week {week}",

        key="filter_weeks"

    )

    selected_groups = st.sidebar.multiselect(

        "Experiment Group",

        groups,

        default=groups,

        format_func=lambda group: group.replace(
            "_", " "
        ).title(),

        key="filter_groups"

    )

    st.sidebar.divider()

    st.sidebar.caption(
        "Post-launch: 28 Sep – 22 Nov 2026"
    )

    st.sidebar.caption(
        "All timestamps are in IST."
    )

    return {

        "cities": selected_cities,

        "hour_band": selected_band,

        "weeks": selected_weeks,

        "groups": selected_groups

    }


def apply_filters(data, filters):

    filtered = data[

        data["city"].isin(filters["cities"]) &

        data["launch_week"].isin(filters["weeks"]) &

        data["experiment_group"].isin(filters["groups"])

    ].copy()

    if filters["hour_band"] != "All Hours":

        filtered = filtered[

            filtered["hour_band"] == filters["hour_band"]

        ]

    return filtered
