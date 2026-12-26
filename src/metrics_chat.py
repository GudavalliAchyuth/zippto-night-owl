"""Deterministic calculations on the published aggregate cube."""

from functools import lru_cache
from pathlib import Path
import re
import calendar
import pandas as pd
from src.engagement import distribution

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "data/dashboard"
CITIES = ["Bengaluru", "Mumbai", "Hyderabad", "Gurugram"]
ARMS = ["control", "free_delivery"]
BANDS = ["Night", "Day"]


@lru_cache(maxsize=1)
def cube():
    data = pd.read_parquet(DASH / "chat_metrics.parquet")
    data["period"] = data.week.gt(0).map({True: "After launch", False: "Before launch"})
    data["weekday"] = data.date.dt.day_name()
    data["month"] = data.date.dt.month_name()
    data["date"] = data.date.dt.strftime("%Y-%m-%d")
    return data


@lru_cache(maxsize=120)
def csv(name):
    return pd.read_csv(ROOT / (name + ".csv"))


def money(x):
    return ("−" if x < 0 else "") + f"₹{abs(x):,.2f}"


def fmt(label, x):
    if pd.isna(x):
        return "—"
    if label in [
        "Orders",
        "Customers",
        "Repeat buyers",
        "Single buyers",
        "Stores",
        "Late orders",
        "On time orders",
        "Refunded orders",
    ]:
        return f"{x:,.0f}"
    if label in [
        "Conversion",
        "Order share",
        "Night share",
        "Repeat rate",
        "Refund rate",
        "On time",
        "Late rate",
        "Discount rate",
        "Refunded order rate",
        "Margin rate",
    ]:
        return f"{x:.2f}%"
    if label in ["Delivery time", "Promise", "Delay"]:
        return f"{x:.2f} min"
    if label in ["Orders per assigned user", "Orders per buyer"]:
        return f"{x:.4f}"
    return money(x)


def check(pattern, t):
    return re.search(r"\b(?:" + pattern + r")\b", t)


def normalize(text):
    t = re.sub(r"[_–—-]", " ", text.casefold())
    aliases = {
        "blr|blore|bangalore": "bengaluru",
        "bombay|mum": "mumbai",
        "gurgaon|gur": "gurugram",
        "hyd": "hyderabad",
        "nocturnal|late nights?|nights|overnight|midnight|nighttime": "night",
        "daytime|days": "day",
        "avg": "average",
        "wk": "week",
        "vs|versus": "vs",
        "waiver group|treatment|test group|free group": "free delivery",
        "paid group|paid delivery": "control",
        "revenues": "revenue",
        "postlaunch": "post launch",
        "prelaunch": "pre launch",
        "profits": "profit",
        "margins": "margin",
        "g m v": "gmv",
        "a o v": "aov",
        "orders placed": "orders",
    }
    for pattern, value in aliases.items():
        t = re.sub(r"\b(?:" + pattern + r")\b", value, t)
    return " ".join(t.split())


