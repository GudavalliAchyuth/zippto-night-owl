"""Official answers, short analytical readings and links to the underlying aggregate outputs."""

import json
import math
import re
import pandas as pd
from src.metrics_chat import (
    ROOT,
    DASH,
    csv,
    money,
    check,
    normalize,
    cube,
    select,
    parse_filters,
    describe,
)

TITLES = json.loads((DASH / "questions.json").read_text())
SHORT = [
    "Cleaned deliveries",
    "Net GMV ranking",
    "Night share",
    "Basket value",
    "On time",
    "Margin per order",
    "Worst city",
    "Night repeat",
    "Refund rate",
    "Duplicates",
    "UTC rows",
    "Experiment lift",
]
TIPS = [
    "All 16 weeks. One row per real delivered order after removing test records and duplicate events.",
    "Ranked by GMV less matched refunds. Discounts are a separate input to the contribution calculation.",
    "29,343 night deliveries out of 173,726 after launch. Night ends at 04:00 IST, exclusive.",
    "Gross merchandise value divided by orders, before discounts and refunds.",
    "Delivery minutes must be at most the promised minutes. The promise is 15 minutes overnight and 10 during the day.",
    "Each night order earned ₹48.71 after variable costs and carried ₹70.23 of store cost. The full schedule includes empty shifts.",
    "Hyderabad lost most per order. Gurugram had the largest total night loss of ₹265,379.95.",
    "7,687 of 8,968 night buyers placed at least two orders. Repeat during the offer does not prove a lasting habit.",
    "Refunded rupees divided by gross GMV. Counting affected orders gives a different rate.",
    "1,133 exact copies and 2,558 normalized duplicates. The latter comprise 2,413 deliveries, 81 refunds and 64 cancellations.",
    "The count uses raw UTC timestamps before deduplication. Convert those to IST before classifying dates, weeks and hours.",
    "Include all 42,000 assignments. The 95% bootstrap interval for relative lift is 10.09% to 19.43%. Variable contribution fell ₹12.48 per assigned user.",
]


def card(title, value, note="", scope="Full study", source="", **extra):
    return dict(
        metric=title,
        value=value,
        note=note,
        scope=scope,
        rows=[],
        source=source,
        **extra,
    )


def pretty(x):
    if pd.isna(x):
        return "—"
    if isinstance(x, str):
        return x
    if x and abs(x) < 0.001:
        return f"{x:.3e}"
    if float(x).is_integer():
        return f"{x:,.0f}"
    return f"{x:,.4f}".rstrip("0").rstrip(".")


def table(frame):
    return [[str(k).replace("_", " ") for k in frame.columns]] + [
        [pretty(x) for x in row] for row in frame.itertuples(index=False, name=None)
    ]


def official(i):
    if not 1 <= i <= 12:
        raise ValueError("Choose Q1 through Q12.")
    df = csv("reports/Answer_Table")
    group = df[df.Question == f"Q{i}"]
    pairs = []
    for r in group.itertuples():
        if r.Unit == "City":
            v = r.Answer
        elif "INR" in r.Unit:
            v = money(float(r.Answer))
        elif r.Unit == "%":
            v = f"{float(r.Answer):.2f}%"
        elif r.Unit == "Orders per user":
            v = f"{float(r.Answer):.6f}"
        else:
            v = f"{float(r.Answer):,.0f}"
        pairs.append([r.Metric, v])
    headline = dict(zip(range(1, 13), [0, 0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 2]))[i]
    label, value = pairs[headline]
    result = card(
        f"Q{i} · " + label,
        value,
        TIPS[i - 1],
        TITLES[i - 1],
        "reports/Answer_Table.csv",
        sql=group.SQL_Query.iloc[0],
        qid=i,
    )
    if len(pairs) > 1:
        result["table"] = [["Metric", "Answer"], *pairs]
    return result


def question_id(t):
    match = re.search(
        r"\b(?:q|question|query|answer)\s*(?:no\.?|number|#)?\s*(\d+)\b", t
    )
    if match:
        return int(match[1])
    for i, title in enumerate(TITLES, 1):
        if re.sub("[^a-z0-9]", "", normalize(title)) == re.sub(
            "[^a-z0-9]", "", re.sub(r"^\d+\.\s*", "", t)
        ):
            return i
    return None


def data_card(
    path, title, headline, note="", scope="Post-launch · full selection", frame=None
):
    if frame is None:
        frame = csv(path)
    return card(title, headline, note, scope, path + ".csv", table=table(frame))


def report(name, *args, **kw):
    return data_card("data/processed/" + name, *args, **kw)


