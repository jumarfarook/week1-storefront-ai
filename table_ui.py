"""Shared, accessible HTML table with Streamlit controls."""
from datetime import date
from html import escape

import pandas as pd
import streamlit as st


def cell(name, value):
    if pd.isna(value):
        return '<td class="dim">—</td>'
    if isinstance(value, date):
        return f'<td class="dim">{value:%b %d, %Y}</td>'
    if name.endswith("(USD)"):
        return f'<td class="number"><strong>${value:,.2f}</strong></td>'
    if "Δ" in name:
        unit = " pp" if name.endswith("(pp)") else "%"
        direction = "up" if value > 0 else "down" if value < 0 else ""
        return f'<td class="number"><span class="tag {direction}">{value:+.2f}{unit}</span></td>'
    if name.endswith("(%)"):
        return f'<td class="number">{value:.2f}%</td>'
    if name == "Partial":
        return '<td><span class="tag">Partial</span></td>' if value else '<td class="dim">Full</td>'
    if name == "Category":
        return f'<td><span class="tag">{escape(str(value))}</span></td>'
    if name == "Order ID":
        return f'<td><strong>#{escape(str(value))}</strong></td>'
    if isinstance(value, (float, int)):
        return f'<td class="number">{value:,.0f}</td>'
    return f'<td>{escape(str(value))}</td>'


def render_rows(frame, title):
    headers = []
    for name in frame:
        align = ' class="number"' if pd.api.types.is_numeric_dtype(frame[name]) and name != "Order ID" else ""
        headers.append(f'<th scope="col"{align}>{escape(name)}</th>')
    rows = ["<tr>" + "".join(cell(name, value) for name, value in zip(frame, row)) + "</tr>"
            for row in frame.itertuples(index=False, name=None)]
    st.html(f'<div class="gridwrap" tabindex="0"><table aria-label="{escape(title)}">'
            f'<thead><tr>{"".join(headers)}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def move_page(offset):
    st.session_state.table_page += offset


def data_table(data, title, filename, identity):
    transaction = "Order ID" in data
    tools = st.columns([2.4, 1.45, 1.15], vertical_alignment="center")
    if transaction:
        query = tools[0].text_input("Search orders", placeholder="Search order ID, category or region",
                                    key="search", label_visibility="collapsed").strip().lstrip("#")
        if query:
            match = data["Order ID"].astype(str).str.contains(query, regex=False)
            for field in ["Category", "Region"]:
                match |= data[field].str.contains(query, case=False, regex=False)
            data = data[match]
    else:
        query = ""
        tools[0].subheader(title)
    amount = next(c for c in data if c.endswith("(USD)"))
    date_field = next(c for c in data if c in ("Order date", "Refund date", "From"))
    options = {"Newest first": (date_field, False), "Oldest first": (date_field, True),
               "Highest amount": (amount, False), "Lowest amount": (amount, True)}
    if not transaction:
        options = {"Newest first": (date_field, False), "Oldest first": (date_field, True),
                   "Highest sales": (amount, False), "Most returns": ("Returns (USD)", False)}
    order = tools[1].selectbox("Sort rows", list(options), label_visibility="collapsed")
    field, ascending = options[order]
    data = data.sort_values(field, ascending=ascending, kind="stable")
    tools[2].download_button("Export CSV", data.to_csv(index=False), filename, "text/csv",
                             icon=":material/download:", width="stretch", disabled=data.empty)
    if data.empty:
        st.info("No matching orders. Clear the search or try another term.")
        return
    grid = st.container()
    footer = st.container()
    with footer:
        summary, size, prev, nxt = st.columns([3, 1.4, .6, .6], vertical_alignment="center")
        limit = size.selectbox("Rows per page", [10, 25, 50], format_func=lambda n: f"{n} rows",
                               key="limit", label_visibility="collapsed")
        state = st.session_state
        signature = (identity, query, order, limit)
        if state.get("table_signature") != signature:
            state.table_signature = signature
            state.table_page = 0
        first = state.table_page * limit
        last = min(first + limit, len(data))
        summary.caption(f"{first+1:,}–{last:,} of {len(data):,} rows")
        prev.button("‹", help="Previous page", disabled=first == 0, on_click=move_page,
                    args=(-1,), width="stretch")
        nxt.button("›", help="Next page", disabled=last == len(data), on_click=move_page,
                   args=(1,), width="stretch")
    with grid:
        render_rows(data.iloc[first:last], title)