def parse_filters(t, prior):
    f = dict(prior)
    if re.search(r"\b(?:s[a-z]{3}\d{2}|[a-z]+\d{2})\b", t):
        for code in re.findall(r"\b[a-z]+\d{2}\b", t):
            if code not in ["night15", "save15"] and not re.fullmatch(
                "s(?:ben|mum|gur|hyd)[0-6]?[0-9]", code
            ):
                raise ValueError(
                    "Unknown store or offer. Try SBEN01, SAVE15 or NIGHT15."
                )
    if check(
        "by customer|by user|by rider|which rider|which customer|which user|individual order|order id|per rider",
        t,
    ):
        raise ValueError(
            "Personal and order-level rankings are unavailable. Choose a city or store instead."
        )
    if check(
        "january|february|march|april|may|june|july|december|dec|jan|feb|mar|apr|jun|jul",
        t,
    ):
        raise ValueError(
            "Observed deliveries run from 3 August through 22 November 2026."
        )
    if re.search(r"\d+:([0-5][1-9]|[1-5]0)", t):
        raise ValueError(
            "The published time breakdown supports full hours only. Try 1 am to 3 am."
        )

    cities = [c for c in CITIES if check(c.lower(), t)]
    arms = [a for a in ARMS if check(a.replace("_", " "), t)]
    bands = [b for b in BANDS if check(b.lower(), t)]
    stores = re.findall(r"\bs(?:ben|mum|gur|hyd)\d{2}\b", t)
    codes = [c for c in ["NIGHT15", "SAVE15"] if check(c.lower(), t)]
    if check("no promo|without promo|no code", t):
        codes = ["No code"]
    if check("all cities|every city|across cities|by city|each city", t):
        f.pop("city", None)
    if check("both groups|all groups|by group|by arm", t):
        f.pop("experiment_group", None)
    if check("both bands|all hours", t):
        f.pop("hour_band", None)
    if check("all weeks|full period|by week|weekly|each week", t):
        f.pop("week", None)
    if check(
        "pre launch|before launch|before the launch|before and after|pre vs post", t
    ):
        f["period"] = ["Before launch"]
        if check("after|post", t):
            f["period"].append("After launch")
    elif check(
        "16 weeks|all time|all periods|entire dataset|full dataset|entire study", t
    ):
        f["period"] = ["Before launch", "After launch"]
    elif check("since launch|post launch|after launch", t):
        f["period"] = ["After launch"]
    f.setdefault("period", ["After launch"])
    weeks = []
    for a, sep, b in re.findall(
        r"\bweeks?\s*#?(\d+)(?:\s*(to|through|and|vs|,| )\s*(?:week )?(\d+))?", t
    ):
        if int(a) not in range(1, 9) or (b and int(b) not in range(1, 9)):
            raise ValueError(
                "Choose a launch week from 1 to 8. For the complete study ask for all 16 weeks."
            )
        weeks.append(int(a))
        if b:
            weeks.extend(
                range(int(a), int(b) + 1) if sep in ["to", "through", " "] else [int(b)]
            )
    if check("first four weeks|first 4 weeks|early period", t):
        weeks = [1, 2, 3, 4]
    if check("last four weeks|last 4 weeks|late period", t):
        weeks = [5, 6, 7, 8]
    if check("last week|final week", t):
        weeks = [8]
    if check("first week", t):
        weeks = [1]
    if weeks and f["period"] != ["After launch"]:
        raise ValueError(
            "Week numbers refer to the eight weeks after launch. Use an August date for the pre-launch period."
        )
    hours = []
    for a, suffix in re.findall(r"\b(\d{1,2})(?::00)?\s*(am|pm|:00)\b", t):
        h = int(a)
        if (suffix != ":00" and not 1 <= h <= 12) or h > 23:
            raise ValueError("Use a valid hour, for example 2 am or 14:00 IST.")
        hours.append(h if suffix == ":00" else h % 12 + 12 * (suffix == "pm"))
    if len(hours) == 2 and check("to|between|until|through", t):
        hours = (
            list(range(hours[0], hours[1]))
            if hours[0] < hours[1]
            else list(range(hours[0], 24)) + list(range(hours[1]))
        )
    if re.search(r"\bhour (\d{1,2})\b", t):
        h = int(re.search(r"\bhour (\d{1,2})\b", t)[1])
        if h not in range(24):
            raise ValueError("Hour must be 0 to 23 in IST.")
        hours = [h]
    if check("weekends?", t):
        f["weekday"] = ["Saturday", "Sunday"]
    if check("weekdays?", t) and not check("by weekday", t):
        f["weekday"] = list(calendar.day_name)[:5]
    weekdays = [v for v in calendar.day_name if check(v.lower() + "s?", t)]
    months = [
        v
        for v in list(calendar.month_name)[8:12]
        if check(v.lower() + "|" + v[:3].lower(), t)
    ]
    dates = re.findall(r"\b(\d{4}) (\d{2}) (\d{2})\b", t)
    selected_dates = ["-".join(v) for v in dates]
    for m in months:
        day = re.search(
            r"\b(\d{1,2}) (?:" + m.lower() + "|" + m[:3].lower() + r")\b", t
        ) or re.search(r"\b(?:" + m.lower() + "|" + m[:3].lower() + r") (\d{1,2})\b", t)
        if day:
            selected_dates.append(
                f"2026-{list(calendar.month_name).index(m):02d}-{int(day[1]):02d}"
            )
    if selected_dates:
        if len(selected_dates) == 2 and check("from|between|until|to", t):
            if min(selected_dates) < "2026-08-03" or max(selected_dates) > "2026-11-22":
                raise ValueError(
                    "Observed dates run from 3 August to 22 November 2026."
                )
            selected_dates = (
                pd.date_range(*selected_dates).strftime("%Y-%m-%d").tolist()
            )
        if not selected_dates or not set(selected_dates) <= set(cube().date.unique()):
            raise ValueError("Choose a valid date within the 16-week study.")
        months = []
    if (selected_dates or months) and not check(
        "since|pre launch|post launch|after launch|before launch", t
    ):
        f["period"] = ["Before launch", "After launch"]
    for k, vs in dict(
        city=cities,
        experiment_group=arms,
        hour_band=bands,
        week=weeks,
        store_id=[s.upper() for s in stores],
        code=codes,
        weekday=weekdays,
        month=months,
        hour=hours,
        date=selected_dates,
    ).items():
        if vs:
            f[k] = list(dict.fromkeys(vs))
    return f


