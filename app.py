from html import escape
from importlib import import_module

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from table_ui import data_table, render_rows

from analytics_core import daily_change, holiday_comparison, sales_breakdown, sales_opportunity
from analytics_core import EVENTS, START, END, HOLIDAY, FREQ, METRICS, anomaly, daily, load, summarize, current_orders, segment, transactions, period_change, period_table

st.set_page_config(page_title="Storefront AI – Intelligent Retail Analytics", layout="wide", page_icon="🛍️")
st.html("""<style>
.stMainBlockContainer {padding:2.5rem 3.5% 4rem;max-width:1550px}
header[data-testid=stHeader]{background:transparent;height:2rem}
[data-testid=stSidebar]{border-right:1px solid #e1e7ec}
[data-testid=stSidebarUserContent]{padding-top:0}
[data-testid=stVerticalBlockBorderWrapper], [data-testid=stLayoutWrapper] > [data-testid=stVerticalBlock][style*="border:"]{background:white}
[data-testid=stMetric],.panel{background:white;border-color:#e2e8ed!important;border-radius:14px}
[data-testid=stMetricValue]{font-size:clamp(20px,2vw,34px);font-weight:650;letter-spacing:-.04em}
[data-testid=stMetricLabel],.muted{color:#59707e}
h1{font-size:2rem!important;letter-spacing:-.04em;padding:0!important}
h3{font-size:1.15rem!important;letter-spacing:-.025em;padding:0!important}
.brand{font-size:23px;letter-spacing:-1px;font-weight:750;display:flex;align-items:center;gap:10px}
.kicker{color:#627887;font-size:11px;font-weight:700;letter-spacing:1.6px;margin:10px 0 0}
.st-key-trend,.st-key-detail,.st-key-season,.st-key-insight{background:white;border-radius:14px;border:1px solid #e2e8ed;padding:20px}
.briefing{background:linear-gradient(110deg,#eaf8f5,#f6fbfc);border:1px solid #cce6e1;border-radius:14px;padding:17px 20px}
.briefing h3{display:flex;align-items:center;gap:8px;color:#104d4b}
.briefing h3 span{color:#087c70;font-size:21px}
.briefing-grid{display:grid;grid-template-columns:1fr 1fr 1.15fr;margin-top:13px}
.briefing-grid div{padding:0 20px;border-left:1px solid #cce3df}
.briefing-grid div:first-child{padding-left:0;border:0}
.briefing-grid div:last-child{padding-right:0}
.briefing-grid strong{display:block;color:#163c45;font-size:16px;line-height:1.3}
.briefing-grid p{font-size:14px;color:#455e69;line-height:1.45;margin:4px 0 0}
@media(max-width:940px){
    .briefing-grid{grid-template-columns:1fr;gap:12px}
    .briefing-grid div{border:0;padding:0}
}
.st-key-insight{background:#eaf7f4;border-color:#d4ece6}
.st-key-page [role=radiogroup]{gap:3px}
.st-key-page [role=radiogroup] label{width:100%;padding:9px 12px;border-radius:9px;margin:0;color:#45606b}
.st-key-page [role=radiogroup] label:hover{background:#f2f6f7}
.st-key-page [role=radiogroup] label:has(input:checked){background:#e1f3ef;color:#076e64}
.st-key-page label:has(input:checked) p{font-weight:650}
.st-key-page label:focus-within{outline:2px solid #078578}
.st-key-page [role=radiogroup] label>div:first-child{position:absolute;opacity:0}
.st-key-page [role=radiogroup] p{display:flex;align-items:center;gap:10px;font-size:15px}
[data-testid=stSidebar] hr{margin:4px 0}
.st-key-page [role=radiogroup],.st-key-page [role=radiogroup]>div{width:100%}
.st-key-interval [role=radiogroup],.st-key-scope [role=radiogroup] {
    background:#f4f4f5;border-radius:9px;gap:1px;padding:4px;width:fit-content;margin-left:auto}
:is(.st-key-interval,.st-key-scope) [role=radiogroup] label {
    margin:0;border-radius:6px;color:#62626b;padding:5px 11px}
:is(.st-key-interval,.st-key-scope) [role=radiogroup] label>div:first-child{position:absolute;opacity:0}
:is(.st-key-interval,.st-key-scope) [role=radiogroup] label:has(input:checked) {
    background:white;box-shadow:0 1px 3px #0002;color:#18181b}
:is(.st-key-interval,.st-key-scope) label:has(:focus-visible){outline:2px solid #087c70}
:is(.st-key-interval,.st-key-scope) [role=radiogroup] p{font-size:13px;font-weight:550}
.gridwrap{border:1px solid #e4e4e7;border-radius:10px;overflow-x:auto}
.gridwrap table{border-collapse:collapse;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
.gridwrap :is(td,th){font-size:13px;text-align:left;padding:13px 10px;color:#27272a;border:0}
.gridwrap th{background:#fafafa;color:#62626b;font-weight:550;font-size:12px}
.gridwrap td{border-top:1px solid #ececef}
.gridwrap tbody tr:hover{background:#f8fafb}
.gridwrap .dim{color:#71717a}
.gridwrap .number{text-align:right}
.gridwrap strong{font-weight:600}
.tag{font-size:12px;display:inline-block;font-weight:500;border-radius:7px;padding:2px 8px;background:#f4f4f5}
.tag.up{color:#047857;background:#ecfdf5}
.tag.down{color:#be123c;background:#fff1f2}
.st-key-detail :is([data-baseweb="select"],[data-baseweb="input"])>div,
.st-key-trend [data-baseweb="select"]>div{background:white;border:1px solid #e4e4e7;border-radius:8px}
.st-key-detail button{font-size:13px;white-space:nowrap}
.st-key-detail [data-testid=stBaseButton-secondary] p{font-size:18px}
.st-key-region_rank,.st-key-category_rank{background:white;border:1px solid #e2e8ed;border-radius:14px;padding:18px}
.rank-line{display:flex;align-items:center;gap:7px;font-size:13px;margin-top:12px}
.rank-line strong{margin-left:auto;font-variant-numeric:tabular-nums}
.rank-line small{color:#64748b;width:45px;text-align:right}
.rank-track{height:6px;background:#f1f4f7;border-radius:5px;overflow:hidden;margin-top:6px}
.rank-track div{height:100%;border-radius:5px}
.rank-line .tag{font-size:11px;padding:2px 6px}
</style>""")
GREEN, ORANGE = "#078578", "#e67945"


