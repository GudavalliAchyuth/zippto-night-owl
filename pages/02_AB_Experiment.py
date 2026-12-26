from src.chat import floating_chat
import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard_data import load_processed, DASHBOARD

from src.dashboard_utils import (
    COLORS,
    load_css,
    indian_number,
    format_currency,
    dashboard_header,
    style_chart
)


st.set_page_config(
    page_title="A/B Experiment | Zippto",
    page_icon="🧪",
    layout="wide"
)

load_css()
floating_chat()

dashboard_header(
    "A/B Experiment Analysis",
    "Free delivery versus paid delivery"
)

st.caption(
    "Full eight-week randomized experiment. "
    "Customer-level statistical results are not "
    "affected by operational dashboard filters."
)


# Load verified experiment results

summary = load_processed(
    "experiment_summary.csv"
).set_index("experiment_group")

profitability = load_processed(
    "experiment_profitability.csv"
).set_index("experiment_group")

weekly = load_processed(
    "experiment_weekly_frequency.csv"
)

evidence = load_processed(
    "experiment_statistical_evidence.csv"
)

incremental = load_processed(
    "experiment_incremental_summary.csv"
).set_index("Metric")["Value"]

break_even = load_processed(
    "experiment_break_even.csv"
).set_index("Metric")["Value"]

randomization = load_processed(
    "experiment_randomization_summary.csv"
)

control = summary.loc["control"]

free = summary.loc["free_delivery"]

frequency_lift = (
    free["Orders_Per_Assigned_User"] /
    control["Orders_Per_Assigned_User"] - 1
) * 100

contribution_change = incremental[
    "Incremental Variable Contribution"
]


# Experiment KPI cards

st.subheader("Experiment Overview")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Assigned Customers",
    indian_number(
        summary["Assigned_Customers"].sum()
    )
)

c2.metric(
    "Control Customers",
    indian_number(control["Assigned_Customers"])
)

c3.metric(
    "Free Delivery Customers",
    indian_number(free["Assigned_Customers"])
)

c4, c5, c6 = st.columns(3)

c4.metric(
    "Frequency Lift",
    f"{frequency_lift:.2f}%"
)

c5.metric(
    "Estimated Incremental Orders",
    indian_number(
        incremental["Estimated Incremental Orders"]
    )
)

c6.metric(
    "Incremental Variable Contribution",
    format_currency(contribution_change)
)

if contribution_change < 0:

    st.warning(
        "Free delivery increased order frequency "
        "but reduced variable contribution."
    )

else:

    st.success(
        "Free delivery generated positive "
        "incremental variable contribution."
    )


# Randomization checks

st.divider()
st.subheader("Experiment Validity")

st.dataframe(
    randomization,
    hide_index=True,
    width="stretch"
)

st.caption(
    "Balance checks found no strong evidence of "
    "assignment imbalance. This does not prove "
    "that all possible confounders are absent."
)


# Customer behaviour comparison

st.divider()
st.subheader("Customer Behaviour")

comparison = summary.reset_index()

comparison["Group"] = comparison[
    "experiment_group"
].map({
    "control": "Control",
    "free_delivery": "Free Delivery"
})

group_colors = {
    "Control": COLORS["control"],
    "Free Delivery": COLORS["free_delivery"]
}

metrics = [
    (
        "Conversion_Rate",
        "Night Conversion Rate (%)"
    ),
    (
        "Orders_Per_Assigned_User",
        "Orders per Assigned Customer"
    ),
    (
        "Repeat_Rate",
        "Repeat Rate Among Night Customers (%)"
    ),
    (
        "AOV",
        "Average Order Value (INR)"
    )
]

for i in range(0, len(metrics), 2):

    columns = st.columns(2)

    for column, metric in zip(
        columns,
        metrics[i:i+2]
    ):

        field, title = metric

        with column:

            fig = px.bar(
                comparison,
                x="Group",
                y=field,
                color="Group",
                color_discrete_map=group_colors,
                text_auto=".2f",
                title=title
            )

            fig.update_traces(
                textposition="outside",
                cliponaxis=False
            )

            fig.update_layout(
                showlegend=False,
                xaxis_title="Experiment Group",
                yaxis_title=title
            )

            st.plotly_chart(
                style_chart(fig),
                width="stretch"
            )

