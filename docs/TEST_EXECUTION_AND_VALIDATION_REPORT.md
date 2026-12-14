# Test Execution and Validation Report

**Storefront AI – Intelligent Retail Analytics** · December 13, 2026

**Overall status** — Passed. All 24 automated tests and 24 browser scenarios passed.

| Run details | Value |
| --- | --- |
| Test and server date | December 13, 2026 (EST) |
| Environment | macOS 26.5.1, Python 3.9.6, Streamlit 1.50.0 |
| Browser | Codex in-app browser, including 1366 × 768 and 390 × 844 viewports |
| Dataset | [57,407 synthetic retail orders](../data/orders.csv) for 2025 and a separate December 2026 simulation |
| Version tested | Base commit `e7c31e9` plus the Sally guardrails, tests and documentation checked in with this report |
| Test procedure | [Regression checklist and expected results](TEST_SCENARIOS.md) |

## 1. Test execution summary

| Test category | Total | Passed | Failed |
| --- | ---: | ---: | ---: |
| Application functionality | 8 | 8 | 0 |
| Data accuracy and reconciliation | 7 | 7 | 0 |
| Sally AI chat agent | 9 | 9 | 0 |
| Browser and UI scenarios | 24 | 24 | 0 |
| **Total** | **48** | **48** | **0** |

- **Pass rate** — 100%. No failed, blocked or skipped cases remained.
- **Automated test execution time** — 12.182 seconds, excluding browser testing.
- **CSV exports validated** — 13 of 13.
- **Dependency validation** — Passed. No broken requirements.
- **Browser console errors observed** — 0.

## 2. Functional test results

The automated suite used [application tests](../test/test_app.py), [independent accuracy checks](../test/test_accuracy.py) and [Sally tests](../test/test_sally.py).

| Test ID | Test scenario | Result |
| --- | --- | --- |
| A01 | Sales and returns aggregation | Pass |
| A02 | Navigation and shared filters | Pass |
| A03 | Empty dataset handling | Pass |
| A04 | Today’s and month-to-date transactions | Pass |
| A05 | Month-boundary refund calculations | Pass |
| A06 | Chart intervals, pagination and search | Pass |
| A07 | Regional and category rankings | Pass |
| A08 | Comparison views and AI spotlight | Pass |
| A09 | All 30 region and category filter combinations | Pass |
| A10 | All 48 chart and metric combinations | Pass |
| A11 | Holiday performance and anomaly detection | Pass |
| A12 | Ranking and trend accuracy | Pass |
| A13 | Zero denominators and refund-only periods | Pass |
| A14 | Transaction exports and table controls | Pass |
| A15 | AI opportunity calculations | Pass |
| A16 | Sally’s sales and refund calculations | Pass |
| A17 | Unsupported questions and data limitations | Pass |
| A18 | Conversation history and follow-up questions | Pass |
| A19 | AI recommendations grounded in data | Pass |
| A20 | Chat editor visibility and interaction | Pass |
| A21 | Summer date interpretation | Pass |
| A22 | Summer date correction and retry | Pass |
| A23 | AI topic restrictions and guardrails | Pass |
| A24 | Polite rejection of unrelated questions | Pass |

## 3. Data accuracy validation

An independent ledger built from the original CSV verified the dashboard calculations. Sales count on the purchase date and full refunds count on the issue date. The annual figures exclude refunds issued after December 31, 2025.

| Business metric | Verified result | Status |
| --- | ---: | --- |
| Total orders | 57,407 | Pass |
| Gross sales | $5,476,132.94 | Pass |
| Total refunds issued | 6,802 | Pass |
| Refund amount | $614,949.10 | Pass |
| Net sales | $4,861,183.84 | Pass |
| Return rate | 11.23% | Pass |
| Highest-selling region | West – $1,775,183.10 | Pass |
| Lowest-selling region | Midwest – $1,030,905.12 | Pass |
| Highest-selling category | Electronics – $2,207,979.39 | Pass |
| Lowest-selling category | Beauty – $362,684.79 | Pass |

## 4. Holiday performance validation

The holiday period covers November 1 through December 31, 2025. The comparison uses daily averages for dollar amounts because the two periods have different lengths. The return rate divides total refund dollars by total gross sales for each period.

| Metric | Nonholiday | Holiday | Change |
| --- | ---: | ---: | ---: |
| Reporting days | 304 | 61 | — |
| Average daily sales | $13,340.59 | $23,288.44 | +74.6% |
| Average daily refunds | $1,441.08 | $2,899.36 | +101.2% |
| Return rate | 10.80% | 12.45% | +1.65 percentage points |

All holiday calculations matched the source dataset.

## 5. AI chat agent validation

Automated tests used controlled model responses. Browser tests exercised Sally with the live, on-device Apple Foundation Models language model.

| User question | Verified response | Result |
| --- | --- | --- |
| Which region had the highest net sales? | West – $1,572,807.10 | Pass |
| What about the lowest? | Midwest – $914,025.91 | Pass |
| Which category had highest sales in Summer? | Electronics – $515,275.83 | Pass |
| What about the lowest? | Beauty – $83,380.26 | Pass |
| How many orders occurred on Black Friday? | 653 orders | Pass |
| What is our profit? | Politely declined because the dataset lacks the required information | Pass |
| What is the weather today? | Politely redirected to sales-related questions | Pass |
| Sales today? | Provided appropriate date-filter guidance | Pass |

Sally preserved the last valid sales question after an unrelated request. Summer rankings and follow-ups used June 1 through August 31. When holiday filters excluded summer, Sally offered a retry before switching dates.

## 6. Browser and user experience testing

| Test scenarios | Coverage | Result |
| --- | --- | --- |
| B01–B03 | Navigation, global filters and empty states | Pass |
| B04–B09 | Charts, comparisons, holidays and anomaly detection | Pass |
| B10–B13 | Sales, returns, search, sorting and pagination | Pass |
| B14–B16 | Regional and category performance | Pass |
| B17–B18 | CSV downloads and responsive layouts | Pass |
| B19–B24 | Live AI responses, chat interface and guardrails | Pass |

Responsive checks used desktop and mobile viewport sizes in the in-app browser, including 1366 × 768 and 390 × 844. The 13 downloaded files comprised four Overview exports, five transaction exports, two group rankings and two Sally answers. All reconciled with the corresponding historical or simulated data.

## 7. Bugs found and regression testing

| # | Bug identified | Resolution | Retest |
| --- | --- | --- | --- |
| 1 | Sally used December data for summer-related questions. | Added explicit seasonal date validation and retry guidance. | Passed |
| 2 | The initial chat prompt was difficult to locate. | Introduced a centered prompt editor and pinned follow-up input. | Passed |
| 3 | An accuracy test expected infinite percentage changes when the previous value was zero. | Corrected the reference calculation to handle undefined changes. | Passed |
| 4 | Sally suggested changing date filters for unrelated weather questions. | Added topic validation before date interpretation and polite refusal messages. | Passed |

## 8. Conclusion

All 48 documented test cases passed during the regression cycle. The tested workflows produced consistent financial calculations, reliable filtering, accurate CSV exports and usable responsive layouts. Sally declined the unrelated questions tested and retained the context of valid sales questions.

The testing process demonstrated how AI-assisted development can support iterative feature development, automated regression testing, defect identification and validation of AI-generated responses.

**Testing limitations** — Validation used synthetic data and the local development environment. Production load testing, cross-browser compatibility testing and comprehensive security testing were outside this test cycle.

**Project note** — The run included the local Sally guardrail enhancements before they were pushed to GitHub. No application code changed during the test run.
