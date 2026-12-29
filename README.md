# Zippto Night Owl

**[Open the live dashboard](https://zippto-night-intelligence.streamlit.app/)** · [Read the five-page report](reports/Zippto_Report.pdf) · [Inspect the evidence](https://zippto-night-intelligence.streamlit.app/Answers_and_Quality)

Should Zippto keep delivering groceries from midnight to 4 am? Across 29,343 night orders, contribution was **−₹21.52 per delivery**. The delivery fee waiver raised frequency by 14.85% and cost ₹12.48 of variable contribution per assigned user. Pause expansion and test paid delivery at high-volume stores.

[Decision memo](reports/CFO_Memo.pdf) · [12 answers with queries](reports/Answer_Table.csv) · [DuckDB SQL](sql/business_questions.sql) · [AI review](reports/AI_Judgment.md)

## Explore the results

![Executive Overview with city, hour and week filters](assets/screenshots/overview.png)

Select **Night** in Executive Overview to see the ₹21.52 loss per delivery. Open **Night Operations** and select a Bengaluru store to see how daily volume affects its share of fixed costs. **Answers and Quality** includes downloads for the report, CFO memo and AI judgment.

<details>
<summary>Four-week forecast and validation</summary>

![Demand forecast with a weekly break-even reference](assets/screenshots/forecast.png)

The forecast holds demand at 3,538 orders a week. At current unit economics, the network needs about 5,289 orders a week to break even. The shaded range shows planning scenarios.

</details>

## Repository guide

| Location | What to look for |
|---|---|
| [app.py](app.py), [overview](src/overview.py) and [pages](pages/) | Navigation, business metrics and drill-downs |
| [notebooks](notebooks/) | Eight notebooks from data quality to the demand forecast |
| [SQL](sql/business_questions.sql) | Supporting views and the twelve business queries |
| [Reports](reports/) | Decision memo, report, answer table and reconciliation checks |
| [Dashboard data](data/dashboard/) and [processed tables](data/processed/) | Aggregate inputs used by the dashboard and chat |
| [Source](src/) and [tests](tests/) | Data preparation, filters, AI integration and automated checks |
| [Assets](assets/) | Dashboard styling, chat interface and screenshots |

## Optional generative explanations

[AI setup and live check](AI_Setup.md) · Local Qwen via Ollama is detected automatically. Hosted OpenRouter (free models) or Gemini requires server-side configuration. The Use AI switch lets visitors choose direct analytics. Generated commentary is labeled separately. Model errors fall back to the existing dashboard engine.

## Run the dashboard

Use Python 3.12 from the repository root. The app reads the included aggregates, requires no secrets, and works without the raw dataset.

**Windows (PowerShell)**

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~
**macOS/Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

1. On the overview, choose city, hour band, launch weeks and assignment. Choose Night across all cities to reproduce 29,343 orders and 85.72% repeat.
2. In Night Operations, select a store to see its daily results. Night is fixed on that page.
3. A/B Experiment keeps every assigned user in the denominator. It shows the whole experiment to avoid conditioning on purchase.
4. Customer Analytics recalculates the order frequency distribution for the chosen period.
5. Answers and Quality gives the original full-study answers, queries and reconciliation tables.
6. Demand and Behaviour compares eight-week windows and projects four weeks after 22 November.

[Ask the data guide](Chat_Guide.md) · The draggable icon is available on all six pages. Ask for Q1–Q12 with SQL, custom metrics, comparisons, forecasts, experiment results and sensitivity scenarios. Search 118 aggregate tables and download supporting results. The assistant keeps eight questions per session. Include filters explicitly and verify the scope. No API key is needed for analytics or local generation.

## Reproduce the analysis

Download the [v1.1 competition dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) locally. Place the extracted files directly under data/raw so that data/raw/orders.csv exists. Keep raw, cleaned and individual activity files outside Git.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-analysis.txt
.\.venv\Scripts\python.exe -m jupyter lab
~~~

Run notebooks in numerical order, restarting each kernel first. 01 profiles the data, 02 cleans and matches refunds, 03 explores the launch, 04 builds the cost ledger, 05 exports and cross-checks SQL, 06 evaluates the experiment, 07 measures daytime behaviour and 08 compares forecasts. Run the following from the repository root afterwards.

~~~powershell
.\.venv\Scripts\python.exe -m src.prepare_dashboard_data
.\.venv\Scripts\python.exe -m src.bonus
.\.venv\Scripts\python.exe -m src.prepare_chat
.\.venv\Scripts\python.exe -m pytest -q
~~~

The tests cover page loads, filtered KPIs, chat and cost reconciliation. Two additional tests require the private inputs. They compare filtered repeat counts against individual histories and execute the 12 DuckDB queries. The dashboard does not use the optional local customer metrics script.

## Definitions and limitations

- All times use IST. The launch window is 28 September through 22 November 2026. Night is [00:00, 04:00). Order count means cleaned deliveries. No post-launch deliveries were placed from 04:00 to 05:59 IST. Both hours are classified as day. No per-order margin is defined for an empty hour, and the dataset does not explain the gap.
- Net GMV subtracts matched refunds. Contribution uses the supplied formula of 22% × (GMV − discount) + collected fees − hourly rider cost − ₹7 packaging − scheduled night costs. All 896 scheduled store-nights carried ₹2,300 each. The store ledger retains empty nights. This dataset has none.
- Repeat counts a customer at least twice within the filter selection. Each customer has one city and arm. The app uses a histogram for every nonempty combination of eight weeks, split by city, arm and band. This prevents double counting across weeks without publishing individual histories.
- The AOV difference is ₹0.99. The report shows a customer bootstrap 95% interval of −₹4.31 to ₹6.68. The dashboard also reports the delta-method interval of −₹4.21 to ₹6.19 (p = 0.708). Both include zero.
- Group allocations include shared store costs. Incremental promotion decisions use variable contribution. Daytime comparisons are exploratory. Forecast ranges are scenarios and have no estimated coverage.
- The report reflects this dataset snapshot. Review written conclusions and reference values before substituting another dataset.

## Deployment

Use a public GitHub repository, branch main, entry file app.py and Python 3.12. Deploy from the repository root with requirements.txt. Test all six pages signed out, including downloads and a store drill-down. Confirm the public report opens separately.

Gudavalli Achyuth · India AI Open, Round 2 · Data Analyst (Gen AI)
