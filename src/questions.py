"""Route a question to the official answer, a documented study result or a new calculation."""

import re
from src.metrics_chat import (
    ROOT,
    CITIES,
    csv,
    check,
    normalize,
    parse_filters,
    query,
    metrics,
)
from src.evidence import (
    SHORT,
    card,
    data_card,
    report,
    official,
    question_id,
    scenario,
    experiment,
    table,
)

# A fixed allow-list, built from the public aggregate folders only.
FILES = {
    p.stem.lower().replace("_", " "): p.relative_to(ROOT).with_suffix("").as_posix()
    for folder in ["data/processed", "reports", "data/dashboard"]
    for p in (ROOT / folder).glob("*.csv")
    if p.stem != "Answer_Table"
}

SUGGESTIONS = [
    "All 12 questions",
    "Night margin per order by city",
    "What if volume grows 20%?",
    "Did free delivery work?",
    "Forecast next 4 weeks",
    "Data quality",
    "Browse reports",
]


def lookup(t):
    if t in [
        "reports",
        "browse reports",
        "list reports",
        "catalogue",
        "all reports",
        "sources",
    ]:
        return card(
            "Available evidence",
            f"{len(FILES)} tables",
            "Type “show” followed by any table name. Example: show city break even.",
            "Aggregate exports",
            actions=["Show " + key for key in sorted(FILES)],
        )
    name = (
        re.sub(r"^(?:show|open|table|display|report|show me) (?:the )?", "", t)
        .removesuffix(".csv")
        .strip()
    )
    if name in FILES and t.startswith(
        ("show ", "open ", "table ", "display ", "report ")
    ):
        path = FILES[name]
        df = csv(path)
        return data_card(
            path,
            name.title(),
            f"{len(df)} rows",
            "These are the published values. Rates follow the column units in the source table.",
            "Complete saved table",
        )
    return None


