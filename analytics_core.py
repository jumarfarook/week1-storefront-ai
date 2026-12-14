import pandas as pd
from generate import FILE, FIELDS, order_rows

START, HOLIDAY, END = map(pd.Timestamp, ("2025-01-01", "2025-11-01", "2025-12-31"))
EVENTS = {"Black Friday": "2025-11-28", "Cyber Monday": "2025-12-01", "Christmas": "2025-12-25"}
FREQ = {"Daily": "D", "Weekly": "W-SUN", "Monthly": "M", "Quarterly": "Q-DEC"}
METRICS = ["Gross sales", "Returns", "Net sales", "Return rate", "Orders"]


def load():
    orders = pd.read_csv(FILE, parse_dates=["order_date", "refund_date"])
    if (orders.order_id.duplicated().any() or orders[["region", "category", "sale_usd"]].isna().any().any()
            or not orders.order_date.between(START, END).all() or (orders.sale_usd <= 0).any()
            or (orders.refund_date < orders.order_date).any()):
        raise ValueError("Invalid orders or refund dates")
    orders["cents"] = (orders.sale_usd * 100).round().astype(int)
    return orders


def current_orders(today):
    """Simulate through today, including the 30-day refund lookback."""
    start = today.replace(day=1) - pd.Timedelta(days=30)
    rows = order_rows(start.date(), today.date(), int(today.strftime("%Y%m")))
    orders = pd.DataFrame(rows, columns=FIELDS)
    orders["order_date"] = pd.to_datetime(orders.order_date)
    orders["refund_date"] = pd.to_datetime(orders.refund_date.replace("", None))
    orders["sale_usd"] = orders.sale_usd.astype(float)
    orders["cents"] = (orders.sale_usd * 100).round().astype(int)
    orders["order_id"] = today.strftime("%Y%m-") + orders.order_id.astype(str)
    return orders


def segment(orders, region, category):
    if region != "All regions":
        orders = orders[orders.region == region]
    if category != "All categories":
        orders = orders[orders.category == category]
    return orders


def transactions(orders, start, end, returns):
    event = "refund_date" if returns else "order_date"
    rows = orders.loc[orders[event].between(start, end)].sort_values(
        [event, "order_id"], ascending=False)
    data = pd.DataFrame({"Order ID": rows.order_id})
    if returns:
        data["Refund date"] = rows.refund_date.dt.date
    data["Order date"] = rows.order_date.dt.date
    data["Category"] = rows.category
    data["Region"] = rows.region
    data["Refund (USD)" if returns else "Sale (USD)"] = rows.cents / 100
    if returns:
        data["Days to refund"] = (rows.refund_date - rows.order_date).dt.days
    return data.reset_index(drop=True)


def daily(orders, start, end, region="All regions", category="All categories"):
    orders = segment(orders, region, category)
    sales = orders.groupby("order_date").cents
    result = pd.DataFrame(index=pd.date_range(start, end, name="Date"))
    result["Gross sales"] = sales.sum() / 100
    result["Returns"] = orders.groupby("refund_date").cents.sum() / 100
    result["Orders"] = sales.size()
    result["Holiday days"] = (result.index.month >= HOLIDAY.month).astype(int)
    result["Days"] = 1
    return result.fillna(0)


def summarize(days, grain=None):
    periods = days.index.to_period(FREQ[grain]) if grain else [0] * len(days)
    rows = days.groupby(periods).sum()
    rows["Net sales"] = rows["Gross sales"] - rows["Returns"]
    rows["Return rate"] = rows["Returns"] * 100 / rows["Gross sales"].replace(0, float("nan"))
    if grain:
        rows["Partial"] = rows.Days < (rows.index.end_time.normalize() - rows.index.start_time).days + 1
        rows["From"] = rows.index.start_time
        rows["To"] = rows.index.end_time.normalize()
        rows["From"] = rows["From"].clip(lower=days.index.min())
        rows["To"] = rows["To"].clip(upper=days.index.max())
    return rows.reset_index(drop=True)


def holiday_comparison(days):
    """Return nonholiday and holiday summaries for the selected dates, if both exist."""
    holiday = days["Holiday days"].astype(bool)
    if not holiday.any() or holiday.all():
        return None
    return tuple(summarize(part).iloc[0] for part in (days[~holiday], days[holiday]))


def daily_change(base, peak, metric):
    prior = base[metric] / base.Days
    if not prior:
        return None
    return (peak[metric] / peak.Days / prior - 1) * 100


def anomaly(days):
    from sklearn.ensemble import IsolationForest
    features = days[["Gross sales", "Returns", "Orders"]]
    model = IsolationForest(n_estimators=100, random_state=42)
    model.fit(features)
    return features.index[model.score_samples(features).argmin()]


def period_change(rows, name):
    values = rows[name]
    if name == "Return rate":
        return values.diff()
    return values.diff() / values.shift().abs().replace(0, float("nan")) * 100


def period_table(rows, names, change):
    data = rows[["From", "To", *METRICS, "Holiday days", "Partial"]].copy()
    for name in ("From", "To"):
        data[name] = data[name].dt.date
    if change:
        for name in names:
            label = "Rate Δ (pp)" if name == "Return rate" else name + " Δ (%)"
            data.insert(data.columns.get_loc(name) + 1, label, period_change(rows, name))
    units = {n: n + " (USD)" for n in METRICS[:3]}
    units["Return rate"] = "Return rate (%)"
    return data.rename(columns=units).round(2)


def sales_breakdown(orders, start, end, dimension):
    """Keep zero-sale days and groups, including groups with only refunds."""
    groups = {name: daily(group, start, end) for name, group in orders.groupby(dimension)}
    totals = pd.DataFrame({name: summarize(frame).iloc[0][METRICS]
                           for name, frame in groups.items()}).T
    totals[METRICS[:3]] = totals[METRICS[:3]].round(2)
    totals = totals.sort_values("Gross sales", ascending=False, kind="stable")
    totals.index.name = dimension.title()
    gross = totals["Gross sales"].sum()
    totals["Share (%)"] = totals["Gross sales"] * 100 / gross if gross else float("nan")
    sales = pd.DataFrame({name: groups[name]["Gross sales"] for name in totals.index})
    return totals, sales


def sales_opportunity(sales):
    """Find the largest share shortfall across days with an unusual sales mix."""
    from sklearn.ensemble import IsolationForest

    gross = sales.sum(axis=1)
    gross = gross[gross > 0]
    if len(gross) < 14 or (sales.sum() > 0).sum() < 2:
        return None
    shares = sales.loc[gross.index].div(gross, axis=0)
    baseline = shares.median()
    model = IsolationForest(random_state=42, n_estimators=100)
    flags = model.fit_predict(shares) == -1
    if not flags.any():
        return None
    unusual = shares.loc[flags]
    gaps = (baseline - unusual).mul(gross.loc[unusual.index], axis=0)
    name = gaps.clip(lower=0).sum().idxmax()
    below = unusual.loc[gaps[name] > 0.005, name]
    if below.empty:
        return None
    return dict(name=name, days=len(below), typical=baseline[name]*100,
                observed=below.mean()*100, date=gaps[name].idxmax(),
                gap=gaps.loc[below.index, name].sum())