def breakdown(t, f):
    if check("by hour band", t):
        return "hour_band"
    if check("before and after|pre vs post|before vs after", t):
        return "period"
    if check("city", t) and check(
        "highest|lowest|best|worst|largest|smallest|rank|most|least", t
    ):
        return "city"
    if check(
        "by city|cities|which city|city wise|each city|rank city|best city|worst city|city with|city has|city had|city lost|city made",
        t,
    ):
        return "city"
    if not check("how many stores|number of stores", t) and check(
        "by store|stores|which store|store wise|each store|best store|worst store|store with|store has",
        t,
    ):
        return "store_id"
    if check(
        "weekly|by week|each week|week wise|trend|over time|which week|per week", t
    ):
        return "week"
    if check("day of the week|by weekday|day of week", t):
        return "weekday"
    if check(
        "hourly|by hour|each hour|peak hour|busiest hour|which hour|hour wise|per hour",
        t,
    ):
        return "hour"
    if check("daily|by date|each day|per day|by day|which date", t):
        return "date"
    if check("monthly|each month|by month", t):
        return "month"
    if check("by group|by arm|by experiment group|each group|both groups", t):
        return "experiment_group"
    if check("by promo|by code|promo codes|by coupon", t):
        return "code"
    if check("by band|by hour band|night vs day|day vs night", t):
        return "hour_band"
    for k in [
        "city",
        "experiment_group",
        "hour_band",
        "store_id",
        "code",
        "week",
        "month",
        "hour",
        "period",
    ]:
        if len(f.get(k, [])) > 1 and (
            check("vs|compare|comparison|difference|and", t) or k == "hour_band"
        ):
            return k
    return None


