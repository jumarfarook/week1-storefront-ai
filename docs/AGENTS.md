# Storefront agent guide

These rules apply throughout Storefront. Start with the [README](../README.md) for setup, the [plan](plan.md) for expected behavior, and the [architecture diagram](architecture.md) for data flow. Inspect the relevant code and tests before making changes.

## Repository layout

All paths below are relative to the project root.

| Path | Responsibility |
| --- | --- |
| `app.py` | Streamlit controls, session state, caching, Plotly charts, tables, summaries, and downloads |
| `chat-agent/sally_ui.py`, `chat-agent/sally.py`, `chat-agent/Sally.swift` | Chat, bounded analysis, and on-device LLM |
| `test/test_sally.py` | Chat and calculation tests using controlled model responses |
| `table_ui.py` | Shared table presentation, search, sorting, pagination, and CSV export |
| `analytics_core.py` | CSV validation, shared date and metric definitions, daily activity, period aggregation, and anomaly detection |
| `generate.py` | Seeded synthetic order generator |
| `data/orders.csv` | Bundled demo orders, one row per purchase |
| `test/test_app.py` | Calculation tests and Streamlit AppTest scenarios |
| `test/test_accuracy.py` | Independent CSV ledger, chart and export reconciliation, and AI summary checks |
| `.streamlit/config.toml` | App theme and runtime settings |
| `requirements.txt` | Pinned direct dependencies |
| `README.md`, `AGENTS.md` | Setup and documentation index, plus the agent entry point |
| `docs/` | Project plan, architecture, regression checklist, and this guide |

## Working conventions

- Keep edits focused on the request. Preserve unrelated work and review the changed files before handoff.
- Follow the existing Python style. Use four spaces, `snake_case` for functions and variables, and `UPPER_CASE` for constants. Keep syntax compatible with the Python versions in the README.
- Put reusable transformations in `analytics_core.py`. Keep dashboard controls in `app.py`, shared table rendering in `table_ui.py` and chat presentation in `chat-agent/sally_ui.py`. Load the hyphenated chat package with `import_module` from outside the package and use relative imports inside it. Reuse shared metric names, date boundaries, and aggregation functions across views.
- Keep the app runnable locally after installation. Pin any new direct dependency in `requirements.txt` and document setup changes. Keep credentials, private data, virtual environments, and caches out of version control.
- Use synthetic data only. Running `generate.py` replaces the bundled CSV. Regenerate only for intentional dataset changes, preserve reproducibility, and update related tests and documentation together. Use small in-memory fixtures for edge cases.

## Analytics and interface guardrails

- Apply region and category filters to orders before grouping. Count purchases on order dates and full refunds on refund dates. Include refunds for earlier purchases when the refund date falls in the selected window.
- Keep money in integer cents when summing order amounts. Calculate net sales as gross sales minus refunds. Calculate return rate as 100 × total refunds divided by total gross sales for the period. Never average daily percentages.
- Keep zero-denominator ratios and changes undefined. Show a dash or blank for missing values. Express rate changes in percentage points and other changes as percentages of the absolute prior value.
- Use inclusive dates, Monday–Sunday weeks, calendar months, and calendar quarters. Flag partial periods. For the 2025 demo, compare November 1–December 31 with other selected days using daily averages for dollar amounts.
- Preserve explicitly selected filters across Overview, Sales, Returns, Regions & categories, and Sally. Label USD, counts, percentages, and percentage points. Match exports to the filtered table. Show a clear message for no activity and preserve days with refunds alone.
- Keep Sally local and read-only. Respect the active date range, including June–August for summer. Offer an explicit retry before switching to historical summer dates. Calculate values in Python, never execute model output, and verify the live model separately from mocked tests.
- Keep AI spotlight local and deterministic. Require at least 14 selected days for Overview. For share opportunities, require 14 days with sales and two selling groups. Describe observed values and avoid claims about causes or recoverable revenue.

## Before handing off

1. For every regression run and before handing off app, analytics, or dataset changes, follow [TEST_SCENARIOS.md](TEST_SCENARIOS.md). Run the automated suite and the browser checklist. Include the run record in the handoff.
2. Add or update tests and scenario IDs together when behavior changes. Independently verify changes to baseline values against the source data.
3. After fixes, rerun the suite and affected browser scenarios. Explicitly report failed, blocked and skipped checks by ID.
4. Update the README for setup or usage changes, the plan for revised requirements, and the architecture diagram for changes to data flow. Keep links relative to the file containing them.
5. Summarize changes, checks performed, and any remaining limitations. Identify checks you could not run.
