# HW7 Design Plan: Where Did 2024 Growth Come From?

> **DRAFT.** Items marked `[FILL IN]` need your own work or results. Table and column names match your model. The numbers below come from `scripts/00_make_extract.py` and `01_reconcile_kpis.py` run on your hw05 data; the firm and tier figures also equal your HW6 Power BI values. They become "verified" once your HW7 Power BI export matches.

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

**What sits inside Market Change** (a rough check from `fact_transactions`, not a reconciled number): 2024 dividends were about $785M and advisory fees about $62M. So Market Change is investment gains plus dividends minus fees, not pure market performance. No client left during 2024, so departures don't distort the 2024 split.

**Design consequence:** Net Flows is tiny next to Market Change (about 1 to 26 at firm level), so on a plain stacked bar the Net Flows segment will be almost invisible. That is itself the message, but the reader also needs to see the small piece. Plan: label both segments with data labels, and add the "share from new money" % in the tooltip (or as a second small bar chart of Organic Growth Rate by tier).

---

## 2. Wireframes

Save a photo of a hand sketch (or a PowerPoint image) as `design/wireframe_page1.png` and `design/wireframe_page2.png`. The text layouts below are what to sketch.

### Page 1: Growth Drivers

```
+----------------------------------------------------------------------------+
| [A] Dynamic insight title: "2024 AUM grew $X; Y% came from net new money"  |
| [B] Caveat subtitle (Market Change = everything not explained by flows)    |
+-----------------+-----------------+-----------------+----------------------+
| [C] Ending AUM  | [D] Net Flows   | [E] Market      | [F] Organic Growth   |
|  vs LY (YoY %)  |                 |     Change      |     Rate             |
+-----------------+-----------------+-----------------+----------------------+
| [G] Waterfall: 2024 AUM bridge      | [H] Stacked bar: Net Flows vs Market |
|  Start AUM -> Net Flows -> Market   |     Change by CLIENT TIER            |
|  Change -> End AUM                  |     (right-click a tier to drill)    |
|                                     +--------------------------------------+
|                                     | [I] Stacked bar: Net Flows vs Market |
|                                     |     Change by REGION                 |
+-------------------------------------+--------------------------------------+
| [J] Slicer: Year (2024 saved)  |  [K] Slicer: Region (or Client Tier)      |
+----------------------------------------------------------------------------+
```

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| A | Text box / card with dynamic title | `[Page1 Insight Title]` | What is the one-line answer? |
| B | Text box | Static caveat text | What does Market Change include? |
| C | KPI card (new card visual) | `[Ending AUM]`, reference label `[AUM YoY %]` | How big is the business now and how fast did it grow? |
| D | Card | `[Net Flows]` | How much new money came in (net)? |
| E | Card | `[Market Change]` | How much growth came from everything else (mostly markets)? |
| F | Card | `[Organic Growth Rate]` | How fast are we growing from new money alone? |
| G | Waterfall | Category `Growth Bridge[Step]`, Y `[Bridge Value]` | How does last year's AUM become this year's? |
| H | Stacked bar (horizontal) | Y `dim_client[client_tier]`, X `[Net Flows]` + `[Market Change]` | Which tiers drove growth, and how? |
| I | Stacked bar (horizontal) | Y `dim_advisor[region]`, X `[Net Flows]` + `[Market Change]` | Which regions drove growth, and how? |
| J | Slicer (dropdown) | `dim_date[year]` | Which year? |
| K | Slicer (tile/buttons) | `dim_advisor[region]` | Focus on one region |

### Page 2: Segment Detail (drill-through)

```
+----------------------------------------------------------------------------+
| [<- Back]  [L] Dynamic subtitle: "Segment detail: Tier X, 2024"            |
+-----------+-----------+-----------+-----------+----------------------------+
| [M] End   | [N] End   | [O] Avg   | [P] Fee   | [Q] AUM-Weighted Alpha     |
|  AUM      |  Clients  |  AUM/Clnt |  Yield bps|     + Alpha Signal         |
+-----------+-----------+-----------+-----------+----------------------------+
| [R] Line chart: Ending AUM by year (or month) for this segment             |
+----------------------------------------------------------------------------+
| [S] Table: Top 10 clients by Ending AUM (data bars on Ending AUM)           |
+----------------------------------------------------------------------------+
```

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| L | Text box / card | `[Page2 Subtitle]` | Which segment and year am I looking at? |
| M–Q | Cards | `[Ending AUM]`, `[Ending Clients]`, `[Avg AUM per Client]`, `[Fee Yield (bps)]`, `[AUM-Weighted Alpha]` + `[Alpha Signal]` | How big, how many clients, how profitable, how well invested? |
| R | Line chart | X `dim_date[year]` (or month), Y `[Ending AUM]` | Is this segment's AUM trending up? |
| S | Table | `dim_client[Client Name]` (new column, see the DAX file), `[Ending AUM]`, `[Net Flows]`; Top N = 10 by `[Ending AUM]` | Who are the biggest clients in this segment? |
| — | Drill-through field | `dim_client[client_tier]`, Keep all filters = On | — |