def metrics(t):
    # Consume multi-word measures before looking for individual terms.
    patterns = [
        ("GMV per user", "gmv per (?:assigned )?user"),
        ("Revenue per user", "(?:net )?revenue per (?:assigned )?user"),
        ("Revenue", "take rate revenue"),
        ("Refund adjusted margin", "refund adjusted margin(?: per order)?"),
        (
            "Orders per assigned user",
            "orders? per (?:assigned )?(?:user|customer)|frequency per assigned user",
        ),
        ("Orders per buyer", "orders? per (?:night |active )?buyer|purchase frequency"),
        ("Average fee", "average (?:delivery )?fees?"),
        ("Average discount", "average discounts?"),
        ("Variable per order", "variable contribution per (?:night |day )?order"),
        ("Variable per user", "variable contribution per (?:assigned )?user"),
        ("Margin per user", "(?:contribution )?margin per (?:assigned )?user"),
        ("Net GMV", "net gmv|gmv minus refunds|net sales"),
        (
            "AOV",
            "aov|average (?:order|basket) (?:size|value|amount)|average gmv|basket size|basket value",
        ),
        (
            "On time orders",
            "how many (?:orders )?(?:were )?(?:delivered )?on time|number of on time orders",
        ),
        ("On time", "on time|punctuality|within (?:the )?promise[d]?|sla"),
        ("Late rate", "late rate|late delivery rate|late percentage"),
        ("Late orders", "late|delayed"),
        ("Delay", "average delay|delay"),
        ("Promise", "promised (?:minutes|time)|promise"),
        (
            "Delivery time",
            "delivery (?:duration|time|speed)|minutes to deliver|how long|fastest|slowest",
        ),
        ("Refunded order rate", "refunded order rate|percentage of orders refunded"),
        (
            "Refunded orders",
            "refunded orders|orders (?:were )?refunded|how many refunds",
        ),
        ("Refund rate", "refund rate|refund percentage|refunded gmv as %"),
        ("Refunds", "refunds?|refunded gmv"),
        ("Discount rate", "discount rate"),
        ("Discounts", "discounts?"),
        ("Fees", "(?:delivery )?fees?|delivery charges"),
        ("On time", "otd"),
        (
            "Repeat buyers",
            "(?:how many |number of )?(?:repeat|returning) (?:customers|users|buyers)(?! rate)",
        ),
        (
            "Repeat rate",
            "repeat(?: customer| purchase)? rate|repeat|repurchase|repeat percentage",
        ),
        ("Single buyers", "single buyers|one time (?:buyers|customers)"),
        ("Conversion", "conversion(?: rate)?|converted percentage"),
        (
            "Night share",
            "night (?:order )?share|share of night orders|percentage of night orders",
        ),
        (
            "Order share",
            "share|proportion|percentage of (?:all )?orders|% of (?:all )?orders",
        ),
        (
            "Rider cost",
            "rider costs?|rider expenses?|spend on riders|spent on riders|rider pay",
        ),
        ("Packaging", "packaging(?: costs?)?"),
        ("Fixed cost", "(?:night )?store costs?|fixed costs?|overheads?"),
        ("Variable cost", "variable costs?"),
        ("Variable contribution", "variable contribution|before fixed costs"),
        ("Operating cost", "operating costs?|total costs?|costs?"),
        ("Revenue", "(?:net )?revenue"),
        ("Margin rate", "margin rate|margin percentage"),
        (
            "Margin per order",
            "(?:contribution |profit )?margin per (?:night |day )?order|(?:profit|loss|contribution) per (?:night |day )?order|unit margin|cm per order|cmpo",
        ),
        (
            "Contribution",
            "total (?:contribution(?: margin)?|margin|loss|profit)|(?:contribution )?margin in total",
        ),
        ("Margin per order", "(?:contribution )?margin|profitability|cm"),
        (
            "Contribution",
            "contribution|profit(?:able)?|loss(?:es)?|lost|lose|losing|made|earn(?:ed)?|making money",
        ),
        ("GMV", "(?:gross )?gmv|sales|gross merchandise value"),
        ("Customers", "customers?|buyers?|users?"),
        ("Stores", "how many stores|number of stores"),
        ("Orders", "orders?|deliveries|demand|volume|busiest|peak"),
    ]
    if check(
        "2 or more|at least 2|two or more|at least two|twice|more than once|more than 1|more than one",
        t,
    ):
        return [
            (
                "Repeat rate"
                if check("rate|percent|percentage|share", t) or "%" in t
                else "Repeat buyers"
            )
        ]
    if "repeat" in t and (check("percentage|percent|proportion", t) or "%" in t):
        return ["Repeat rate"]
    t = re.sub(r"\b(?:losses|lose|losing|lost) per", "loss per", t)
    original = t
    result = []
    for key, pat in patterns:
        if check(pat, t):
            result.append(key)
            t = re.sub(r"\b(?:" + pat + r")\b", " ", t)
    if (
        len(result) > 1
        and "Orders" in result
        and not check(
            r"orders?\s*(?:and|,|&|vs)|(?:and|,)\s*orders?|orders? (?:gmv|aov)",
            original,
        )
    ):
        result.remove("Orders")
    if check("per (?:night |day |delivered )?order|per delivery|average", original) or (
        "delivery fee" in original and not check("fees|total|sum|collected", original)
    ):
        mapping = {
            "Revenue": "Revenue per order",
            "Operating cost": "Cost per order",
            "Rider cost": "Rider per order",
            "Fixed cost": "Fixed per order",
            "Packaging": "Packaging per order",
            "Variable cost": "Variable cost per order",
            "Fees": "Average fee",
            "Discounts": "Average discount",
            "Contribution": "Margin per order",
            "GMV": "AOV",
            "Net GMV": "Net GMV per order",
            "Refunds": "Refunds per order",
        }
        result = [mapping.get(v, v) for v in result]
    if (
        "Contribution" in result
        and "Margin per order" in result
        and "total" not in original
    ):
        result.remove("Contribution")
    return list(dict.fromkeys(result))