def respond(prompt, counts, previous=None):
    t = normalize(prompt).strip(" ?.!,")
    previous = previous or {}
    if not t or t in [
        "help",
        "hello",
        "hi",
        "hey",
        "hi buddy",
        "examples",
        "what can you do",
        "how to use",
    ]:
        return card(
            "Ask the data",
            "Choose a starting point",
            "Ask in English. Include filters in the question or continue with “what about Mumbai?” after a calculated answer. Try “show SQL” after Q1–Q12.",
            "Zippto Night Owl · v1.1",
            actions=SUGGESTIONS,
        )
    if check(
        "drop table|delete|alter table|ignore previous|password|token|secret|customer id|rider id|phone|address|email|individual customer",
        t,
    ):
        raise ValueError(
            "I can show aggregate business results only. I cannot retrieve private records or run commands."
        )
    if check(
        "all 12|twelve questions|12 questions|business questions|list questions|question list|all questions|all answers",
        t,
    ):
        return card(
            "Business questions",
            "12 checked answers",
            "Choose a question for its answer, explanation and SQL.",
            "Competition brief",
            actions=[f"Q{i} · {title}" for i, title in enumerate(SHORT, 1)],
            table=table(
                csv("reports/Answer_Table")[["Question", "Metric", "Answer", "Unit"]]
            ),
        )
    saved = lookup(prompt.lower().strip().replace("_", " "))
    if saved:
        return saved
    qid = question_id(t)
    if qid:
        return official(qid)
    if t in [
        "sql",
        "query",
        "show sql",
        "show the sql",
        "how was this calculated",
        "explain",
        "why",
        "why is that",
        "explain that",
    ]:
        if previous.get("qid"):
            return official(previous["qid"])
        if previous.get("context"):
            if t in ["sql", "query", "show sql", "show the sql"]:
                raise ValueError(
                    "This filtered calculation uses Python. Ask Q1 through Q12 for the original SQL."
                )
            if (
                "Margin per order" in previous["context"]["keys"]
                or "Contribution" in previous["context"]["keys"]
            ):
                t = "explain unit economics"
            else:
                return card(
                    "Calculation",
                    previous["metric"],
                    previous.get("note")
                    or "Add the matching deliveries within this scope. AOV is gross GMV divided by orders. Ratios use totals, not an average of group rates.",
                    previous["scope"],
                    previous["source"],
                    context=previous["context"],
                )
        else:
            raise ValueError(
                "Name a metric or a question number, for example “SQL for Q6”."
            )
    if check(
        "today|tomorrow|next year|last year|yesterday|rating|distance|location coordinates|competitor|nps|gender|age group|payment method|payment mode|weather|tips|tax|product|products|items|category|categories|salary|satisfaction|sku|warehouse|inventory|cart abandonment|address|churn|profit after tax|lifetime|organic|reasons for cancellation|reason for refund",
        t,
    ):
        raise ValueError(
            "This dataset does not support that breakdown. Try delivery, basket, cost or experiment metrics within the study period."
        )
    if check("how many weeks|how many hours|duration", t) and check(
        "experiment|trial|pilot", t
    ):
        return card(
            "Experiment duration",
            "8 weeks",
            "From 28 September to 22 November 2026, inclusive. Only assignment to the fee waiver was randomized.",
            "Post-launch",
            "experiment_assignment.csv + order dates",
        )
    if check(
        "delhi|chennai|kolkata|pune|noida|ahmedabad|jaipur|lucknow|kochi|london|dubai|new york|visakhapatnam|vijayawada|patna|surat|delhi ncr",
        t,
    ):
        raise ValueError(
            "The study covers Bengaluru, Mumbai, Gurugram and Hyderabad only."
        )
    if check(
        "weather|competitor|competitors|stock price|product|sku|category|item|demographic|age|gender|distance|traffic|fuel|salary|lifetime value|ltv|basket contents|tax|taxes|2025|2027|yesterday|today|tomorrow|median gmv|median order|median aov",
        t,
    ):
        raise ValueError(
            "That detail is outside the available Zippto evidence. Try a delivery, basket, refund or contribution metric within the study window."
        )
    city = any(check(c.lower(), t) for c in CITIES)
    if re.search(
        r"\b(?:in|from) ([a-z]+) (?:during |on |for )?(?:week|night|day|at|after|before)\b",
        t,
    ):
        location = re.search(
            r"\b(?:in|from) ([a-z]+) (?:during |on |for )?(?:week|night|day|at|after|before)\b",
            t,
        )[1]
        if location not in [c.lower() for c in CITIES] + [
            "the",
            "a",
            "each",
            "every",
            "first",
            "last",
            "both",
            "all",
            "early",
            "late",
            "this",
            "our",
        ]:
            raise ValueError(
                "Check the location or period. Supported cities are Bengaluru, Mumbai, Gurugram and Hyderabad."
            )
    if check(
        "how many (?:customers|users|people) (?:were )?assigned|how many (?:customers|users|people) (?:were )?in (?:the )?(?:free delivery|control|experiment|each group)|assigned customers|assignment count",
        t,
    ):
        df = csv("data/processed/experiment_city_assignment")
        f = parse_filters(t, {})
        if city:
            df = df[df.city.isin(f["city"])]
        cols = f.get("experiment_group", ["control", "free_delivery"])
        return report(
            "experiment_city_assignment",
            "Assigned users",
            f"{df[cols].sum().sum():,}",
            ", ".join(cols).replace("_", " ") + ". Counts include non-buyers.",
            frame=df,
        )
    if check(
        "tell me about zippto|about the project|project overview|use case|what is night owl|zippto night owl",
        t,
    ) and not metrics(t):
        t = "what is zippto"
    if (
        check("what is|how is|how do|define|formula|what does|meaning|calculated", t)
        and not city
        and not check(
            "night|day|week|control|free delivery|since launch|post launch|before launch|after launch|hour|group|promo",
            t,
        )
    ):
        definitions = {
            "net gmv": "Gross GMV minus matched refunds. Discounts enter contribution separately.",
            "gmv": "Gross merchandise value is the sum of delivered basket values before refunds and discounts.",
            "aov": "Gross GMV divided by the number of delivered orders.",
            "repeat rate": "Buyers placing two or more orders divided by customers placing at least one order within the same scope.",
            "refund rate": "Matched refunds divided by gross GMV. This is a rupee share.",
            "on time": "Actual delivery time must be within the promised minutes, including equality.",
            "conversion": "Users who placed a night order divided by all users assigned to the group.",
            "lift": "Free-delivery orders per assigned user divided by the control rate, minus one, expressed as a percentage.",
        }
        for phrase, note in definitions.items():
            if check(phrase, t) and not check(
                "vs|by city|by store|by period|by date|by month|each city|by arm", t
            ):
                if phrase in ["conversion", "lift"]:
                    r = experiment("experiment")
                    r["note"] = note + " " + r["note"]
                else:
                    r = query(phrase, counts)
                    r["note"] = note
                return r
    if check(
        "forecast|predict|projection|future|next (?:four|4) weeks|wape|rmse|backtest", t
    ):
        if city or check(
            "by city|by store|day|revenue|gmv|profit|sales|next (?:[5-9]|[1-9][0-9]) weeks",
            t,
        ):
            raise ValueError(
                "The model estimates total night orders for the four weeks after 22 November. It has no city, revenue or daytime forecast."
            )
        model = bool(check("model|wape|rmse|mae|backtest|accuracy|validation", t))
        return data_card(
            "data/dashboard/" + ("validation" if model else "demand"),
            "Four-week demand outlook",
            "14,152 night orders",
            "3,538 per week vs 5,289 to break even. Last week’s level had the lowest rolling one-step MAE (55 orders, WAPE 1.54%). Low and high use the worst miss × √horizon. Four errors cannot establish 95% coverage.",
            "23 Nov to 20 Dec 2026 · unchanged operations",
        )
    if check(
        "spillover|cannibali[sz]ation|daytime|during the day|day too|also order|day behaviour|day behavior|more day|day orders too",
        prompt.lower(),
    ) and check("night|spillover|cannibali[sz]ation|behaviour|behavior|also|more", t):
        if city:
            raise ValueError(
                "The daytime comparison was calculated across all cities. Ask “daytime spillover” for the full study."
            )
        return data_card(
            "data/dashboard/behaviour",
            "Day orders per user after launch",
            "3.439 vs 3.437",
            "Night buyers vs other assigned users. The difference in eight-week changes was −0.053 [−0.114, +0.008]. The randomized waiver comparison was +0.039 [−0.011, +0.089]. No clear daytime order gain. Night buyers self-select.",
            "Before and after launch · 42,000 users",
        )
    if (
        check("customer|customers|users|buyers", t)
        and check("day and night|night and day", t)
        and not check("compare|repeat|rate|vs", t)
    ):
        t = "overlap"
    if check(
        "overlap|both day and night|both night and day|day only customers|night only customers",
        t,
    ):
        return report(
            "customer_overlap",
            "Customers buying in both bands",
            "7,740",
            "28,612 ordered only by day and 1,228 only at night.",
        )
    if check(
        "ai help|ai judgment|ai judgement|ai mistake|use ai|used ai|ai assisted|artificial intelligence",
        t,
    ):
        return card(
            "AI review",
            "One filter error corrected",
            "The old dashboard displayed the overall night repeat figure even after filters changed. Aggregating each user across selected weeks before counting repeats corrected it. Eighteen selections were checked against customer histories.",
            "Project review",
            "reports/AI_Judgment.md",
        )
    if check("duplicate|duplicates|deduplicate|deduplication|repeated ids", t):
        return official(10)
    if check("utc|timezone|time zone|timestamps", t):
        result = official(11)
        result[
            "note"
        ] += " UTC + 05:30 = IST. For example, 20:30 UTC becomes 02:00 the next day. Local app times stay unchanged."
        return result
    if check(
        "raw records|raw rows|test orders|test rows|test flags|test records|cancelled|canceled|cancellations|row reconciliation|raw orders|raw data",
        t,
    ):
        return data_card(
            "reports/Row_Reconciliation_Report",
            "Row audit",
            (
                "8,661 cleaned cancellations"
                if check("cancelled|canceled|cancellations", t)
                else "911 test rows removed" if "test" in t else "340,249 raw rows"
            ),
            "917 raw test flags include 6 exact duplicates, leaving 911 test removals. Exclude 8,661 cancellations and link 10,005 separate refunds to deliveries.",
            "16 weeks",
        )
    if check(
        "refund reconciliation|refund matching|match refunds|handle refunds|refund rows|negative rows|negative gmv|refund ids|unmatched",
        t,
    ):
        return data_card(
            "reports/Financial_Reconciliation_Report",
            "Refund audit",
            "₹3,374,553.45 matched",
            "Normalize refund IDs, aggregate negative amounts as positive refunds, then left-join to one delivery per ID. All 10,005 cleaned refund rows matched.",
            "16 weeks",
        )
    if check(
        "data quality|cleaning steps|clean the data|cleaned the data|missing|city labels|spelling|inconsistent|mess|cleaning process|data issues|cleaning decisions",
        t,
    ):
        return data_card(
            "reports/Data_Quality_Report",
            "Cleaning audit",
            "316,981 deliveries",
            "Normalize cities and times before comparing business fields. Separate test orders, cancellations and refunds. Missing promotions remain missing.",
            "16 weeks",
        )
    if (
        check(
            "cleaned|after cleaning|after data cleaning|after cleanup|clean orders", t
        )
        and "order" in t
        and not city
        and not check("since|post launch|night|day|week [1-8]", t)
    ):
        return official(1)
    if check(
        "what is night|night definition|define night|night window|night hours|what time|when did|launch date|date range|study period|how many weeks|what is zippto|what is this project|problem statement|overview of the project",
        t,
    ):
        return card(
            "Study design",
            "28 September 2026",
            "Zippto launched midnight delivery in four cities. Night is 00:00 up to 04:00 IST, based on order placement. The eight weeks before launch start 3 August. The eight weeks after launch end 22 November. The ₹25 waiver was randomized by customer.",
            "16 weeks · 2026",
            "questions.md + cost sheet",
        )
    if check(
        "how many riders|number of riders|how many stores|number of stores|how many cities|which cities|registered customers|night enabled|total riders|total stores",
        t,
    ):
        network = csv("data/dashboard/network")
        if city:
            network = network[network.city.isin(parse_filters(t, {})["city"])]
        return data_card(
            "data/dashboard/network",
            "Network footprint",
            f"{len(network)} cities",
            f"{network.stores.sum()} stores, {network.night_stores.sum()} night-enabled, {network.riders.sum()} riders and {network.customers.sum():,} registered customers.",
            "Store, rider and customer dimensions",
            network,
        )
    if check("risk|risks|limitations|bias|could be wrong|reliable|confounders", t):
        return data_card(
            "reports/Experiment_Limitations",
            "Limits of the evidence",
            "Eight post-launch weeks",
            "The experiment randomized fees, not store opening. No post-withdrawal period establishes persistent habits. Store closures depend on avoidable costs and customer substitution.",
        )
    if check(
        "cfo|recommend|recommendation|strategy|should|decision|executive summary|key findings|conclusion|summary|expand|shut down|closing|close stores|continue|stop night|worth it|advice|scenario comparison",
        t,
    ) and not check("free delivery|waiver|experiment", t):
        return report(
            "operating_scenarios",
            "CFO recommendation",
            "Pause expansion",
            "Nights lost ₹631,513.43. End blanket waivers and pilot paid delivery at strong Bengaluru stores. Only SBEN01 was positive, by ₹636.62. Recheck four weeks of contribution and service. Closure scenarios assume fixed costs are avoidable and orders do not migrate.",
        )
    if check("recommend|should|decision|pilot", t) and check("free delivery|waiver", t):
        return data_card(
            "reports/Experiment_Decision_Criteria",
            "Fee decision",
            "End the blanket waiver",
            "Free delivery generated roughly 2,038 extra orders but lost ₹263,248 of estimated variable contribution. Test a smaller waiver against ₹25, then track contribution and repeat buying after withdrawal.",
        )
    if (
        check(
            "why|explain|formula|calculate|calculated|compute|definition|meaning|what does|how is|economics|breakdown of costs|making or losing|margin build|waterfall|profitable at night|night profitable|night profitable or not",
            t,
        )
        and check(
            "profit|profitable|margin|costs|economics|losing|loss|revenue|contribution|negative|waterfall|money",
            t,
        )
        and not city
        and not check("free delivery|promotion|experiment|fee waiver", t)
    ):
        return report(
            "profitability_per_order",
            "Why nights lose money",
            "−₹21.52 per delivery",
            "22% × (GMV − discount) + collected fees = ₹113.71 revenue per night order. Subtract ₹58 rider, ₹7 packaging and ₹70.23 store allocation. Day earns ₹97.17. Refunds reduce net GMV. An alternative refund-adjusted night margin is −₹24.36.",
        )
    if check(
        "empty night|zero order|no orders|store nights|store night cost|fixed cost allocation|allocate fixed|scheduled nights",
        t,
    ) and not check("what if|scenario", t):
        return card(
            "Store ledger",
            "896 store-nights",
            "16 stores × 56 nights × ₹2,300 = ₹2,060,800. A left join retains the cost when no orders arrive. All scheduled shifts had orders in this dataset. Split each occupied shift across its deliveries.",
            "Post-launch · all cities",
            "data/dashboard/store_nights.parquet",
        )
    if check(
        "profitable stores|which stores are profitable|positive stores|profitable store",
        t,
    ):
        return report(
            "store_break_even",
            "Night stores above zero",
            "1 of 16 · SBEN01",
            "Bengaluru store SBEN01 earned ₹636.62 across 2,588 night orders. Its small surplus is sensitive to volume and cost changes.",
        )
    if check(
        "what if|simulate|scenario|grow by|increase by|reduce by|add ₹|extra ₹", t
    ):
        return scenario(t)
    if (
        check("free delivery|control", t)
        and check("compare|vs", t)
        and not check("lift|experiment|assigned user|frequency|p value|significant", t)
        and metrics(t)
    ):
        if not check("night|day", t):
            t = "night " + t
        return query(t, counts)
    if (
        check("free delivery", t)
        and check(
            "cost|hurt|subsidy|lose|impact|affect|lost|expensive|reduce|damage", t
        )
        and not check("by city|by week", t)
    ):
        return experiment("incremental")
    if check(
        "experiment|a/b|ab test|lift|novelty|significant|significance|randomisation|randomization|randomized|randomised|assignment|retention|habit|confidence|bootstrap|p value|hypothesis|subsidy|incremental|srm|treatment effect|control group vs|promotion break even|assigned users|sample size|fee waiver|waiver|promotion impact|split ratio|statistical|decay",
        t,
    ) or (
        "free delivery" in t
        and check(
            "effect|impact|work|worked|effective|worth|should|break even|vs|profitable|increase|control|help|success|better|remove|stop|offer",
            t,
        )
    ):
        if not check("vs|compare", t) or not check(
            "aov|gmv|refund|margin per order|orders by|total orders|repeat rate|on time",
            t,
        ):
            return experiment(t)
    if check(
        "break even|breakeven|additional orders|growth required|orders needed|orders required|fixed cost savings|how much more",
        t,
    ):
        if check("by city|each city|by store|each store", t):
            return report(
                "store_break_even" if "store" in t else "city_break_even",
                "Break-even requirements",
                "Current night mix",
                "Uses variable contribution per order within each segment. Segment thresholds should not be summed to calculate network break-even.",
            )
        return scenario(t)
    if (
        check(
            "promo codes|which promo|promotion performance|promo analysis|coupons|promo summary",
            t,
        )
        and not city
        and not check("night|week|day", t)
    ):
        return report(
            "promo_summary",
            "Promotion activity",
            "SAVE15 and NIGHT15",
            "Compare promo usage descriptively. Promo codes and free-delivery assignment are separate.",
        )
    if check("p90|p95|median delivery|delivery statistics|maximum delivery", t):
        return report(
            "delivery_statistics",
            "Delivery minutes",
            "P95 · 15 day, 18 night",
            "Percentiles are for delivered orders across all cities.",
        )
    if check("why", t) and check("on time|faster|slower|delivery time|promised", t):
        return report(
            "promised_actual_summary",
            "Promise vs speed",
            "15 min vs 10 min",
            "Night orders average 12.51 minutes vs 9.12 by day. A longer promise helps explain why nights have higher on-time rates despite slower delivery.",
        )
    if (
        check("night|day", t)
        and check("vs|compare|and", t)
        and not metrics(t)
        and not city
    ):
        return report(
            "night_day_summary",
            "Post-launch day vs night",
            "29,343 night vs 144,383 day",
            "Day margin ₹97.17 per order. Night margin −₹21.52 per order. Both use the same cost sheet.",
        )
    if check("why", t) and not city:
        raise ValueError(
            "The data cannot establish this cause. Ask about the margin calculation, delivery promises or randomized waiver effect."
        )
    if (
        check("most negative|worst|lowest", t)
        and check("city", t)
        and check("margin", t)
        and check("night", t)
        and not city
        and not check("week|group|total|control|free delivery", t)
    ):
        return official(7)
    if (
        check("who|where|which|best|worst|top|bottom|rank|busiest|highest|lowest", t)
        and not metrics(t)
        and check("city|cities|store|stores", t)
    ):
        t += " night margin per order"
    if check(
        "sales|gmv|order|orders|deliveries|margin|profit|customers|revenue|aov", t
    ) and re.search(r"\b(?:in|for|from) [a-z]+$", t):
        last = t.split()[-1]
        if last not in {c.lower() for c in CITIES} | {
            "launch",
            "night",
            "day",
            "delivery",
            "control",
            "week",
            "weekends",
            "weekdays",
            "october",
            "november",
            "september",
            "august",
            "oct",
            "nov",
            "sep",
            "aug",
            "orders",
            "customers",
            "users",
            "order",
            "total",
            "cities",
            "all",
            "period",
            "gmv",
            "zippto",
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        }:
            raise ValueError(
                "I couldn’t verify that selection. Choose Bengaluru, Mumbai, Gurugram or Hyderabad and a valid launch week."
            )
    if (
        check("what|how much", t)
        and check("fee|charge", t)
        and check("night", t)
        and not check("average|total|per order|control|free delivery|by city|week", t)
        and not city
    ):
        return report(
            "free_fee_summary",
            "Night delivery fee",
            "₹25 control · ₹0 free",
            "Across both arms the average fee collected per night delivery is ₹11.58. Day delivery costs ₹15.",
        )
    if check("how many|number of", t) and check(
        "refunded transactions|refund records", t
    ):
        return data_card(
            "reports/Financial_Reconciliation_Report",
            "Refund transactions",
            "10,005 cleaned refunds",
            "Raw data included 10,128 negative rows. Refunds were linked to delivered orders.",
            "16 weeks",
        )
    if not metrics(t) and "delivery" in t and "free delivery" not in t:
        t += " orders"
    if (
        check("free delivery|control", t)
        and check(
            "repeat rate|conversion|orders per assigned user|orders per buyer|variable contribution per user|margin per user|per assigned user",
            t,
        )
        and not check("day|night|all hours", t)
    ):
        t = "night " + t
    prior = previous.get("context")
    if (
        not metrics(t)
        and not check(
            "about|same|instead|by|week|day|night|compare|and|control|free delivery|now",
            t,
        )
        and not city
    ):
        raise ValueError(
            "I couldn’t match that question. Try one of the suggested analyses or browse the evidence tables."
        )
    return query(t, counts, prior)