def scenario(t):
    f = parse_filters(t, {})
    if (
        "day" in t.split()
        or set(f) - {"city", "store_id", "period", "hour_band", "week"}
        or f["period"] != ["After launch"]
    ):
        raise ValueError(
            "This scenario models complete night shifts after launch. Choose a city, store or launch week, with both experiment groups."
        )
    f["hour_band"] = ["Night"]
    a = select(cube(), f)
    if a.empty:
        raise ValueError("No enabled store matches that selection.")
    n = a.orders.sum()
    v = (a.revenue.sum() - a.rider.sum() - a.packaging.sum()) / n
    fixed = a.fixed.sum()
    fee = 0
    volume = n
    change = re.search(r"(\d+(?:\.\d+)?)\s*(%|percent)", t)
    amount = re.search(
        r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:rupees|inr)", t
    )
    if change:
        pct = float(change[1]) / 100
        if check(
            "decrease|reduce|cut|lower|drop|fall|less|fewer|down|save|reduced|reduction|drops|falls",
            t,
        ):
            pct = -pct
        if check("fixed|store cost|overhead", t):
            fixed *= 1 + pct
        elif check("orders|volume|demand|growth", t):
            volume = round(n * (1 + pct))
        else:
            raise ValueError(
                "Specify a percentage change to order volume or fixed cost."
            )
    if amount:
        x = float(amount[1] or amount[2])
        if check("store night|per store|nightly cost", t):
            fixed = x * a.fixed.sum() / 2300
        elif check("rider|packaging", t):
            if check("to|is|at", t):
                v += (a.rider.sum() if "rider" in t else a.packaging.sum()) / n - x
            else:
                v += x if check("reduce|cut|lower|save", t) else -x
        elif check("fee|charge|extra|more|add", t):
            fee = (
                x - a.fees.sum() / n
                if check(
                    "flat|everyone|each customer|all customers|fee to|fee is|fee of|charge",
                    t,
                )
                and not check("more|extra|additional", t)
                else x
            )
            if check("reduce|cut|lower", t) and not check("to", t):
                fee = -x
        else:
            raise ValueError(
                "Specify a fee, rider cost, packaging cost or cost per store-night."
            )
    if check("what if|simulate|scenario", t) and not amount and not change:
        raise ValueError(
            "Include a change such as “add ₹10 per order” or “volume grows 20%”."
        )
    if fixed < 0 or volume <= 0 or not math.isfinite(fixed + volume + fee + v):
        raise ValueError("Use positive demand and nonnegative costs.")
    unit = v + fee
    cm = unit * volume - fixed
    required = math.ceil(fixed / unit) if unit > 0 else None
    pairs = [
        ["Projected deliveries", pretty(volume)],
        ["Projected contribution", money(cm)],
        ["Per delivery", money(cm / volume)],
        ["Variable per delivery", money(unit)],
        ["Fixed costs", money(fixed)],
        ["Store-nights", pretty(a.fixed.sum() / 2300)],
        ["Break-even deliveries", pretty(required) if required else "Unreachable"],
        [
            "Additional deliveries",
            pretty(max(0, required - volume)) if required else "—",
        ],
        [
            "Required growth",
            f"{max(0,required/volume-1)*100:.2f}%" if required else "—",
        ],
        ["Extra fee to break even", money(max(0, -cm / volume))],
        ["Fixed cost cut needed", f"{max(0,-cm/fixed)*100:.2f}%" if fixed else "—"],
    ]
    return card(
        "Night economics",
        (
            money(cm)
            if change or amount
            else (pretty(required) + " orders" if required else "No break-even")
        ),
        f"Change vs observed contribution {money(cm-(v*n-a.fixed.sum()))}. Holds demand and basket mix constant except for the changes shown. No price response is estimated.",
        describe(f),
        "Cost sheet and delivered orders",
        table=[["Measure", "Scenario"], *pairs],
    )