def fmt(name, value):
    if pd.isna(value):
        return "—"
    if name == "Return rate":
        return f"{value:.2f}%"
    if name == "Orders":
        return f"{value:,.0f}"
    return f"${value:,.0f}"


PAGES = {"Overview": "dashboard", "Sales": "shopping_bag", "Returns": "assignment_return",
         "Regions & categories": "leaderboard", "Sally": "auto_awesome"}
INTERVALS = {"Day": "Daily", "Week": "Weekly", "Month": "Monthly", "Quarter": "Quarterly"}
ACTIVITY = ("Sales", "Returns")


def navigate():
    state = st.session_state
    if state.page != "Sally" and not state.get("range_chosen"):
        state.window = "Current month" if state.page in ACTIVITY else "Full year"


def remember_range():
    st.session_state.range_chosen = True


def reset():
    st.session_state.range_chosen = False
    st.session_state.pop("search", None)
    st.session_state.pop("scope", None)
    st.session_state.update(window="Current month" if st.session_state.page in ACTIVITY else "Full year", region="All regions", category="All categories")
    st.session_state.pop("dates", None)


today = pd.Timestamp.today().normalize()
with st.sidebar:
    st.html("""<div class="brand"><span style="background:#087c70;color:white;border-radius:9px;padding:1px 9px">S</span>Storefront AI</div>""")
    view = st.radio("Navigation", list(PAGES), key="page", on_change=navigate,
                    format_func=lambda name: f":material/{PAGES[name]}: {name}",
                    label_visibility="collapsed")
    st.divider()
    st.caption("US online retail · Synthetic data  \nAll amounts in USD")
    with st.expander("Metric definitions"):
        st.write("Gross sales count orders on purchase dates. Returns count full refunds when issued. Net sales subtract returns. Return rate divides refund dollars by gross sales in the same period. A dash means the ratio or change is undefined.")
        st.write("Holiday season runs Nov 1 – Dec 31. Current month simulates new activity through today. Historical ranges use the 2025 CSV. January excludes previous-year returns and late December purchases may be refunded in 2026.")

if view == "Sally":
    with st.container(key="sally_toolbar"):
        heading, new_chat, filters = st.columns([4, 1.3, 1.2], vertical_alignment="center")
        if new_chat.button("New chat", icon=":material/edit_square:", width="stretch"):
            st.session_state.sally_history = []