---

## 3. Visual choices (Week 11 reasoning)

| Visual | Data types | # measures | Analysis type | Why this visual |
|---|---|---|---|---|
| KPI cards | Single numbers | 1 each (+1 comparison) | Status / single value | Fastest way to read a headline number; YoY comparison gives context. |
| Waterfall (G) | 1 categorical step + 1 measure | 1 (split into 2 parts) | Composition of a change | Designed for "how did we get from A to B"; shows flows and market as separate pieces of one change. |
| Stacked bar by tier (H) | Categorical (tier) | 2 | Comparison + composition | Compare tiers side by side and see each tier's split. Horizontal bars keep labels readable; sorted largest to smallest; bars start at zero. |
| Stacked bar by region (I) | Categorical (region) | 2 | Comparison + composition | Same design as H so the reader learns it once. |
| Line chart (R) | Time (year) | 1 | Trend over time | Lines are the standard for change over time. Ending AUM is a balance, so it is shown per year, never summed across years. |
| Table with data bars (S) | Categorical (client) | 2–3 | Ranking / lookup | Readers need exact names and values; data bars add quick visual ranking. |

**Principles applied:** one accent color (Net Flows in the accent, Market Change in neutral grey); bars sorted descending; axes from zero; insight titles rather than labels; color-blind-safe palette (blue/grey, not red/green); data labels in $M.

---

## 4. Interaction plan

- **Slicers:** `dim_date[year]` (dropdown, saved with 2024 selected) and `dim_advisor[region]`.
- **Edited interactions:** `[FILL IN after building]`. Suggested: the waterfall (G) should *not* filter the tier/region bars when clicked (set to "None"), because clicking a waterfall step has no meaningful filter. Tier and region bars cross-highlight each other (default).
- **Drill-through path:** Page 1 tier bar (H) → right-click a tier → Drill through → Segment Detail. Keep all filters = On, so year and region carry over. Optional: also add `dim_advisor[region]` as a drill-through field.
- **Tooltip:** `[Optional]` the tier bars show a tooltip with `[Ending AUM]`, `[AUM YoY %]` and `[Organic Growth Rate]`.

---

## 5. Prototype with Claude

- **Extract:** `scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows: year × tier × region). Column meanings in `data/README.md`.
- **Prompt to use in Claude Desktop** (attach `growth_extract.csv` and `data/README.md`):

  > "This is Wildcat Capital's AUM growth extract. ending_aum and ending_aum_ly are balances (point-in-time; never add them across years). net_flows and market_change are flows for the year. Propose at least three different visuals, each available in Power BI Desktop, that show how 2024 AUM growth splits into net flows vs. market change, overall and by client tier and region. Render each as an image."

- **Options Claude proposed:** `[FILL IN; save images as design/prototypes/option1.png, option2.png, option3.png]`

| Option | Visual | Week 11 assessment (data type, # measures, analysis type) | Verdict |
|---|---|---|---|
| 1 | `[FILL IN, e.g. waterfall]` | `[FILL IN]` | `[Build / Not build]` |
| 2 | `[FILL IN, e.g. stacked bar by tier]` | `[FILL IN]` | |
| 3 | `[FILL IN, e.g. 100% stacked / donut]` | `[FILL IN]` | |

- **What I will build and why:** `[FILL IN]`
- **What Claude got wrong:** `[FILL IN. Check especially: did it add ending_aum across years, or use a pie/donut for a split that includes a negative number?]`

---

## 6. Claude-assisted formatting measure (add after building Page 1)

**Measure chosen:** `[e.g. Page1 Insight Title, or Driver Bar Color]`

**Claude's draft:**
```DAX
[PASTE Claude's original draft here]
```

**My final DAX:**
```DAX
[PASTE your final version here]
```

**What I changed and why:** `[FILL IN, e.g. "Claude used SUM on a balance column; I replaced it with the [Ending AUM] measure so it respects the December snapshot."]`
