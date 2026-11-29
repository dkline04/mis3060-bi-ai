# Design Critique with Claude

Critique by Claude of `dashboard/page1.png` and `dashboard/page2.png` (2026-11-29).

**Prompt used:** "Here are screenshots of both pages of my Power BI report. Audience: Wildcat Capital's managing director. Question: Where did 2024 AUM growth come from, markets or new money, and which client tiers and regions drove it? Critique each page against the Week 11 checklist (insight titles, sorting, one accent color, bars from zero, accessible color, clutter, labels) and give me your top three changes."

| # | Claude's suggestion | Decision (accept / adapt / reject) | Reason |
|---|---|---|---|
| 1 | Page 1 KPI numbers are shown to the cent ($12,729,572,078.86; 77,513,055.26; 2,007,087,286.60). A director can't read that at a glance. Show $12.73bn, 77.5M and 2.01bn. | Accept (done) | Same values, much easier to read. Changed only the KPI table's display units and decimals; the measures and the reconciliation are unaffected. |
| 2 | The caveat text box sits at the very top of page 1, where the headline should be. Put the insight title ("2024 AUM grew $2.08B: 4% came from new money, 96% from markets") at the top in large text and move the caveat to a small footnote at the bottom. | Reject | I kept the caveat at the top on purpose so the reader knows what Market Change means before looking at the numbers. The insight sentence is already the title of the first chart, right below the KPIs. |
| 3 | Data labels inside the grey bars are white, very small and hard to read, and the legends are tiny. Make labels dark and larger, or put them at the end of each bar. | Accept (done) | I replaced the small white labels inside the bars with dark total labels at the end of each bar, font size 12, in $ format (for example $1.58bn for UHNW and $0.06bn for Midwest). They stay readable on the small bars too. |
| 4 | Page 2 KPI values are also unformatted (Ending AUM 9,647,598,426.64; Avg AUM per Client 39,539,337.81; AUM-Weighted Alpha 0.01). Use the same short format as page 1. | Adapt | Page 1 now uses short numbers, but I kept full numbers on page 2 because it is the detail page, where someone drilling into a tier wants exact values. |
| 5 | Keep the colors: grey for Market Change and one blue accent for Net Flows works well, because the blue draws the eye to the small new-money piece, which is the story. Bars start at zero and are sorted. | Accept (no change needed) | Matches the Week 11 checklist: one accent color for the part of the story that matters, bars from zero, sorted largest to smallest. |

**One claim Claude made that was wrong:** In row 4, Claude said the AUM-Weighted Alpha of 0.01 on page 2 was just "unformatted" and suggested the same short number format as page 1. That was wrong: alpha is a ratio, so it needed a percent format, and a short number format would still have shown 0.01. I caught it with a follow-up question I could check. I gave Claude the original page2.png and asked "What is the UHNW AUM-weighted alpha for 2024, as a percent?" Claude answered about 1%. The reconciliation (`reports/kpi_reconciliation.csv`, AUM-Weighted Alpha / 2024 UHNW = 0.014097) shows the real value is 1.41%, so the rounded 0.01 hid 0.41 percentage points. I fixed it by formatting the measure as a percent, and page 2 now shows 1.41%.

## Before and after (accepted change: KPI number formatting on page 1)

| Before | After |
|---|---|
| ![before](before.png) | ![after](after.png) |
