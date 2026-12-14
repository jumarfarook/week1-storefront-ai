# Storefront AI – Intelligent Retail Analytics

Storefront AI is a local dashboard for exploring sales and refunds at a fictional US online retailer. The included [CSV](data/orders.csv) contains 57,407 synthetic orders from 2025. Compare holiday sales with the rest of the year, investigate unusual shifts in sales and refunds, and ask Sally questions about the data using an on-device language model.

## Project documentation

| Guide | What it covers | When to use it |
| --- | --- | --- |
| [Project plan](docs/plan.md) | Project goals, dashboard requirements, and metric definitions | Check the intended behavior before planning a feature or changing a calculation. |
| [Architecture](docs/architecture.md) | A Mermaid diagram and the flow from CSV through pandas to charts, exports, and AI summaries | Trace a result or decide which module to change. |
| [Agent guide](docs/AGENTS.md) | Repository layout, coding conventions, data guardrails, and verification steps | Agents should read this before editing and use its checklist before handing off changes. |
| [Regression checklist](docs/TEST_SCENARIOS.md) | Automated coverage, browser steps, verified totals and run record | Follow for every regression run and before handing off changes. |
| [Test execution and validation report](docs/TEST_EXECUTION_AND_VALIDATION_REPORT.md) | December 13, 2026 results for 48 cases and 13 CSV exports | Review the verified figures, bug fixes and testing limitations. |

## Project structure

```text
.
├── app.py                     Streamlit entry point, filters and dashboard views
├── analytics_core.py          Data loading, metrics and anomaly detection
├── table_ui.py                Table formatting, search, sorting and pagination
├── generate.py                Seeded historical and simulated orders
├── data/
│   └── orders.csv             Bundled 2025 history
├── chat-agent/
│   ├── __init__.py
│   ├── sally_ui.py            Chat interface, history and answer exports
│   ├── sally.py               Question handling and calculations
│   └── Sally.swift            Apple Foundation Models helper
├── test/
│   ├── __init__.py
│   ├── test_app.py            Streamlit and analytics checks
│   ├── test_accuracy.py       Independent CSV reconciliation
│   └── test_sally.py          Chat tests with a simulated model
├── docs/
│   ├── plan.md
│   ├── architecture.md
│   ├── AGENTS.md
│   ├── TEST_SCENARIOS.md
│   └── TEST_EXECUTION_AND_VALIDATION_REPORT.md
├── .streamlit/
│   └── config.toml            Theme, toolbar and usage settings
├── .gitignore
├── requirements.txt
└── README.md
```

The virtual environment, Python caches and compiled Sally helper are local build artifacts. Git ignores them.

## Clone the project

If you already have the project folder, open a terminal there and skip to setup. Otherwise, install Git and clone the public repository.

```sh
git clone https://github.com/jumarfarook/week1-storefront-ai.git
cd week1-storefront-ai
```

## Set up and run