st.caption(
    "Repeat rate and AOV among active customers "
    "are descriptive comparisons. Assigned-user "
    "metrics retain the randomized comparison."
)


# Financial impact

st.divider()
st.subheader("Financial Impact of Free Delivery")

financial = profitability.reset_index()

financial["Group"] = financial[
    "experiment_group"
].map({
    "control": "Control",
    "free_delivery": "Free Delivery"
})

left, right = st.columns(2)

with left:

    fig = px.bar(
        financial,
        x="Group",
        y="Variable_Contribution_Per_User",
        color="Group",
        color_discrete_map=group_colors,
        text_auto=".2f",
        title="Variable Contribution per Assigned User"
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    fig.update_layout(
        showlegend=False,
        yaxis_title="Contribution (INR)"
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )

with right:

    fig = px.bar(
        financial,
        x="Group",
        y="Margin_Per_Order",
        color="Group",
        color_discrete_map=group_colors,
        text_auto=".2f",
        title="Allocated Contribution Margin per Order"
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False
    )

    fig.update_layout(
        showlegend=False,
        yaxis_title="Margin per Order (INR)"
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )


# Incremental contribution comparison

incremental_chart = pd.DataFrame({
    "Scenario": [
        "Expected Without Promotion",
        "Actual With Promotion"
    ],
    "Contribution": [
        incremental["Expected Variable Contribution"],
        incremental["Actual Variable Contribution"]
    ]
})

fig = px.bar(
    incremental_chart,
    x="Scenario",
    y="Contribution",
    text_auto=",.0f",
    title="Estimated Promotion Financial Impact"
)

fig.update_traces(
    marker_color=[
        COLORS["control"],
        COLORS["negative"]
    ],
    textposition="outside",
    cliponaxis=False
)

fig.update_yaxes(
    title="Variable Contribution (INR)"
)

st.plotly_chart(
    style_chart(fig),
    width="stretch"
)

st.caption(
    "The counterfactual is estimated using the "
    "control group's average contribution per "
    "assigned customer, scaled to the treatment "
    "group size."
)


# Statistical evidence

st.divider()
st.subheader("Statistical Significance")

display_evidence = evidence.copy()

for column in [
    "P_Value",
    "Adjusted_P_Value"
]:

    if column in display_evidence.columns:

        display_evidence[column] = (
            display_evidence[column].apply(
                lambda value: f"{value:.3e}"
            )
        )

st.dataframe(
    display_evidence,
    hide_index=True,
    width="stretch"
)

st.caption(
    "Customer-level tests with Holm correction "
    "for multiple comparisons. Confidence intervals "
    "are individual 95% intervals."
)

financial_evidence = evidence[
    evidence["Metric"].isin([
        "GMV",
        "Net_Revenue",
        "Variable_Contribution",
        "Contribution_Margin"
    ])
].copy()

if not financial_evidence.empty:

    financial_evidence["Upper_Error"] = (
        financial_evidence["CI_Upper"] -
        financial_evidence["Difference"]
    ).clip(lower=0)

    financial_evidence["Lower_Error"] = (
        financial_evidence["Difference"] -
        financial_evidence["CI_Lower"]
    ).clip(lower=0)

    financial_evidence["Metric"] = (
        financial_evidence["Metric"]
        .str.replace("_", " ")
    )

    fig = px.scatter(
        financial_evidence,
        x="Difference",
        y="Metric",
        error_x="Upper_Error",
        error_x_minus="Lower_Error",
        title="Financial Treatment Effects — 95% CI"
    )

    fig.add_vline(
        x=0,
        line_dash="dash",
        line_color=COLORS["neutral"]
    )

    fig.update_traces(
        marker_size=11,
        marker_color=COLORS["night"]
    )

    fig.update_xaxes(
        title="Free Delivery − Control (INR per assigned user)"
    )

    st.plotly_chart(
        style_chart(fig),
        width="stretch"
    )


# Novelty effect

st.divider()
st.subheader("Novelty Effect")

fig = px.line(
    weekly,
    x="Launch_Week",
    y="Percentage_Lift",
    markers=True,
    title="Weekly Free Delivery Frequency Lift"
)

fig.update_traces(
    line_color=COLORS["night"],
    line_width=3
)

fig.add_hline(
    y=0,
    line_dash="dash",
    line_color=COLORS["neutral"]
)

fig.update_xaxes(
    title="Launch Week",
    dtick=1
)

fig.update_yaxes(
    title="Frequency Lift (%)"
)

st.plotly_chart(
    style_chart(fig),
    width="stretch"
)

first_week = weekly.loc[
    weekly["Launch_Week"] == 1,
    "Percentage_Lift"
].iloc[0]

last_week = weekly.loc[
    weekly["Launch_Week"] == 8,
    "Percentage_Lift"
].iloc[0]

c1, c2, c3 = st.columns(3)

c1.metric(
    "Week 1 Lift",
    f"{first_week:.2f}%"
)

c2.metric(
    "Week 8 Lift",
    f"{last_week:.2f}%"
)

c3.metric(
    "Change in Lift",
    f"{last_week-first_week:.2f} pp"
)

st.caption(
    "The declining treatment effect suggests novelty "
    "decay. It does not establish whether customers "
    "would retain the habit after removing the promotion."
)


# Promotion break-even

st.divider()
st.subheader("Promotion Break-Even")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Required Orders",
    indian_number(
        break_even["Required Break-Even Orders"]
    )
)

