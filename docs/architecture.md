# Storefront AI architecture

[Back to the README](../README.md)

The Streamlit server selects one order source per run. Dashboard views and Sally use the same filtered orders. All calculations run locally.

```mermaid
flowchart TD
    G["generate.py · order_rows"] -->|offline generation| C[("data/orders.csv")]
    C --> L["load · 2025 history"]
    G --> T["current_orders · current month and 30 prior days"]
    A["app.py · date, region and category controls"] --> F["Select source and segment orders"]
    L --> F
    T --> F
    F --> D["daily · purchase and refund dates"]
    D --> S["summarize · totals and periods"]
    S --> O["Overview"]
    D --> M["anomaly · unusual day"]
    M --> O
    F --> J["transactions · purchases or refunds"]
    J --> P["Sales and Returns"]
    S --> P
    F --> B["sales_breakdown · daily values per group"]
    B --> H["sales_opportunity · unusual shares"]
    B --> R["Regions and categories"]
    H --> R
    H --> E["AI executive briefing"]
    S --> E
    M --> E
    E --> O
    O --> X["table_ui.py · sort, paginate and export"]
    P --> X
    R --> Y["render_rows and group CSV"]
    F --> U["chat-agent/sally_ui.py · session and prompts"]
    U --> Q["chat-agent/sally.py · interpret and validate"]
    Q -->|prompt| W["chat-agent/Sally.swift · on-device model"]
    W -->|structured response| Q
    Q --> V["calculate · daily and summarize for query scope"]
    V --> Z["Chat answer, evidence table and CSV"]
```

## Source data

[generate.py](../generate.py) uses seed 42 for the historical CSV. Simulation uses a year-month seed and prefixes order IDs with the year and month. The 30-day lookback lets refunds appear even on the first day of a month. Each month is a separate simulation.

| CSV field | Meaning |
| --- | --- |
| `order_id` | Unique order identifier |
| `order_date` | Purchase date within 2025 |
| `region`, `category` | Geographic and product filters |
| `sale_usd` | Positive order amount in USD, converted to cents for aggregation |
| `refund_date` | Blank or the issue date for a full refund, possibly after year-end |

## What happens when filters change

1. [Streamlit](../app.py) reruns the script and reuses the cached order data. Explicit selections persist across views. Before a date is chosen, Sales and Returns open on Current month, Overview and Regions & categories on Full year, and Sally keeps the active range. Current month switches the source to a daily cached simulation.
2. [The analytics module](../analytics_core.py) filters by region and category before grouping sales by purchase date and returns by refund date. This keeps refunds in the selected window even when the original purchase was earlier.
3. The app stops with a message if there is no activity. Otherwise, pandas calculates totals and daily, weekly, monthly, or quarterly results. It divides total refunds by total sales for each period to compute the return rate.
4. On Overview, with at least 14 selected days, a local scikit-learn model scores daily sales, refunds, and order counts. Streamlit caches the result for that input. The app compares the most unusual day with daily medians.
5. Regions & categories compares filtered group totals and sales shares. With at least 14 selling days and two groups with sales, a separate model for each breakdown flags unusual daily shares and the app ranks the resulting shortfalls.
6. The browser displays the selected view and summary. The shared [table component](../table_ui.py) sorts Overview periods and transactions before pagination. Search applies to transactions only. Regions & categories renders the full selected breakdown. CSV exports include all matching rows across pages without changing the source CSV.

## AI executive briefing

Overview shares the holiday summaries with the briefing and reuses the cached Isolation Forest scores from AI spotlight. The larger eligible regional or category gap determines the investigation prompt. With no eligible gap, the briefing uses the unusual day for at least 14 dates or a descriptive statistic for shorter ranges. Python formats the results locally without a language model call.

## Sally

The app loads [the chat UI](../chat-agent/sally_ui.py) on demand with `import_module("chat-agent.sally_ui")`. It retains up to 20 exchanges in Streamlit session state and clears them on New chat or a change to the date, region or category scope.

[Sally](../chat-agent/sally.py) receives filtered orders and limits every calculation to the active dates. Python screens the topic before giving date guidance. The model can also mark a request unavailable. Declined questions produce a redirect without calculations or a new analysis plan. A ranking reversal can reuse the previous query without a model call. Summer questions use the intersection with June through August. A retry can explicitly switch the shared dates to summer 2025. The [Swift helper](../chat-agent/Sally.swift) reads a prompt from standard input and returns a constrained query. Python computes the figures and builds the response and evidence table. For recommendations, the model can choose a follow-up metric from a fixed list using a sample of aggregated rows. It cannot run generated code or change the dataset. No remote model or chat database is used.