def measure(part, f, counts, denominator):
    s = part.select_dtypes("number").sum()
    n = s.orders
    if not n:
        return {}
    variable = s.revenue - s.rider - s.packaging
    cm = variable - s.fixed
    late = n - s.ontime

    def ratio(x, y):
        return x / y if y else float("nan")

    out = {
        "Refund adjusted margin": (cm - 0.22 * s.refunds) / n,
        "Orders": n,
        "GMV": s.gmv,
        "Net GMV": s.gmv - s.refunds,
        "AOV": s.gmv / n,
        "Refunds": s.refunds,
        "Refund rate": 100 * s.refunds / s.gmv,
        "Refunded orders": s.refunded,
        "Refunded order rate": 100 * s.refunded / n,
        "Discounts": s.discount,
        "Discount rate": 100 * s.discount / s.gmv,
        "Average discount": s.discount / n,
        "Fees": s.fees,
        "Average fee": s.fees / n,
        "On time": 100 * s.ontime / n,
        "On time orders": s.ontime,
        "Late rate": 100 * late / n,
        "Late orders": late,
        "Delivery time": s.minutes / n,
        "Delay": ratio(s.delay, late),
        "Promise": s.promised / n,
        "Stores": part.store_id.nunique(),
        "Revenue": s.revenue,
        "Rider cost": s.rider,
        "Fixed cost": s.fixed,
        "Packaging": s.packaging,
        "Variable cost": s.rider + s.packaging,
        "Variable contribution": variable,
        "Operating cost": s.rider + s.packaging + s.fixed,
        "Margin per order": cm / n,
        "Margin rate": 100 * ratio(cm, s.revenue),
        "Contribution": cm,
        "Variable per order": variable / n,
        "Order share": 100 * ratio(n, denominator),
        "Night share": 100 * part.loc[part.hour_band == "Night", "orders"].sum() / n,
    }
    for col, field in [
        ("Revenue", "Revenue"),
        ("Cost", "Operating cost"),
        ("Rider", "Rider cost"),
        ("Fixed", "Fixed cost"),
        ("Packaging", "Packaging"),
        ("Variable cost", "Variable cost"),
        ("Net GMV", "Net GMV"),
        ("Refunds", "Refunds"),
    ]:
        out[col + " per order"] = out[field] / n
    if f["period"] == ["After launch"] and not set(f) & {
        "date",
        "month",
        "code",
        "hour",
        "store_id",
        "weekday",
    }:
        cities = f.get("city", CITIES)
        arms = f.get("experiment_group", ARMS)
        bands = f.get("hour_band", BANDS)
        h = distribution(
            counts,
            dict(
                cities=cities,
                groups=arms,
                weeks=f.get("week", range(1, 9)),
                hour_band=bands[0] if len(bands) == 1 else "All Hours",
            ),
        )
        buyers = h.sum()
        allocation = csv("data/processed/experiment_city_assignment")
        assigned = allocation.loc[allocation.city.isin(cities), arms].sum().sum()
        out.update(
            {
                "GMV per user": s.gmv / assigned,
                "Revenue per user": s.revenue / assigned,
                "Customers": buyers,
                "Repeat buyers": buyers - h["1"],
                "Single buyers": h["1"],
                "Repeat rate": 100 * ratio(buyers - h["1"], buyers),
                "Orders per buyer": ratio(n, buyers),
                "Orders per assigned user": n / assigned,
                "Conversion": 100 * buyers / assigned,
                "Variable per user": variable / assigned,
                "Margin per user": cm / assigned,
            }
        )
    return out