def experiment(t):
    f = parse_filters(t, {})
    if (
        set(f) - {"city", "week", "period", "hour_band", "experiment_group"}
        or f.get("hour_band", ["Night"]) != ["Night"]
        or f["period"] != ["After launch"]
    ):
        raise ValueError(
            "The waiver experiment measures post-launch night orders. Ask about daytime spillover separately."
        )
    assignment = csv("data/processed/experiment_city_assignment")
    scope = "All assigned users · night"
    if check("weekly|each week|over time", t):
        dim = "week"
    elif check("by city|each city|cities|which city", t):
        dim = "city"
    else:
        dim = None
    if dim or f.get("city") or f.get("week"):
        f.pop("experiment_group", None)
        f["hour_band"] = ["Night"]
        part = select(cube(), f)
        if part.empty:
            raise ValueError("No matching experiment data.")
        rows = []
        for label, p in (part.groupby(dim) if dim else [("Selection", part)]):
            cities = [label] if dim == "city" else f.get("city", assignment.city)
            n = assignment[assignment.city.isin(cities)][
                ["control", "free_delivery"]
            ].sum()
            rates = p.groupby("experiment_group").orders.sum() / n
            rows.append(
                [
                    str(label),
                    f"{rates.control:.5f}",
                    f"{rates.free_delivery:.5f}",
                    f"{100*(rates.free_delivery/rates.control-1):.2f}%",
                ]
            )
        return card(
            "Experiment · orders per assigned user",
            rows[0][-1] if len(rows) == 1 else "Frequency lift",
            "Free minus control, relative to control. Includes zero buyers. Subgroups are descriptive. No subgroup confidence interval was estimated.",
            describe(f),
            "experiment_city_assignment.csv + delivered orders",
            table=[[dim or "Scope", "Control", "Free", "Lift"], *rows],
        )
    if check(
        "assignment|assigned users|sample size|randomization|randomisation|randomized|balanced|balance|srm|validity|mismatch",
        t,
    ):
        return report(
            "experiment_randomization_summary",
            "Assignment checks",
            "42,000 users",
            "20,902 control and 21,098 free. Split p = 0.339 and city mix p = 0.492. Baseline absolute standardized differences stay below 0.031. No major measured imbalance, but balance cannot prove randomization.",
            scope,
        )
    if check("novelty|fade|decay|wear off|lasted|sustainable|early|late period", t):
        return report(
            "experiment_weekly_frequency",
            "Frequency lift weakened",
            "22.37% → 7.46%",
            "First four weeks vs last four. The absolute treatment difference shrank by 0.0477 orders per assigned user (95% CI −0.0637 to −0.0317, p = 5.47e−9). No post-withdrawal observation.",
            scope,
        )
    if check("retention|retained|habit|loyalty", t):
        return report(
            "experiment_retention_summary",
            "Early buyers returning in weeks 5–8",
            "77.54% vs 78.88%",
            "Control vs free, conditional on an early order. This does not identify a lasting habit after fees return.",
            scope,
        )
    if check(
        "bootstrap|confidence|significance|significant|p value|statistical|hypothesis|interval|welch|holm|uncertainty",
        t,
    ):
        if "aov" in t or "basket" in t:
            return data_card(
                "data/dashboard/aov_check",
                "Basket value · free minus control",
                "+₹0.99",
                "Customer bootstrap interval −₹4.31 to ₹6.68. The delta method below also finds no clear change (p = 0.708).",
                scope,
            )
        if "bootstrap" in t:
            return report(
                "experiment_bootstrap_summary",
                "Customer bootstrap",
                "95% intervals",
                "Resample users within assignment groups so repeated orders remain together. Lift is expressed in percent.",
                scope,
            )
        return report(
            "experiment_statistical_evidence",
            "Individual 95% intervals · Holm-adjusted tests",
            "Frequency rose, conversion uncertain",
            "Conversion +0.353 percentage points (p = 0.377). Frequency +0.09658 [0.06696, 0.12619]. Variable contribution −₹12.48 [−₹14.16, −₹10.80]. Both latter p-values are below 0.001. Proportions use z-tests and means use Welch tests.",
            scope,
        )
    if check(
        "incremental|subsidy|subsidies|waived|worth|cost of free|promotion cost|financial impact|lost|give up",
        t,
    ):
        return report(
            "experiment_incremental_summary",
            "Estimated incremental variable contribution",
            "−₹263,248",
            "About 2,038 extra orders. Gross waived fees of ₹393,850 overstate the incremental loss because some orders would never have happened at ₹25. Control variable contribution per assigned user is the counterfactual.",
            scope,
        )
    if check("break even|breakeven|minimum fee|maximum waiver", t):
        return report(
            "experiment_break_even",
            "Match control variable contribution",
            "22,820 free orders",
            "Another 7,066 orders needed at current unit economics. Alternatively collect ₹16.71 per order if volume holds. Price response is unknown.",
            scope,
        )
    return report(
        "experiment_comparison",
        "Free delivery vs control",
        "+14.85% frequency",
        "0.746706 vs 0.650129 night orders per assigned user (95% relative lift 10.09% to 19.43%). Conversion changed by +0.35 pp, AOV by +₹0.99 and variable contribution by −₹12.48 per user. Do not extend the blanket waiver.",
        scope,
    )
