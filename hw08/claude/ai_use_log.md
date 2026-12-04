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
- **What I changed:** TODO: what you changed after reading and running it yourself.
- **Errors Claude made that the checks caught:**
  1. **The audit table cited a test that did not exist.** The About page audit table cited `test_2024_tier_split` for the Retail and UHNW claims. Cross-checking each audit row against `tests/test_metrics.py` showed there was no such test yet. Claude added it: Retail net flows $44.2M, more than half of its $85.7M increase, and UHNW over 75% of the growth.
  2. **A chart title rounded away a fact.** The region insight title said "regions grew 19% to 20%". The real range is 19.3% to 20.5%, and the summary says "between 19% and 21%". The page output check caught it, and the title now uses one decimal.
  3. **A page would have crashed after a sidebar change.** The Client Explorer slider and the risk-profile options were first built from the *filtered* clients. A saved slider value could then fall outside the new range after a sidebar change, which is a Streamlit error. Now they come from all the data.

## Prompt 2: audited summary for the About page

- **What happened:** In the same session as Prompt 1, Claude drafted the summary from my verified 2024 numbers. These are the values checked by `tests/test_metrics.py`, from my HW6 and HW7 reconciliations: Ending AUM 12,729,572,078.86 (LY 10,644,971,737.00, YoY 19.58%), Net Flows 77,513,055.26, Market Change 2,007,087,286.60, Organic Growth 0.73%, Total Fees 48,714,005.93, Effective fee rate 45.5 bps, AUM-weighted alpha 1.45%, Retail net flows $44.2M of an $85.7M increase, UHNW +$1.58B, and regions +19.3% to +20.5%. The request was 120–150 words for the managing director, answering where 2024 growth came from, with one limitation.
- **What I used:** Claude's draft (136 words), now in `app_pages/about.py`.
- **What I changed:** TODO: edit it into your own voice and say what you changed (keep it 120–150 words, and don't change any number without re-checking it in the audit table).
- **Check:** every number maps to a metric function and a passing test (the audit table on the About page).

## Prompt 3: screenshot to page (TODO)

- **Prompt:** TODO, e.g. give Claude Desktop `design/powerbi_page1_growth_drivers.png` and ask: "Compare this Power BI page with my Streamlit Growth Overview screenshot. What is missing or different?"
- **What I used / changed:** TODO

## Prompt 4: Claude Code review of the whole `hw08/` folder (TODO)

- **Prompt:** "Review the whole hw08/ folder for: correctness of balances vs. flows, caching, empty states, and deployment readiness (requirements, relative paths, config.toml at the repo root)."
- **Findings:** logged with fix / won't fix in `README.md`, under *Claude Code review findings*.
