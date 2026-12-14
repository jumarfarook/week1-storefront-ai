# Storefront AI – Intelligent Retail Analytics

Build a local Streamlit app for a fictional US online retailer. Use a reproducible CSV of tens of thousands of single-product orders for calendar 2025. Model seasonality, promotions, varied product prices and delayed refunds. Use USD throughout.

## Workflow and stack

1. Generate the CSV with Python and a fixed seed. Load it with pandas and validate the schema.
2. Build a light Streamlit interface with a compact header, shared filters and five sidebar views.
3. Add interactive Plotly charts, period tables and filtered downloads.
4. Review readability, currency and percentage labels, partial periods, filter consistency and empty states.
5. Use scikit-learn Isolation Forest for unusual days and sales share shifts. Use Apple Foundation Models through Swift for Sally on supported Macs. Keep calculations local and require no API key.

## Data and filters

- Full year, Holiday season and Custom dates read the bundled 2025 CSV. Current month simulates orders through the server date with a 30-day lookback for refunds. The simulation uses a separate seed each month.
- Apply region and category to orders before grouping. Retain zero-activity dates in the interval. If the entire selection has no purchases or refunds, show guidance instead of stale results.
- Default Overview and Regions & categories to Full year and Sales and Returns to Current month. Sally inherits the active selection. Carry an explicit date choice across pages until reset.

## Views and interactions

- Sally redirects unrelated requests to questions about the store’s sales, orders and refunds before offering date advice. Sally uses a local LLM for questions and follow-ups, with read-only filtered calculations, evidence tables, exports and session reset. Summer means June 1–August 31. Label partial coverage and offer a retry for the historical summer when appropriate.
- Sales and Returns show simulated daily and month-to-date amounts, counts, interval charts and downloadable transactions. For historical ranges, compare the last day with the selected range.
- Regions & categories ranks gross sales, highlights leaders and laggards, compares trends and flags unusual sales share gaps for investigation.
- Put an AI executive briefing above the Overview cards. Use filtered daily averages and one local model finding when available. Keep short or refund-only selections factual and hide the briefing for empty results.
- Overview shows gross sales, refunds, net sales and refund rate, sales versus returns trends and a holiday comparison.
- Combine time-series exploration and changes versus the previous period in one Overview chart. Flag partial periods in the table and leave undefined changes blank.
- Offer day, Monday-based week, calendar month and calendar quarter intervals on all four pages. Keep the date range independent of the interval.
- Paginate and sort Overview periods and transaction tables. Search transactions by order ID, category or region. Export all matching rows. Show all groups in the selected comparison table.
- Place shared filters in a top-right popover. Provide a holiday shortcut and reset. Display a clear message for no matching activity.

## Definitions and verification

Record sales on order dates and returns on refund dates. Net sales equal gross sales less refunds. Refund rate measures refund dollars divided by gross sales in the same window. The historical CSV excludes prior-year purchases. Exclude next-year refunds from this year's results. Define holiday season as November 1 through December 31. Compare daily averages against the selected nonholiday days to account for unequal durations.

Use the [regression checklist](TEST_SCENARIOS.md) to check totals across all time grains, delayed refunds, partial periods, holiday splits, missing denominators, empty data and UI interactions. Run locally and document setup, assumptions and limitations.
