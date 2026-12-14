# Storefront AI regression checklist

Use this checklist for every regression run and before handing off app, analytics, or dataset changes. Start with a fresh copy of the [run record](#run-record). Keep results out of this reusable checklist.

## Setup and execution

1. Follow the [README](../README.md) to install dependencies. Work from the project root. Use the bundled [2025 orders](../data/orders.csv) unchanged. Record the server's local date for current-month checks.
2. Run the following commands. On Windows replace `.venv/bin/python` with `.venv\Scripts\python.exe`.

   ```sh
   .venv/bin/python -m pip check
   .venv/bin/python -m unittest -v
   .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
   ```

3. Expect no broken dependencies and a passing test suite. Reuse an existing server if it is running the current code. Open the printed URL in a fresh browser session. Run every browser scenario below even if the automated tests pass.
4. Record failures with the selected filters, steps, expected and actual values. After a fix, rerun the suite and affected browser scenarios. Report blocked or skipped checks separately. Only mark a scenario passed after observing its expected result.

## Historical baseline

Use **Full year**, **All regions**, and **All categories** for these values. Overview cards round dollars to whole units. Sales and Returns amount cards show cents. Compare exports to cents and displayed percentages to two decimal places. Derive expected totals from the CSV independently of the app.

| Check | Expected result |
| --- | --- |
| Orders and full refunds issued in 2025 | 57,407 orders and 6,802 refunds |
| Gross sales, refunds, net sales | $5,476,132.94, $614,949.10, $4,861,183.84 |
| Return rate | 11.23%, calculated as total refund dollars divided by gross sales |
| Holiday vs. other days | 61 vs. 304 days. Sales per day +74.6%, refunds per day +101.2%, return rate +1.65 percentage points |
| Highest and lowest regions | West $1,775,183.10 and Midwest $1,030,905.12 |
| Highest and lowest categories | Electronics $2,207,979.39 and Beauty $362,684.79 |

Count orders on purchase dates and refunds on issue dates. Exclude refunds issued after December 31. Sum in integer cents before formatting. If the dataset intentionally changes, verify new expectations independently and update the tests and baseline together.

## Automated coverage

Run from the project root so discovery includes the `test/` package. Automated Sally tests substitute controlled model responses. Use B19–B24 to check the live model on a supported Mac. The suite discovers the following cases in [test_app.py](../test/test_app.py), [test_accuracy.py](../test/test_accuracy.py) and [test_sally.py](../test/test_sally.py). Investigate missing tests even if the command reports success.

| ID | Test method | What must hold |
| --- | --- | --- |
| A01 | `test_totals` | Each interval reconciles to the CSV. Two partial weeks, holiday days, and delayed refunds are handled correctly. |
| A02 | `test_views` | Five pages, shared filters, monthly changes and reset work together. |
| A03 | `test_empty` | Every page clears stale metrics and explains an empty selection. |
| A04 | `test_activity` | Today and month-to-date sales and refunds match transaction amounts, counts and exports. |
| A05 | `test_month_boundary` | First-day refunds include purchases from the prior month. |
| A06 | `test_intervals_and_search` | Activity charts contain 365 days, 53 weeks, 12 months or 4 quarters. Pagination and search change the rows. |
| A07 | `test_rankings` | Group order, shares, refunds and trends reconcile. Opportunity scoring is repeatable and handles short, single-group and constant inputs. |
| A08 | `test_comparison` | Switching group and interval updates traces, details, summaries and single-group guidance. Reset restores categories. |
| A09 | `test_all_daily_filters` | Daily amounts and counts match an independent ledger for all 30 combinations of region and category, including All. |
| A10 | `test_overview_chart_and_csv` | All 48 combinations of four intervals, six metric selections and two display modes match the ledger in chart points and exported periods. |
| A11 | `test_holidays_and_spotlight` | Daily holiday averages, rate differences and the highlighted day's figures agree with source events. |
| A12 | `test_rankings_and_traces` | Every group’s daily trend, gross, refunds, net, orders, share and rate agree with the ledger. |
| A13 | `test_undefined_changes_and_refund_only` | Incomplete dates, zero denominators and refund-only periods have clear messages and correct exports. |
| A14 | `test_transaction_exports_and_controls` | West holiday exports match source IDs, values and refund delays. Sorts, page sizes and search work. |
| A15 | `test_opportunity_math` | Independent calculations reproduce flagged groups, dates, shortfalls and typical and observed shares. |
| A16 | `test_sally_totals` | Totals, filtered holiday sales and event dates reconcile to source activity. |
| A17 | `test_sally_limits` | Unsupported data, invalid grouping, unavailable dates and undefined rates produce guidance. |
| A18 | `test_sally_chat` | Follow-ups, exports, filter changes, failed model calls and New chat work. |
| A19 | `test_sally_advice` | Recommendations use calculated group values and acknowledge uncertainty. |
| A20 | `test_sally_editor` | One editor appears at a time. A typed first prompt opens follow-up mode and New chat restores the initial editor. |
| A21 | `test_sally_summer` | Validate summer dates, all five category totals, ranking follow-ups, partial selections and disjoint dates. |
| A22 | `test_sally_summer_retry` | A disjoint date range offers a summer retry that preserves the selected region. |
| A23 | `test_sally_scope` | Decline unrelated and unsupported topics before date advice. Keep relevant filter hints and follow-ups. |
| A24 | `test_sally_scope_ui` | Weather prompts produce only a polite redirect. The next sales question works. |
| A25 | `test_executive_briefing` | Overview shows the filtered briefing, preserves it across chart intervals and handles short, refund-only and empty selections. |

## Browser scenarios

Start each section with reset filters unless a scenario specifies otherwise. For B02, choose Holiday season explicitly before switching pages. For B03, set Custom dates explicitly so navigation preserves the test range. For historical checks on Sales or Returns, explicitly choose **Full year** on that page. Current-month figures vary by server date.

### Navigation and filters

- [ ] **B01** Open Overview. Confirm the baseline cards, five sidebar destinations, synthetic data label and USD units. Expand and collapse Metric definitions. Open and close the top-right Filters panel.
- [ ] **B02** Set Holiday season, West, Beauty. Visit all five pages. Confirm Nov 1–Dec 31, West and Beauty persist. Check chart totals and tables reflect the selection. Reset on Overview and confirm the full-year baseline returns.
- [ ] **B03** Choose Custom dates and only a start date. Expect an end-date prompt. Complete the range and check inclusive endpoints. Select Jan 1 twice, Midwest, Beauty. Every page must show an empty result without stale metrics. Reset to recover.

### Overview

- [ ] **B04** Switch Day, Week, Month and Quarter. Hover points, hide and restore a series via the legend, and compare dates and values with Period details. Weeks start Monday. Partial weeks are marked and holiday shading includes overlapping periods.
- [ ] **B05** Choose Quarter, Sales vs. returns, Change vs. previous. Q1 has no change. Hover Q4 and verify +43.18% sales and +63.06% returns. Switch to Return rate and verify changes use percentage points. Switch back to Trend.
- [ ] **B06** Check holiday performance against the baseline. Confirm the three holiday event labels. Filter to only November and December and expect guidance about selecting nonholiday dates.
- [ ] **B07** For Jan 1–3 choose Day, Returns, Change vs. previous. Expect a no-comparable-periods message and blank changes in the export. Choose Quarter for a single period and expect guidance to widen the range.
- [ ] **B08** Select Jan 26 only, South, Accessories, Return rate, Trend. Expect no gross sales, $47.66 in refunds, −$47.66 net in the CSV and an undefined rate. Confirm the Returns row has an earlier purchase date.
- [ ] **B09** On the full year, AI spotlight should highlight Dec 1 with 730 orders, $55,459 sales and $2,616 refunds. Check the displayed daily medians against the ledger. Select fewer than 14 days and confirm the minimum-duration message.

### Sales and Returns

- [ ] **B10** Reset on each page. Verify Current month, simulation label, first of month through today and both sets of KPI cards. Toggle Today and Month to date. Match row counts and summed amounts in each download to the cards. Check the Returns sales context and refund rate.
- [ ] **B11** Select Full year on each page and switch through all four intervals. Match tooltips to the corresponding Overview periods. Confirm Dec 31 and Selected dates use the correct transaction dates. Verify refund delay equals refund date minus purchase date.
- [ ] **B12** Choose Holiday season and West. Search by an existing order ID with a leading #, then category, then region. Search for `no-such-order`. Expect a clear message and disabled export. Clear search and confirm rows return.
- [ ] **B13** Try newest, oldest, highest and lowest transaction amounts. On Overview test newest, oldest, highest sales and most returns. Change page size to 10, 25 and 50 where available. Step forward and back, check row ranges, boundary buttons and reset to page one after filtering.

### Regions & categories

- [ ] **B14** Check both rankings against the baseline. Shares sum to approximately 100% per dimension after rounding. Switch Region and Category, then each interval. Match legend, group colors, chart values, performance rows and export to the selected breakdown.
- [ ] **B15** Select one region, then one category. Confirm each restricted dimension prompts for a wider comparison and the other dimension respects the filter. Reset restores both rankings.
- [ ] **B16** Verify both full-year AI opportunities against A15. Check the largest-gap dates, West on Jan 20 and Electronics on Sep 28. Confirm the UI describes gaps as overlapping comparisons, without promising revenue. Select fewer than 14 days and expect guidance.

### Downloads and rendering

- [ ] **B17** Trigger Export CSV on all four dashboard pages, including both comparison dimensions. Open the files. Check headers, units, dates, sort order, IDs where applicable, and all matching rows across pages. Search results must exclude unmatched rows. Reconcile sums with the relevant selection.
- [ ] **B18** Check a desktop and narrow viewport. Confirm navigation, filters, chart selectors, table scrolling, pagination and exports remain usable. Look for clipped labels, overlapping controls, blank charts, exceptions and browser console errors. Record the browsers and widths actually tested.

### Sally on a supported Mac

- [ ] **B19** With full-year filters, try the highest regional net sales suggestion. Expect West at $1,572,807.10. Follow with “What about the lowest?” and verify Midwest at $914,025.91. Expand the calculation data and export the answer.
- [ ] **B20** Start a new chat, ask about profit, and confirm no invented values. Change to Holiday season, West, Beauty, check that history clears, and ask for total gross sales. Expect $31,985.89.
- [ ] **B21** Reset to Full year and ask how many orders occurred on Black Friday. Expect 653 orders on Nov 28 alone. Ask for regional net sales opportunities and verify named groups against the calculation table.
- [ ] **B22** At laptop and phone widths, open Sally. The first editor must be visible without scrolling, between the welcome heading and starter questions. Type a multiline question and send with the up arrow. Verify the user bubble, answer, and visible pinned follow-up field. Submit a follow-up with Enter, then use New chat to restore the centered editor.
- [ ] **B23** Select Holiday season or a December-only window and ask “Which category had highest sales in Summer?” Expect guidance and no ranking. Choose **Use summer 2025 and retry**. Confirm June 1–August 31, Electronics $515,275.83. Reset to Full year, ask the same question and follow with “What about the lowest?” Expect Beauty $83,380.26 for the same summer.

- [ ] **B24** Start a new chat on Full year. Ask “What is the weather today?” Expect a polite redirect to store data without filter advice, calculation data or export. Ask “Which region had the highest net sales?” and expect West. Ask about the weather again, then “What about the lowest?” and expect Midwest. Verify that “Sales today?” still prompts for Current month on historical dates.

- [ ] **B25** On Overview check the AI executive briefing above the cards at desktop and phone widths. Full year shows +74.6% sales, +101.2% refunds and Electronics with a $33,066 gap over 36 flagged days, largest on Sep 28. Switch intervals and verify no change. Select Holiday season, West, Beauty and check $524.36 sales per day and 741 orders. Check the short, refund-only and empty selections from B07, B08 and B03. Confirm only Overview has a briefing.

## Run record

Copy this block into the handoff or test report. List individual IDs for exceptions. A range such as B01–B18 is appropriate only when every scenario in it passed.

```text
Date, server date and revision or workspace state
Environment, Python, browser and viewport sizes
Dependency check
Automated tests passed / run and failed IDs
Browser scenarios passed
Failed, blocked or skipped IDs and reasons
Discrepancies with reproduction steps, expected and observed results
Fixes and retest results
Remaining limitations
```