Use Python 3.9–3.12 with pip. Run commands from the project root, the directory containing [app.py](app.py). The four analytics views work offline once dependencies are installed. [Sally](#chat-with-sally) also requires a supported Mac. No database or API key is required.

### macOS or Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open [Storefront AI](http://127.0.0.1:8501) or use the URL printed in the terminal if that port is busy. Press **Ctrl+C** to stop the server. For subsequent launches, run just the Streamlit command.

## Test and regenerate the data

Run the [UI tests](test/test_app.py), [accuracy checks](test/test_accuracy.py), and [Sally tests](test/test_sally.py) together. The accuracy suite reads the historical CSV independently and reconciles daily filters, chart values, period changes, holiday metrics, transaction exports, and opportunity calculations. On Windows, substitute `.\.venv\Scripts\python.exe` for `.venv/bin/python`.

```sh
.venv/bin/python -m unittest -v
```

Optional [data generation](generate.py) uses a fixed random seed. Running the following command overwrites `data/orders.csv`. Restart Streamlit afterward to clear cached data.

```sh
.venv/bin/python generate.py
```

## AI executive briefing

Overview opens with daily sales, refunds and one item to investigate. When the filter includes both holiday and nonholiday days, the briefing compares their daily averages. With only one period or a zero baseline it shows daily amounts instead.

The briefing uses the same local Isolation Forest as AI spotlight. It highlights the larger of the regional and category sales-share gaps and the date with the largest shortfall. A gap is a comparison with the group’s median share at each day’s actual sales volume. It does not measure lost revenue. If no group qualifies, the briefing shows an unusual day or a descriptive result for short selections. The chart interval does not affect the briefing.

## Chat with Sally

Open **Sally** from the sidebar. Type in the centered editor above the suggested questions, then press Enter or click the up arrow. Use Shift+Enter for a new line. The follow-up editor stays at the bottom while you scroll. Select **New chat** to return to the centered editor.

On the Mac hosting Streamlit, Sally uses the local Apple Foundation Models framework. Use macOS 26 or later with Apple Intelligence enabled, the on-device model downloaded, and Swift command-line tools installed. When the helper is missing or its source is newer, the first model request compiles [Sally.swift](chat-agent/Sally.swift) into the ignored `chat-agent/.local/` folder. The four dashboard pages work independently on other platforms.

Try “Which region had the highest net sales?” followed by “What about the lowest?” or “Compare Black Friday and Cyber Monday orders.” Use **View calculation data** to check the dates, grouping, and metrics, then **Export answer** for the CSV. New chat clears the conversation. Sally keeps up to 20 exchanges in the current session and starts fresh when the reporting selection changes.

Sally treats summer as June 1 through August 31. A partial selection uses only the overlap and labels it. If the selection excludes summer, **Use summer 2025 and retry** switches the shared dates to the historical summer and repeats your question, keeping region and category filters. An explicitly requested unavailable year is never silently replaced.

Sally politely declines questions outside the store dataset before suggesting date filters. Sally uses the active filters. An on-device language model chooses a structured analysis and pandas calculates the numbers. It supports sales, orders, refunds, refund delays, average order value, trends, rankings and comparisons. Questions can be misunderstood, especially complex date ranges. Check the displayed scope and table before relying on an answer. The data cannot establish causes, profit, customer behavior or forecasts.

## Sales and Returns

Choose **Sales** or **Returns** in the sidebar. Open **Filters** at the top right to change the date range, region, or category. Opening either from the default overview selects **Current month**. Switch between **Today** and **Month to date** above the table to inspect or download individual orders and refunds. Returns includes purchase dates and days to refund, plus gross sales for context.

Current month uses a separate, reproducible simulation through the local server date. It includes 30 days of earlier purchases for delayed refunds. It refreshes on the first app rerun each day. There is no live store connection or pending transaction feed.

Explicit date selections, region, and category carry across pages. Until you choose a date range, Overview and Regions & categories default to Full year, Sales and Returns default to Current month, and Sally inherits the active dates. Historical ranges use the 2025 CSV and show the last selected day alongside the full selection. Reset filters on Sales or Returns to go back to the current month.

## Regions & categories

Compare gross sales and shares for the filtered period. Highest and lowest badges reflect sales dollars, including ties. Choose **Region** or **Category** to switch the trend lines, performance table and CSV export. For example, select Apparel in Filters to compare apparel sales across regions.

AI spotlight runs a local Isolation Forest on daily sales shares for each breakdown. It needs at least 14 days with sales and two selling groups. For each group it totals shortfalls below its median daily share on unusual days, using the actual daily sales volume. It highlights the largest cumulative gap and suggests a date to investigate. The gaps can overlap across breakdowns. They do not measure lost revenue or establish a cause.

## Try it

On **Overview**, use **Performance** to explore trends or compare consecutive periods. Choose **Returns**, **Week**, and **Change vs. previous** to inspect refund changes around Cyber Monday. Period details follow the selected interval. The first period has no previous value.

All four dashboard pages support **Day**, **Week**, **Month**, and **Quarter**. The interval groups the filtered dates. Choose **Full year** in Filters to see all four quarters of 2025.

Search transactions by order ID, category, or region. Sort the results and choose 10, 25, or 50 rows per page. **Export CSV** includes all matching rows across pages in the selected sort order.

To see the empty state, choose Custom dates, January 1 twice, Midwest and Beauty.

## Interpreting the data

One row represents one US online order. A populated refund date means a full refund. Sales and returns are summed on their respective dates. Net sales equal gross sales less refunds. The return rate compares dollars refunded to gross sales within the same period. A day with refunds alone has negative net sales and an undefined return rate. It cannot tell you what fraction of holiday orders were eventually returned. Previous-year purchases and refunds issued after 2025 are outside the reporting window.

Percentage changes divide the difference by the absolute prior value. Rate changes are in percentage points. Missing denominators have no change value. On Overview and Regions & categories, gold shading covers entire periods that overlap November 1–December 31. Overview compares daily average sales and refunds across holiday and other selected days. It compares return rates using the totals for each window.

AI spotlight uses scikit-learn's Isolation Forest on daily order counts, sales and refunds for selections of at least 14 days. The summary compares the most unusual day with daily medians. It cannot determine cause. No external AI service is used.

## Video Demo of the project

<a href="https://www.loom.com/share/c57cff9e9c9e47ce9b961cc17ea1dbdb" target="_blank" rel="noopener noreferrer">Watch the Storefront AI demo on Loom</a>

On GitHub, right-click the link and choose **Open Link in New Window**.
