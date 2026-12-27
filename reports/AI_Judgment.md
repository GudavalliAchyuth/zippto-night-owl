# AI assistance and checks

AI helped draft Streamlit components, SQL validation, the customer comparisons, the forecast and the written report. The supplied cost sheet determines which amounts enter contribution. AI-generated suggestions were checked against that sheet, the raw audit counts and the saved query outputs.

## A mistake and how it was caught

The earlier overview used a static night repeat total below interactive filters. The customer page also relied on a local file excluded from Git and fell back to an overall figure. This meant a city or week selection could still leave the overall 85.72% on screen. Reading the source and comparing the public file list exposed the issue.

The revised implementation combines each customer's orders over the chosen weeks before bucketing the totals. It stores only aggregate frequencies. The test compares those counts with a fresh customer-level grouping across 18 combinations of band, weeks, city and assignment. A separate Streamlit test checks that the display changes.

## Where judgment matters

- Deduplication must follow time and city normalization. A second source can describe the same instant in UTC. A refund is a separate transaction.
- Gross waived fees are not the incremental loss. A counterfactual based on the control group accounts for extra orders.
- The fee experiment identifies the effect of a waiver. It cannot prove that opening overnight creates a lasting habit.
- Only four one-step validation errors are available. The forecast range is an operational scenario, not a calibrated 95% interval.

## Optional generative chat

The original analytics engine builds the data cards. Generative AI can suggest a supported rephrasing and interpret business implications. The screen distinguishes the interpretation from the calculation and displays the rephrased question when used. A rewrite may still misinterpret a filter. Review the selection and source before acting. Automated tests use simulated responses for all three providers (OpenRouter, Ollama and Gemini), including outages and malformed output. Live generation needs a configured model.