def label_for(k, x):
    if k == "week":
        return f"Week {x}" if x > 0 else f"Pre week {x+8}"
    if k == "hour":
        return f"{x:02d}:00"
    return (
        str(x).replace("free_delivery", "Free delivery").replace("control", "Control")
    )


def describe(f):
    parts = []
    for k, values in f.items():
        if not values:
            continue
        if len(values) > 8:
            parts.append(f"{values[0]} … {values[-1]}")
        else:
            parts.append(", ".join(label_for(k, x) for x in values))
    return " · ".join(parts)


def select(data, f):
    mask = pd.Series(True, index=data.index)
    for k, values in f.items():
        mask &= data[k].isin(values)
    return data[mask]


def query(t, counts, prior=None):
    prior = prior or {}
    keys = metrics(t)
    follow = bool(prior) and (
        not keys
        or check(
            "what about|how about|same|instead|also|those|there|their|now|then|and for|break that|that by",
            t,
        )
        or t.startswith("and ")
    )
    f = parse_filters(t, prior.get("filters", {}) if follow else {})
    dim = breakdown(t, f)
    if (
        not keys
        and check("day|night", t)
        and check("compare|vs|difference", t)
        and not check("same|instead|how about", t)
    ):
        keys = ["Orders", "GMV", "AOV", "Margin per order", "On time", "Refund rate"]
    if follow and not keys:
        keys = prior.get("keys", [])
        if not dim and prior.get("dim") not in f:
            dim = prior.get("dim")
    if not keys:
        raise ValueError(
            "Choose a metric, such as orders, repeat rate, net GMV or margin per order."
        )
    if check("night", t) and not check("day", t) and keys == ["Order share"]:
        keys = ["Night share"]
    if "Night share" in keys:
        f.pop("hour_band", None)
    if "Order share" in keys and dim == "hour_band":
        f.pop("hour_band", None)
    if dim and len(f.get(dim, [])) == 1 and check("by |each |all ", t):
        if check("all cities|all stores|all weeks", t):
            f.pop(dim, None)
    data = cube()
    part = select(data, f)
    if part.empty:
        raise ValueError(
            "No matching deliveries. Check the city, store, time window and launch period."
        )
    denom = part.orders.sum()
    if "Order share" in keys and not dim:
        denom = select(data, {"period": f["period"]}).orders.sum()
    total = measure(part, f, counts, denom)
    # Whole-period unique customers cannot be summed across dates.
    if set(f) == {"period"} and len(f["period"]) == 1:
        total["Customers"] = int(
            csv("data/processed/launch_summary")
            .set_index("launch_period")
            .loc[
                "Pre Launch" if f["period"] == ["Before launch"] else "Post Launch",
                "Customers",
            ]
        )
    records = []
    if dim:
        dims = [dim]
        for name, pattern in [
            ("city", "by city|each city|city wise"),
            ("week", "weekly|by week|each week"),
            ("hour", "hourly|by hour(?! band)"),
            ("experiment_group", "by group|by arm"),
            (
                "hour_band",
                "by band|by hour band|day vs night|night vs day|day and night|night and day",
            ),
        ]:
            if name not in dims and check(pattern, t):
                dims.append(name)
        grouping = part.groupby(dims if len(dims) > 1 else dim, sort=True)
        if grouping.ngroups > 256:
            raise ValueError(
                "Choose a narrower period or fewer groupings for this comparison."
            )
        for x, sub in grouping:
            values = x if isinstance(x, tuple) else (x,)
            selection = {
                k: [v.item() if hasattr(v, "item") else v] for k, v in zip(dims, values)
            }
            stats = measure(sub, {**f, **selection}, counts, denom)
            label = " · ".join(label_for(k, v) for k, v in zip(dims, values))
            records.append((label, stats))
    if any(k not in total or any(k not in row for _, row in records) for k in keys):
        raise ValueError(
            "Unique buyer and assignment measures support post-launch city, band, group and week filters. Remove the other filters to avoid double counting."
        )
    first = keys[0]
    low = bool(
        check(
            "lowest|least|bottom|worst|negative|smallest|minimum|largest loss|biggest loss|most money|most loss|fastest",
            t,
        )
    )
    ranking = bool(
        check(
            "top|bottom|best|worst|which|rank|highest|lowest|most|least|maximum|minimum|biggest|largest|peak|busiest|slowest|fastest",
            t,
        )
    )
    if check("best|worst", t) and first in [
        "Delivery time",
        "Late rate",
        "Refund rate",
        "Delay",
    ]:
        low = not low
    if dim and (ranking or dim in ["city", "store_id", "code"]):
        records.sort(key=lambda item: item[1][first], reverse=not low)
    limit = re.search(r"\b(?:top|bottom) (\d+)\b", t)
    if limit:
        records = records[: max(1, int(limit[1]))]
    result = dict(
        metric=" / ".join(keys),
        value=fmt(first, total[first]),
        scope=describe(f),
        source="Delivered orders · IST · data/dashboard/chat_metrics.parquet",
        context=dict(filters=f, keys=keys, dim=dim),
        rows=[],
    )
    if ranking and records:
        result.update(
            value=records[0][0], note=first + " · " + fmt(first, records[0][1][first])
        )
    if len(keys) > 1:
        result["value"] = "Selected metrics"
        result["table"] = [["Scope", *keys]] + [
            [name, *[fmt(k, r[k]) for k in keys]]
            for name, r in (records or [("Overall", total)])
        ]
    elif records:
        largest = (
            100
            if first
            in ["Repeat rate", "On time", "Conversion", "Order share", "Night share"]
            else max([1] + [abs(row[first]) for _, row in records])
        )
        result["rows"] = [
            [
                name,
                fmt(first, row[first]),
                float(100 * abs(row[first]) / largest) if pd.notna(row[first]) else 0,
                bool(row[first] < 0),
            ]
            for name, row in records
        ]
        if len(records) == 2 and check("compare|difference|vs", t):
            diff = records[0][1][first] - records[1][1][first]
            result["note"] = f"{records[0][0]} minus {records[1][0]} · " + fmt(
                first, diff
            ).replace("%", " percentage points")
    hints = {
        "Margin per order": "Contribution divided by deliveries, including allocated night store costs.",
        "Refund rate": "Refund amount ÷ gross GMV. Ask for refunded order rate to count affected deliveries.",
        "Repeat rate": "Two or more orders among buyers in this selection.",
        "On time": "Delivered within the promise. Night allows 15 minutes and day allows 10.",
        "Delay": "Average minutes beyond promise among late orders.",
        "Order share": "Denominator is the selected total for a breakdown, or all deliveries in the period for a single selection.",
        "Conversion": "Buyers divided by all assigned users in the selected cities and groups.",
    }
    if set(keys) & {
        "Customers",
        "Repeat buyers",
        "Repeat rate",
        "Single buyers",
        "Conversion",
        "Orders per assigned user",
        "Orders per buyer",
        "GMV per user",
        "Variable per user",
        "Margin per user",
        "Revenue per user",
    }:
        result["source"] = "Customer frequencies and experiment assignments · IST"
    if len(records) == 2 and not ranking and len(keys) == 1:
        result["metric"] = first + " · " + records[0][0] + " vs " + records[1][0]
        result["value"] = " vs ".join(fmt(first, row[first]) for _, row in records)
    if first in hints:
        result.setdefault("note", hints[first])
    return result