c2.metric(
    "Additional Orders",
    indian_number(
        break_even["Additional Orders Required"]
    )
)

c3.metric(
    "Required Lift",
    f"{break_even['Required Lift Compared with Control (%)']:.2f}%"
)

c4, c5, c6 = st.columns(3)

c4.metric(
    "Current Lift",
    f"{frequency_lift:.2f}%"
)

c5.metric(
    "Estimated Break-Even Fee",
    format_currency(
        break_even["Required Delivery Fee per Order"]
    )
)

c6.metric(
    "Estimated Maximum Fee Waiver",
    format_currency(
        break_even["Maximum Estimated Fee Waiver"]
    )
)

st.caption(
    "Promotion break-even means matching the "
    "control group's variable contribution. "
    "Fee estimates assume unchanged demand and costs."
)


# Business recommendation

st.divider()
st.subheader("Business Recommendation")

st.warning(
    "Do not expand blanket free delivery. "
    "Test targeted incentives and partial delivery "
    "fee discounts while monitoring incremental "
    "variable contribution."
)

st.download_button(
    "Download Statistical Evidence",
    evidence.to_csv(index=False),
    file_name="zippto_experiment_evidence.csv",
    mime="text/csv"
)

st.caption(
    "Zippto Night Owl | A/B Experiment Analysis"
)
st.subheader('How much changed per basket?')
aov_test = pd.read_csv(DASHBOARD/'aov_check.csv').iloc[0]
st.metric('AOV gap · customer-level delta method', f"₹{aov_test.gap:.2f}")
st.caption(f"95% interval ₹{aov_test.lower:.2f} to ₹{aov_test.upper:.2f} · exploratory p = {aov_test.p:.3f}")
st.write('Night AOV rose by ₹0.99. The customer bootstrap 95% interval runs from −₹4.31 to +₹6.68, so the data allow either direction. Basket size is conditional on purchasing.')
st.caption('Orders per assigned user rose 22.37% in weeks 1–4 and 7.46% in weeks 5–8 relative to control. The change in the absolute treatment effect was −0.0477 orders per user (95% CI −0.0637 to −0.0317, p = 5.47e−9). This is consistent with novelty. The offer was still active.')
