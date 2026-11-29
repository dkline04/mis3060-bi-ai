# HW7 Design Plan: Where Did 2024 Growth Come From?

> Numbers below come from `scripts/00_make_extract.py` and `01_reconcile_kpis.py` on the hw05 data, and are verified: all 43 Power BI values for 2024 match (see `reports/kpi_reconciliation.csv`).

---

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, a busy senior reader who wants the answer first and detail only on request.
- **Question:** Where did 2024 AUM growth come from (market performance or net new money), and which client tiers and regions drove it?
- **10-second takeaway:** "AUM grew $2.08B (+19.6%) in 2024, and about 96% of it came from markets, not new money. UHNW clients and the Northeast and Mid-Atlantic regions delivered most of the growth; Retail is the only segment where new money is a big share (about half its growth)."

**The 2024 split by tier** (pandas, from `reports/pandas_values.csv`):

| Scope | AUM change | Net Flows | Market Change | Share from new money |
|---|---:|---:|---:|---:|
| Firm | $2,084.6M | $77.5M | $2,007.1M | 3.7% |
| UHNW | $1,580.6M | $8.1M | $1,572.5M | 0.5% |
| HNW | $418.4M | $25.2M | $393.1M | 6.0% |
| Retail | $85.7M | $44.2M | $41.5M | 51.6% |

**By region** (from `data/growth_extract.csv`, 2024 rows summed to region):

| Region | AUM change | Net Flows | Market Change | Share from new money | AUM YoY % |
|---|---:|---:|---:|---:|---:|
| Northeast | $735.3M | $32.2M | $703.1M | 4.4% | 19.4% |
| Mid-Atlantic | $621.0M | $22.2M | $598.8M | 3.6% | 19.8% |
| Southeast | $496.0M | $16.8M | $479.3M | 3.4% | 19.3% |
| West | $171.8M | $4.6M | $167.3M | 2.7% | 20.4% |
| Midwest | $60.5M | $1.8M | $58.7M | 3.0% | 20.5% |