else:
    heading, filters = st.columns([4, 1], vertical_alignment="center")
heading.title(view)
with filters.popover("Filters", icon=":material/tune:", use_container_width=True):
    st.html('<h3 style="width:min(240px,65vw)">Filters</h3>')
    window = st.selectbox("Date range", ["Full year", "Current month", "Holiday season", "Custom dates"], key="window", on_change=remember_range)
    dates = (HOLIDAY if window == "Holiday season" else START, END)
    current = window == "Current month"
    if current:
        orders = st.cache_data(show_spinner=False)(current_orders)(today)
        dates = (today.replace(day=1), today)
    else:
        orders = st.cache_data(show_spinner=False)(load)()
    if window == "Custom dates":
        dates = st.date_input("Start and end", (START.date(), END.date()), START.date(), END.date(), key="dates")
    region = st.selectbox("Region", ["All regions", *sorted(orders.region.unique())], key="region")
    category = st.selectbox("Category", ["All categories", *sorted(orders.category.unique())], key="category")
    st.button("Reset filters", icon=":material/restart_alt:", width="stretch", on_click=reset)
if len(dates) != 2:
    st.info("Choose an end date to see results.")
    st.stop()
start, end = map(pd.Timestamp, dates)
st.caption(f"{'Simulated activity' if current else 'Historical demo'}   ·   {start:%b %d} – {end:%b %d, %Y}   ·   {region}   ·   {category}")
orders = segment(orders, region, category)
days = daily(orders, start, end)
if days.empty or not days[["Orders", "Returns"]].to_numpy().any():
    st.info("No sales or returns match these filters. Try a wider date range or reset filters.")
    st.stop()
if view == "Sally":
    # The hyphenated folder requires a dynamic import.
    chat = import_module("chat-agent.sally_ui").chat
    chat(orders, start, end, region, category)
    st.stop()
total = summarize(days).iloc[0]



PALETTE = [GREEN, "#5267c5", ORANGE, "#aa559d", "#5396b9"]


