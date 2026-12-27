# Ask the data | Zippto Night Owl

Open the round chat icon on any dashboard page. Drag it to reposition, expand the panel for wide tables, and press Escape to close it. The last eight questions stay in the Streamlit session across pages. Clear resets the conversation. The sidebar controls dashboard visuals only. Include the filters you want in the question and read the selection printed on the answer.

## Five quick demonstrations

1. **Ask “Q6”**. Open View SQL and expand Evidence. Day earns ₹97.17 per order. Night loses ₹21.52. Download the two results as CSV.
2. **Ask “Night orders in Mumbai week 3”**, then “Week 4 instead”. You should see 1,133 and 1,074. A new standalone question starts a fresh selection.
3. **Ask “Night margin per order by city”**, then “Which city lost the most money at night?”. Hyderabad is worst per order. Gurugram has the largest total loss.
4. **Ask “What if volume grows 20%?”**. The estimate assumes unchanged unit economics. Compare with “How many night orders to break even?”.
5. **Ask “Did free delivery work?”**, then “Novelty effect” and “Daytime spillover”. Discuss why the fee test cannot prove the effect of opening stores.

## Questions to try

| Area | Example |
|---|---|
| Business answers | All 12 questions • Q7 • SQL for Q12 |
| Raw data | How many raw rows have UTC timestamps? • Test orders • Duplicate rows • Refund matching |
| Comparison | Day vs night AOV • Compare night GMV in Mumbai vs Bengaluru |
| Multiple measures | Orders and GMV by city • Weekly night orders by city |
| Stores | Top 3 night stores by orders • SBEN01 night margin per order |
| Calendar | Orders before launch • Orders on September 28 • Orders from 12 am to 4 am • Weekly night share |
| Logistics | Night delivery time • Day late orders • Night on time • P95 delivery time |
| Promotion | Orders SAVE15 • Orders NIGHT15 • Average night delivery fee |
| Economics | Night cost per order • Total night contribution • Rider cost per night order |
| Buyers | Night repeat rate in Mumbai week 3 • Night conversion for control • Customer overlap |
| Experiment | Assignment balance • Experiment significance • AOV confidence interval • Lift by city |
| Risks | Experiment limitations • Retention • Should we continue free delivery? |
| Scenarios | What if we add ₹10? • What if we cut fixed costs by 25%? • Bengaluru break even |
| Planning | Forecast next 4 weeks • Forecast accuracy • CFO recommendation |
| Evidence | Browse reports • Show experiment weekly performance • Show city break even |

## Reading the results

- The normal window is 28 September through 22 November 2026. Launch week 1 starts 28 September. The full study starts 3 August. Night is 00:00 through 03:59 IST.
- For comparison charts, blue bars indicate nonnegative values and orange marks losses. Bar lengths show magnitude. The labels preserve the sign. The headline may show the overall measure or the first ranked group.
- Margin means contribution per order by default. Ask for total contribution to sum it. Net GMV deducts refunds. On-time uses the actual promise. Refund rate is rupees refunded divided by GMV.
- Repeat measures count customers once across selected weeks. Use only post-launch weeks, cities, arms and hour bands for unique customers and conversion. Individual histories are excluded.
- A scenario is a sensitivity calculation. Use one unambiguous change per question, specifying rupees or percentages. Added fees apply to every selected order. A flat fee replaces the observed average fee. No price elasticity is estimated.
- The forecast covers total night orders under unchanged operations. The range is illustrative. The 118 saved tables show full-study or precomputed results with their own scope.

## How it works

The English analytics engine can run independently or with a generative assistant. [AI setup](AI_Setup.md) explains local Ollama, hosted OpenRouter free models, optional Gemini, data use and automatic fallback. The model may request a rephrased analysis and explain the resulting card. It cannot execute generated SQL or code. It can misunderstand unfamiliar phrases or omit a qualifier. Verify the scope, especially for compound requests. Ask shorter questions when in doubt. When an answer is unavailable, browse reports or use the 12 checked queries. No customer identities or private data are required for the app.

- src/generative.py selects the configured provider, limits the supplied context and validates responses.
- src/chat.py connects the floating component to the session.
- src/questions.py recognizes requests and selects the evidence or calculation.
- src/evidence.py reads saved evidence and calculates fee and capacity scenarios.
- src/metrics_chat.py interprets supported filters and aggregates the selected rows.
- src/prepare_chat.py rebuilds the aggregate files from local inputs.
- tests/test_analyst.py checks official questions, calculations, follow-ups, unavailable data and report access.

Some written explanations contain values for the v1.1 dataset. Review them if the underlying data changes.