Every region grew 19–21%, so the region differences come from size, not speed. The real contrast is by tier (Retail's new-money share).

**What sits inside Market Change** (a rough check from `fact_transactions`, not a reconciled number): 2024 dividends were about $785M and advisory fees about $62M. So Market Change is investment gains plus dividends minus fees, not pure market performance. No client left during 2024, so departures don't distort the 2024 split. I checked this in `hw05/fact_portfolio_snapshot.csv`: the December 2023 and December 2024 snapshots hold the same 2,325 client IDs, with none dropped and none added.

**Design consequence:** Net Flows is tiny next to Market Change (about 1 to 26 at firm level), so on a plain stacked bar the Net Flows segment will be almost invisible. That is itself the message, but the reader also needs to see the small piece. Plan: label both segments with data labels, and add the "share from new money" % in the tooltip (or as a second small bar chart of Organic Growth Rate by tier).

---

## 2. Wireframes

`design/wireframe_page1.png` and `design/wireframe_page2.png` label every visual, its fields and measures, and the question it answers.

### Page 1: Growth Drivers

![Page 1 wireframe](design/wireframe_page1.png)

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| B | Text box | Static caveat text | What does Market Change include? |
| J | Slicer (dropdown) | `dim_date[year]`, saved = 2024 | Which year? |
| K | Slicer (dropdown) | `dim_advisor[region]`, All | Focus on one region |
| C–F | KPI row (one-row table) | `[Ending AUM]`, `[Net Flows]`, `[Market Change]`, `[Organic Growth Rate]`, `[AUM YoY %]` | How big is the business, and how much growth was new money vs markets? |
| G | Clustered column chart | Y `[Net Flows]`, `[Market Change]`; title = `[Page1 Insight Title]` (fx) | Did 2024 growth come from markets or new money? |
| H | Stacked bar (horizontal) | Y `dim_client[client_tier]`, X `[Net Flows]` + `[Market Change]`, sorted by Market Change desc | Which tiers drove growth, and how? |
| I | Stacked bar (horizontal) | Y `dim_advisor[region]`, X `[Net Flows]` + `[Market Change]`, sorted by Market Change desc | Which regions drove growth, and how? |

### Page 2: Segment Detail (drill-through)

![Page 2 wireframe](design/wireframe_page2.png)

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| L | KPI table title | `[Page2 Subtitle]` (fx) | Which segment and year am I looking at? |
| M–Q | KPI row (one-row table) | `[Ending AUM]`, `[Ending Clients]`, `[Avg AUM per Client]`, `[Fee Yield (bps)]`, `[AUM-Weighted Alpha]` (shown as %), `[Alpha Signal]` | How big, how many clients, how profitable, how well invested? |
| R | Line chart | X `dim_date` date hierarchy (monthly), Y `[Ending AUM]`; title = `[Trend Insight Title]` (fx) | Is this segment's AUM trending up during the year? |
| S | Table | `dim_client[first_name]`, `dim_client[last_name]`, `[Ending AUM]` (data bars), `[Net Flows]`; Top N = 10 by `[Ending AUM]` | Who are the biggest clients in this segment? |
| — | Drill-through field | `dim_client[client_tier]`, Keep all filters = On | — |

**Changes from the first plan:** the KPIs are one-row tables instead of separate Card visuals (same measures and values). The waterfall became a clustered column chart (see section 5). The Top 10 table shows first and last name in two columns instead of a combined Client Name column.

---

## 3. Visual choices (Week 11 reasoning)

| Visual | Data types | # measures | Analysis type | Why this visual |
|---|---|---|---|---|
| KPI row (C–F, M–Q) | Single numbers | 1 per column | Status / single value | The fastest way to read headline numbers. Page 1 shows short units ($12.73bn, 77.5M) so a director can read them at a glance. |
| Column chart (G) | 2 measures, no category | 2 | Comparison of parts of one change | Two bars side by side make the 77.5M vs 2.01bn contrast obvious. Starts at zero, so the tiny Net Flows bar is honest: that *is* the message. |
| Stacked bar by tier (H) | Categorical (tier) | 2 | Comparison + composition | Compare tiers and see each tier's split. Horizontal bars keep labels readable; sorted largest to smallest; bars start at zero. |
| Stacked bar by region (I) | Categorical (region) | 2 | Comparison + composition | Same design as H so the reader learns it once. |
| Line chart (R) | Time (month) | 1 | Trend over time | Lines are the standard for change over time. Ending AUM is a balance, so each point is that month's snapshot, never a sum across months. |
| Table with data bars (S) | Categorical (client) | 2 | Ranking / lookup | Readers need exact names and values; data bars add a quick visual ranking. |

**Principles applied:** one accent color (Net Flows in blue `#1F5FA8`, Market Change in grey `#B0B7C3`); bars sorted descending; axes from zero; insight titles instead of plain labels; color-blind-safe palette (blue/grey, not red/green); gridlines off.

---

## 4. Interaction plan

- **Slicers:** `dim_date[year]` (dropdown, saved with 2024 selected) and `dim_advisor[region]` (dropdown, All).
- **Edited interactions:** the growth split column chart (G) is set to **None** on both bar charts (H and I). G has no category to filter by, so clicking it should not change the bars. The tier and region bars keep the default cross-highlighting.
- **Drill-through path:** Page 1 tier bar (H) → right-click a tier → Drill through → Segment Detail. Keep all filters = On, so the year and region carry over. The back button returns to Page 1. Tested on UHNW: the subtitle reads "Segment detail: UHNW clients, 2024" with 244 clients.
- **Tooltip:** default tooltips (no custom tooltip page).

---

## 5. Prototype with Claude

- **Extract:** `scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows: year × tier × region). Column meanings are in `data/README.md`.
- **Prompt given to Claude** (with `growth_extract.csv` and `data/README.md`):

  > "This is Wildcat Capital's AUM growth extract. ending_aum and ending_aum_ly are balances (point-in-time; never add them across years). net_flows and market_change are flows for the year. Propose at least three different visuals, each available in Power BI Desktop, that show how 2024 AUM growth splits into net flows vs. market change, overall and by client tier and region. Render each as an image."

- **Options Claude proposed** (images in `design/prototypes/`):

| Option | Visual | Week 11 assessment (data type, # measures, analysis type) | Verdict |
|---|---|---|---|
| 1 ([option1.png](design/prototypes/option1.png)) | Waterfall: 2023 AUM → Net Flows → Market Change → 2024 AUM | 1 measure split into steps; composition of a change. Clear story, but in Power BI it needs an extra "bridge step" table that is not in the model, and the $77.5M step is almost invisible next to $10.6B bars. | Not build |
| 2 ([option2.png](design/prototypes/option2.png)) | Stacked bar by client tier | Categorical + 2 measures; comparison + composition. Shows both size and split; works the same way for region. | **Build** (tier and region) |
| 3 ([option3.png](design/prototypes/option3.png)) | 100% stacked bar: share of growth from new money, by tier and region | Categorical + 2 measures as shares; composition only. Makes Retail's 51.6% new-money share stand out, but hides how big each segment's growth is. | Not build (good insight, kept in the summary text) |

- **What I built and why:** Option 2 for tiers and regions, because the director needs both "how much" and "from where" in one view, plus a simple two-bar column chart (Net Flows vs Market Change) for the firm-level split instead of the waterfall. It needs no extra table and makes the 4% / 96% contrast obvious.
- **What Claude got wrong:** the waterfall (Option 1) assumed a `Growth Bridge[Step]` table that does not exist in the model; Power BI's waterfall cannot use two separate measures as steps without one. Claude did *not* add `ending_aum` across years: each balance in the prototypes is a single year's December snapshot.

![Option 1](design/prototypes/option1.png)
![Option 2](design/prototypes/option2.png)
![Option 3](design/prototypes/option3.png)

---

## 6. Claude-assisted formatting measure

**Measure chosen:** `Page1 Insight Title` (dynamic title on the growth split column chart, set with Title > fx > Field value).

**Claude's draft:**
```DAX
Page1 Insight Title =
VAR _chg   = [AUM Change]
VAR _share = [Flows Share of Growth]
VAR _yr    = [Selected Year]
RETURN
    IF (
        ISBLANK ( _chg ),
        "Select a year to see where growth came from",
        _yr & " AUM " & IF ( _chg >= 0, "grew ", "fell " )
            & FORMAT ( ABS ( _chg ) / 1e6, "$#,0.0" ) & "M: "
            & FORMAT ( _share, "0%" ) & " from net new money, "
            & FORMAT ( 1 - _share, "0%" ) & " from markets"
    )
```

**My final DAX:**
```DAX
Page1 Insight Title =
VAR _chg = [AUM Change]
VAR _share = [Flows Share of Growth]
RETURN IF ( ISBLANK ( _chg ), "Select a year to see where growth came from",
    [Selected Year] & " AUM " & IF ( _chg >= 0, "grew ", "fell " )
    & FORMAT ( ABS ( _chg ) / 1e9, "$#,0.00" ) & "B: " & FORMAT ( _share, "0%" )
    & " came from new money, " & FORMAT ( 1 - _share, "0%" ) & " from markets" )
```

**What I changed and why:** Claude's draft showed the change in millions ("2024 AUM grew $2,084.6M: 4% from net new money, 96% from markets"). A four-digit millions figure is hard to read in a title, so I switched to billions with two decimals: "2024 AUM grew $2.08B: 4% came from new money, 96% from markets". It still falls back to a prompt when no single year is selected.