def chart(rows, names, grain, bars=False, change=False, grouped=False):
    fig = go.Figure()
    x = list(range(len(rows)))
    labels = rows.From.dt.strftime("%b" if grain == "Monthly" else "%b %d")
    if grain == "Quarterly":
        labels = "Q" + rows.From.dt.quarter.astype(str)
    spans = rows.From.dt.strftime("%b %d") + (" – " + rows.To.dt.strftime("%b %d") if grain != "Daily" else "")
    unavailable = []
    for i, name in enumerate(names):
        color = PALETTE[i % len(PALETTE)] if grouped else (ORANGE if name == "Returns" else GREEN)
        values = rows[name]
        if change:
            values = period_change(rows, name)
        if values.isna().all():
            unavailable.append(name)
            continue
        unit = (" pp" if name == "Return rate" else "%") if change else ("%" if name == "Return rate" else "")
        prefix = "" if unit or name == "Orders" else "$"
        args = dict(x=x, y=values, name=name, customdata=spans,
                    hovertemplate="%{customdata}<br>" + name + "  " + prefix + "%{y:,.2f}" + unit + "<extra></extra>")
        if bars:
            fig.add_bar(**args, marker_color=color, marker_cornerradius=5, width=min(.72, len(x)*.15) / len(names))
        else:
            fig.add_scatter(**args, mode="lines+markers" if len(x) <= 32 else "lines",
                            marker_size=6, line=dict(color=color, width=2.6),
                            fill="none" if grouped else "tozeroy", fillcolor="rgba(7,133,120,.07)" if color == GREEN else "rgba(230,121,69,.09)")
    if unavailable:
        if change:
            st.info("No comparable periods for " + ", ".join(unavailable) +
                    ". Choose a wider range with a nonzero prior value and defined metrics.")
        else:
            st.info("Return rate is undefined because there were no gross sales in this range.")
        if not fig.data:
            return
    holiday = rows.index[rows["Holiday days"] > 0]
    if len(holiday) and view not in ACTIVITY:
        fig.add_vrect(x0=holiday.min()-.5, x1=x[-1]+.5, fillcolor="#fdf1d7", opacity=.65,
                      line_width=0, layer="below")
    ticks = x[::max(1, (len(x)+11)//12)]
    fig.update_xaxes(tickvals=ticks, ticktext=labels.iloc[ticks], showgrid=False, range=[-.5,x[-1]+.5])
    fig.update_yaxes(tickprefix=prefix, ticksuffix=unit, gridcolor="#e9eef1", rangemode="tozero", zerolinecolor="#dae3e7")
    fig.update_layout(barmode="group", height=295, paper_bgcolor="white", plot_bgcolor="white", template="plotly_white", margin=dict(t=38,b=25,l=5,r=5),
                      hovermode="x unified", font=dict(color="#536976"), showlegend=len(names)>1,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, theme=None)
    if len(holiday) and view not in ACTIVITY:
        st.caption("Gold shading marks periods that overlap the holiday season (Nov 1 – Dec 31).")


def interval(title):
    left, right = st.columns([2, 3], vertical_alignment="center")
    left.subheader(title)
    default = "Week" if len(days) > 45 else "Day"
    choice = right.radio("Interval", list(INTERVALS), horizontal=True, key="interval",
                         index=list(INTERVALS).index(default), label_visibility="collapsed")
    grain = INTERVALS[choice]
    rows = summarize(days, grain)
    if len(rows) == 1 and grain != "Daily":
        st.caption("This range covers one period. Choose Full year in Filters to see more periods.")
    return grain, rows


def activity():
    returns = view == "Returns"
    metric = "Returns" if returns else "Gross sales"
    count = "Refunds" if returns else "Orders"
    event = "Refund date" if returns else "Order date"
    data = transactions(orders, start, end, returns)
    day_label = "Today" if current else end.strftime("%b %d")
    period = "Month to date" if current else "Selected dates"
    if not current:
        st.caption("Showing the last day and the full selected range. Choose Current month for today's simulation.")
    latest = data[data[event] == end.date()]
    cards = st.columns(4)
    for i, (label, rows, amount) in enumerate([
        (day_label, latest, days.loc[end, metric]), (period, data, total[metric])
    ]):
        cards[2*i].metric(f"{view} · {label}", f"${amount:,.2f}", border=True)
        cards[2*i+1].metric(f"{count} · {label}", f"{len(rows):,}", border=True)
    if returns:
        context = (f"Gross sales   ·   {day_label} {fmt('Gross sales', days.loc[end, 'Gross sales'])}   ·   "
                   f"{period} {fmt('Gross sales', total['Gross sales'])}   ·   "
                   f"Return rate {fmt('Return rate', total['Return rate'])}")
        st.caption(context.replace("$", r"\$"))
    if data.empty:
        st.info(f"No {view.lower()} match these filters. Try another region or category.")
        return
    with st.container(key="trend"):
        grain, rows = interval("Refunds issued" if returns else "Gross sales")
        chart(rows, [metric], grain, bars=True)
    with st.container(key="detail"):
        left, right = st.columns([1, 1], vertical_alignment="center")
        title = "Refund history" if returns else "Order history"
        left.subheader(title)
        scope = right.radio("Transactions", [day_label, period], horizontal=True,
                            key="scope", label_visibility="collapsed")
        selected = latest if scope == day_label else data
        if selected.empty:
            st.info(f"No {view.lower()} on {end:%b %d}. Select {period} to see earlier activity.")
            return
        data_table(selected, title, f"{view.lower()}-{end.date()}.csv",
                   (view, start, end, region, category, scope))


def ranking(dimension, totals):
    sales = totals["Gross sales"]
    with st.container(key=dimension + "_rank"):
        st.subheader("Gross sales by " + dimension)
        if not sales.sum():
            st.caption("No sales in this period. Refunds are included in the details below.")
            return
        lines = []
        for i, (name, amount) in enumerate(sales.items()):
            badge = ""
            if len(sales) > 1:
                if sales.min() == sales.max():
                    badge = '<span class="tag">Tied</span>'
                elif amount == sales.max():
                    badge = '<span class="tag up">Highest</span>'
                elif amount == sales.min():
                    badge = '<span class="tag">Lowest</span>'
            share = totals.at[name, "Share (%)"]
            color = PALETTE[i % len(PALETTE)]
            lines.append(f'<div class="rank-line">{escape(name)}{badge}'
                         f'<strong>${amount:,.2f}</strong><small>{share:.1f}%</small></div>'
                         f'<div class="rank-track"><div style="width:{100*amount/sales.max():.3f}%;'
                         f'background:{color}"></div></div>')
        st.html("".join(lines))
        if len(sales) == 1:
            st.caption(f"Clear the {dimension} filter to compare groups.")


def executive_briefing(season):
    """Use the selected dates, independent of the chart's display interval."""
    sales = total["Gross sales"]
    changes = [daily_change(*season, name) for name in METRICS[:2]] if season else []
    if changes and None not in changes:
        growth, refunds = changes
        first = (f"Daily sales {growth:+.1f}%",
                 "Holiday days compared with other selected days.")
        if round(refunds, 1) > round(growth, 1) > 0:
            note = "Holiday refunds grew faster than sales."
        elif round(growth, 1) > round(refunds, 1) > 0:
            note = "Holiday sales grew faster than refunds."
        else:
            note = "Holiday days compared with other selected days."
        second = (f"Daily refunds {refunds:+.1f}%", note)
    else:
        first = (f"${sales / len(days):,.2f} in sales per day",
                 f"{int(total.Orders):,} orders across {len(days):,} selected days." if len(days) > 1
                 else f"{int(total.Orders):,} orders on {start:%b %d}.")
        second = (f"${total.Returns / len(days):,.2f} refunded per day",
                  f"Refunds were {total['Return rate']:.2f}% of gross sales." if sales else
                  "The return rate is undefined because there were no sales.")

    signals = []
    if (days["Gross sales"] > 0).sum() >= 14:
        for dimension in ("region", "category"):
            if orders[dimension].nunique() > 1:
                _, series = sales_breakdown(orders, start, end, dimension)
                signal = st.cache_data(show_spinner=False)(sales_opportunity)(series)
                if signal:
                    signals.append(signal)
    if signals:
        top = max(signals, key=lambda item: item["gap"])
        count = top["days"]
        third = (f"Review {top['name']}",
                 f"Sales were ${top['gap']:,.0f} below the median share benchmark across "
                 f"{count} flagged {'days' if count != 1 else 'day'}. Start with {top['date']:%b %d}.")
    elif len(days) >= 14:
        unusual = st.cache_data(show_spinner=False)(anomaly)(days)
        row = days.loc[unusual]
        third = (f"Review {unusual:%b %d}",
                 f"AI spotlight singled out this day with {int(row.Orders):,} orders and ${row.Returns:,.2f} in refunds.")
    elif len(days) > 1 and sales:
        best = days["Gross sales"].idxmax()
        third = (f"Peak sales on {best:%b %d}", f"Gross sales reached ${days.at[best, 'Gross sales']:,.2f}.")
    elif sales:
        third = ("Average order value", f"${sales / total.Orders:,.2f} per order.")
    else:
        third = ("Refund activity", "Review the original purchase dates in Returns.")

    cards = "".join(f"<div><strong>{escape(title)}</strong><p>{escape(note)}</p></div>"
                    for title, note in (first, second, third))
    st.html(f'<section class="briefing" aria-label="AI executive briefing">'
            f'<h3><span aria-hidden="true">✦</span>AI executive briefing</h3>'
            f'<div class="briefing-grid">{cards}</div></section>')


def comparison():
    results = {key: sales_breakdown(orders, start, end, key) for key in ("region", "category")}
    for col, (key, (totals, _)) in zip(st.columns(2), results.items()):
        with col:
            ranking(key, totals)
    with st.container(key="trend"):
        grain, rows = interval("Gross sales trends")
        dimension = st.radio("Group by", ["Region", "Category"], horizontal=True,
                             key="breakdown", label_visibility="collapsed")
        totals, sales = results[dimension.lower()]
        grouped = sales.groupby(sales.index.to_period(FREQ[grain])).sum().reset_index(drop=True)
        chart(rows.join(grouped), list(sales.columns), grain, grouped=True)
    with st.container(key="insight"):
        st.subheader("AI spotlight · Opportunities")
        if len(days) < 14:
            st.caption("Select at least 14 days to look for unusual shifts in sales share.")
        else:
            for key, (_, group_sales) in results.items():
                if group_sales.shape[1] == 1:
                    st.caption(f"Clear the {key} filter for a {key} comparison.")
                    continue
                signal = st.cache_data(show_spinner=False)(sales_opportunity)(group_sales)
                if signal is None:
                    st.caption(f"No clear {key} opportunity detected. At least 14 selling days and two groups with sales are needed.")
                    continue
                action = ("Check local traffic and shipping availability" if key == "region"
                          else "Check stock levels and product visibility")
                note = (f"**{signal['name']}** averaged **{signal['observed']:.1f}%** of sales on "
                        f"{signal['days']} flagged days below its usual {signal['typical']:.1f}% share. "
                        f"The gap totaled **${signal['gap']:,.0f}**. {action} starting with "
                        f"**{signal['date']:%b %d}**, the largest gap.")
                st.markdown(note.replace("$", r"\$"))
            st.caption("Isolation Forest flags unusual daily sales mixes. Gaps compare actual sales with each group's median daily share at that day's sales volume. They overlap and are not forecasts.")
    with st.container(key="detail"):
        data = totals.reset_index().rename(columns={**{n: n+" (USD)" for n in METRICS[:3]},
                                                    "Return rate": "Return rate (%)"}).round(2)
        data["Orders"] = data.Orders.astype(int)
        left, right = st.columns([3, 1])
        left.subheader(dimension + " performance")
        right.download_button("Export CSV", data.to_csv(index=False),
                              dimension.lower()+"-performance.csv", "text/csv", icon=":material/download:")
        render_rows(data, dimension + " performance")


if view == "Regions & categories":
    comparison()
    st.stop()

if view in ACTIVITY:
    activity()
    st.stop()

season = holiday_comparison(days)
executive_briefing(season)

for col, name in zip(st.columns(4), METRICS):
    col.metric(name, fmt(name, total[name]), border=True)

with st.container(key="trend"):
    grain, rows = interval("Performance")
    left, right = st.columns(2)
    metric = left.selectbox("Metric", ["Sales vs. returns", *METRICS], label_visibility="collapsed")
    names = METRICS[:2] if metric == "Sales vs. returns" else [metric]
    change = right.selectbox("Display", ["Trend", "Change vs. previous"], label_visibility="collapsed") != "Trend"
    if change and len(rows) < 2:
        st.info("Choose a shorter interval or wider date range to compare periods.")
    else:
        chart(rows, names, grain, bars=change, change=change)
    if change:
        st.caption("Each period is compared with the preceding one, including partial periods. Rate changes use percentage points (pp).")
    if not current and end >= HOLIDAY:
        labels = [f"{pd.Timestamp(d):%b %d} · {name}" for name, d in EVENTS.items()
                  if start <= pd.Timestamp(d) <= end]
        if labels:
            st.caption("   /   ".join(labels))

with st.container(key="season"):
    st.subheader("Holiday performance")
    if season:
        base, peak = season
        for col, name in zip(st.columns(3), ["Gross sales", "Returns", "Return rate"]):
            a, b = [(row[name] if name == "Return rate" else row[name]/row.Days) for row in (base, peak)]
            change_pct = daily_change(base, peak, name) if name != "Return rate" else None
            delta = f"{b-a:+.2f} pp" if name == "Return rate" else (f"{change_pct:+.1f}%" if change_pct is not None else None)
            col.metric(name + ("" if name == "Return rate" else " / day"), fmt(name,b),
                       None if pd.isna(a) or pd.isna(b) else delta, delta_color="normal" if name=="Gross sales" else "inverse")
            col.caption("Outside holidays  ·  "+fmt(name,a))
        st.caption(f"{int(peak.Days)} holiday days vs. {int(base.Days)} other selected days. Rate changes use percentage points (pp).")
    else:
        st.caption("Select dates on both sides of November 1 to compare holiday and nonholiday performance.")

with st.container(key="detail"):
    data_table(period_table(rows, names, change), "Period details", "storefront.csv",
               (view, start, end, region, category, grain, metric, change))

with st.container(key="insight"):
    st.subheader("AI spotlight")
    if len(days) < 14:
        st.caption("Select at least 14 days for anomaly detection.")
    else:
        date = st.cache_data(show_spinner=False)(anomaly)(days)
        row = days.loc[date]
        summary = (f"**{date:%B %d}** stood out with **{int(row.Orders):,} orders**, "
                 f"**{fmt('Gross sales',row['Gross sales'])}** in sales and **{fmt('Returns',row.Returns)}** in returns. "
                 f"Daily medians were {days.Orders.median():,.0f} orders, {fmt('Gross sales',days['Gross sales'].median())} in sales and {fmt('Returns',days.Returns.median())} in returns.")
        st.markdown(summary.replace("$", r"\$"))
        st.caption("A local Isolation Forest ranks the selected days by how unusual these three values are together.")
