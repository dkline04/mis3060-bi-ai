# AI use log (HW8)

Workflow from ICE 13: **describe → run → check → understand → save**.

---

## Prompt 1: build the app from my ICE 13 and HW7 work (Claude, with code tools)

- **Prompt (2026-12-04):** I attached the HW8 brief and asked Claude to help with the assignment, using my repo (`ice13/` code, `hw06/` verified values, `hw07/` Power BI report).
- **What Claude did / what I used:**
  - Split my ICE 13 `wildcat_data.py` into `wildcat/data.py` (with `dim_benchmark`, the alpha parts, and `client_snapshots()`) and `wildcat/metrics.py` (with the new KPI functions).
  - Wrote `tests/test_metrics.py`, with my HW6 values as the expected numbers.
  - Wrote the four pages, `spec.md`, the design map and a first README.
  - Checked the numbers against `hw06/reports/pandas_values.csv` and my HW7 reconciliation: 2024 Ending AUM $12.73B, UHNW 244 clients, 36.14 bps, 1.41% alpha.
- **What I changed / did myself:** I didn't rewrite the code by hand. I put `hw08/` into my repo, deployed it to Streamlit Community Cloud, checked the live app, and took the page screenshots. Then I asked Claude for the screenshot comparison (Prompt 3) and the review (Prompt 4). The review led to the fixes listed there.
- **Errors Claude made that the checks caught:**
  1. **The audit table cited a test that did not exist.** The About page audit table cited `test_2024_tier_split` for the Retail and UHNW claims. Cross-checking each audit row against `tests/test_metrics.py` showed there was no such test yet. Claude added it: Retail net flows $44.2M, more than half of its $85.7M increase, and UHNW over 75% of the growth.
  2. **A chart title rounded away a fact.** The region insight title said "regions grew 19% to 20%". The real range is 19.3% to 20.5%, and the summary says "between 19% and 21%". The page output check caught it, and the title now uses one decimal.
  3. **A page would have crashed after a sidebar change.** The Client Explorer slider and the risk-profile options were first built from the *filtered* clients. A saved slider value could then fall outside the new range after a sidebar change, which is a Streamlit error. Now they come from all the data.

## Prompt 2: audited summary for the About page

- **What happened:** In the same session as Prompt 1, Claude drafted the summary from my verified 2024 numbers. These are the values checked by `tests/test_metrics.py`, from my HW6 and HW7 reconciliations: Ending AUM 12,729,572,078.86 (LY 10,644,971,737.00, YoY 19.58%), Net Flows 77,513,055.26, Market Change 2,007,087,286.60, Organic Growth 0.73%, Total Fees 48,714,005.93, Effective fee rate 45.5 bps, AUM-weighted alpha 1.45%, Retail net flows $44.2M of an $85.7M increase, UHNW +$1.58B, and regions +19.3% to +20.5%. The request was 120–150 words for the managing director, answering where 2024 growth came from, with one limitation.
- **What I used:** Claude's draft (136 words), now in `app_pages/about.py`.
- **What I changed:** I rewrote the opening to say the firm "grew to" $12.73B, changed "net new money" to "new client money" so it reads more plainly, and made the closing caution mention timing differences to match the new data limitation. I kept every number the same, so the audit table still applies.
- **Check:** every number maps to a metric function and a passing test (the audit table on the About page).

## Prompt 3: screenshot to page (Power BI vs. Streamlit)

- **Prompt (2026-12-05):** I sent Claude my four app screenshots (2024, default filters) and asked it to finish my log. Claude put my Streamlit Growth Overview screenshot next to my Assignment 7 Power BI Page 1 (`design/side_by_side.png`) and compared them: what matches, what is different, and what is missing.
- **What matched:** the KPI values are the same in both: Ending AUM $12.73B, Net Flows $77.5M, Market Change $2.01B, Organic Growth 0.73%, AUM YoY +19.6%. The tier split has the same values in both: UHNW $1.58B, HNW $418.4M (shown as $0.42bn in Power BI) and Retail $85.7M ($0.09bn). The region split has Northeast first in both, and both pages have the Market Change caveat.
- **What is different, on purpose:**
  - The flows-vs-market chart is a waterfall in Streamlit. In Power BI it was a clustered column chart.
  - AUM YoY % is the delta under the Ending AUM card. In Power BI it was a column in the KPI table.
  - Streamlit adds a Client tier filter and a five-year AUM trend.
  - Labels use "B" instead of "bn".
  - The region bars show $M with one decimal ($735.3M) instead of $0.74bn.
- **What is missing in Streamlit:** alt text. My Power BI visuals had dynamic alt text, but Plotly charts in Streamlit have none. The insight titles and the captions under the charts carry the same message in words.
- **What I used / changed:** I kept the differences above (they are listed in `spec.md`) and added the alt-text gap to the README's known limitations.

## Prompt 4: Claude Code review of the whole `hw08/` folder

- **Prompt (2026-12-05):** "Review the whole hw08/ folder for: correctness of balances vs. flows, caching, empty states, and deployment readiness (requirements, relative paths, config.toml at the repo root)."
- **Who ran it:** twice.
  1. Claude, with its code tools, in the same session that wrote the app. It found 5 things (README rows 1–5).
  2. **Me, in Claude Code in VS Code**, from the `hw08/` folder with the prompt above. It found 19 points. The new ones are in README rows 6–13: the flow vs. balance date mismatch, flows after clients left, the Client Explorer % label, possible "nan" labels, unpushed changes, the empty root `app.py`, version pins, and caching notes.
- **What I did with them:** I fixed the % label and the "nan" labels, documented the two data issues on the About page, pushed everything, and left the rest as won't fix with a reason (README table).
- **Error caught by checks:** with Retail and 2023 selected, the Growth Overview title said "119% came from new money, -19% from markets". AUM grew $43.6M, but markets went down $8.3M, so the "shares" were impossible. The check that ran every filter combination caught it. The title now shows dollars when one part is negative: "new money $51.9M, markets -$8.3M".
