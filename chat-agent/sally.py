"""Sally translates questions into a bounded, read-only set of analytics operations."""
import calendar
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

from analytics_core import START, EVENTS, METRICS, daily, summarize

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Sally.swift"
BINARY = ROOT / ".local" / "sally"
GRAINS = {"Day": "Daily", "Week": "Weekly", "Month": "Monthly", "Quarter": "Quarterly"}
GROUPS = {"Region": ["region"], "Category": ["category"],
          "Region and category": ["region", "category"]}
MEASURES = METRICS + ["Refund count", "Average order value", "Days to refund"]
MONTHS = {calendar.month_name[i].lower(): i for i in range(1, 13)}
REGIONS = ["West", "South", "Northeast", "Midwest"]
CATEGORIES = ["Apparel", "Accessories", "Beauty", "Electronics", "Home"]


class Clarify(ValueError):
    pass


SCOPE_MESSAGE = (
    "Sorry, I can only answer questions about this store’s sales, orders and refunds. "
    "Please ask about the dataset, for example, “Which category had the highest sales?”"
)
DATA_TOPIC = re.compile(
    r"\b(?:sales?|sold|selling|revenue|turnover|orders?|purchases?|transactions?|refunds?|"
    r"returns?|returned|refunded|aov|basket size|retail|storefront|store performance)\b", re.I
)
UNSUPPORTED = re.compile(
    r"\b(?:profits?|margins?|costs?|customers?|inventory|forecasts?|predict\w*|weather|"
    r"temperature|news|sports|stocks?|poems?|jokes?|recipes?|politics)\b", re.I
)
BREAKDOWN = re.compile(r"\b(?:regions?|categor(?:y|ies)|products?)\b", re.I)
ANALYSIS = re.compile(
    r"\b(?:compar\w*|rank\w*|top|bottom|highest|lowest|best|worst|performance|perform\w*|"
    r"trends?|opportunit\w*|insights?|breakdown|growth|most|least)\b", re.I
)


def check_topic(question, previous):
    """A date or an old plan alone is not evidence of a sales question."""
    if UNSUPPORTED.search(question):
        raise Clarify(SCOPE_MESSAGE)
    if DATA_TOPIC.search(question):
        return
    groups = mentions(question, REGIONS + CATEGORIES)
    events = mentions(question, EVENTS)
    if len(events) > 1 or len(groups) > 1:
        return
    if ANALYSIS.search(question) and (groups or events or BREAKDOWN.search(question)):
        return
    if previous and (groups or events or BREAKDOWN.search(question) or re.fullmatch(
        r"(?:(?:what|how) about |and |for |by |in |during )?(?:the )?"
        r"(?:today|yesterday|(?:this|last) (?:week|month|quarter|year)|summer|holidays?|"
        r"daily|weekly|monthly|quarterly|day|week|month|quarter|q[1-4]|20\d\d|"
        + "|".join(MONTHS) + r")[?.! ]*", question.strip(), re.I
    )):
        return
    raise Clarify(SCOPE_MESSAGE)


SUMMER = re.compile(r"\b(?:summer|summertime)\b", re.I)
RANK_FOLLOWUP = re.compile(
    r"(?:(?:what|how) about |and )?(?:the )?(lowest|highest|least|most|best|worst)[?.! ]*", re.I
)


class SummerOutsideScope(Clarify):
    """The historical summer is available after changing the date filter."""


def summer_dates(year):
    return pd.Timestamp(year, 6, 1), pd.Timestamp(year, 8, 31)


def model(prompt, explain=False):
    if sys.platform != "darwin":
        raise RuntimeError("The on-device model requires macOS.")
    if not BINARY.exists() or BINARY.stat().st_mtime < SOURCE.stat().st_mtime:
        BINARY.parent.mkdir(exist_ok=True)
        subprocess.run(["swiftc", "-parse-as-library", str(SOURCE), "-o", str(BINARY)],
                       check=True, capture_output=True, timeout=150)
    proc = subprocess.run([str(BINARY)] + (["--explain"] if explain else []),
                          input=prompt, capture_output=True, text=True, check=True, timeout=60)
    return proc.stdout.strip()


def mentions(text, names):
    return [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", text, re.I)]


def interpret(question, history, start, end):
    previous = next((turn["plan"] for turn in reversed(history) if "plan" in turn), None)
    years = re.findall(r"\b20\d{2}\b", question)
    # A change of ranking direction alone must preserve the whole prior scope.
    direction = RANK_FOLLOWUP.fullmatch(question.strip())
    if previous and direction:
        lowest = direction[1].lower() in ("lowest", "least", "worst")
        return {**previous, "sort": "lowest" if lowest else "highest", "followUp": True}
    check_topic(question, previous)
    summer = SUMMER.search(question)
    if summer:
        if mentions(question, EVENTS) or re.search(r"\b(spring|winter|autumn|fall|holidays?|before|after|outside|today|yesterday)\b", question, re.I):
            raise Clarify("Please ask about one season at a time or select exact dates in Filters.")
        year = int(years[0]) if years else start.year
        summer_start, summer_end = summer_dates(year)
        if end < summer_start or start > summer_end:
            message = (f"Summer runs June 1 through August 31. Your selection "
                       f"({start.date()} – {end.date()}) contains no days from summer {year}.")
            if not years or year == START.year:
                raise SummerOutsideScope(message + f" I can check summer {START.year} in the historical data.")
            raise Clarify(message + f" The historical dataset covers {START.year}.")
    if any(int(y) != start.year for y in years):
        raise Clarify(f"This view only covers {start.year}. Select a matching date range in Filters.")
    if re.search(r"\b(today|yesterday|this month)\b", question, re.I) and end != pd.Timestamp.today().normalize():
        raise Clarify("Choose Current month in Filters to ask about the latest simulated activity.")
    if summer:
        start, end = max(start, summer_start), min(end, summer_end)
    prompt = (f"Available dates: {start.date()} to {end.date()}. "
              f"Regions: {REGIONS}. Categories: {CATEGORIES}. "
              f"Previous query: {json.dumps(previous)}.\nQuestion: {question}")
    query = json.loads(model(prompt))
    if query.get("unavailable") is not False:
        raise Clarify(SCOPE_MESSAGE)
    prior = previous if previous and query.get("followUp") else {}
    for key, choices in [("regions", REGIONS), ("categories", CATEGORIES)]:
        query[key] = mentions(question, choices) or prior.get(key, [])
    if summer:
        query.update(start=str(start.date()), end=str(end.date()))
    elif not re.search(r"\d|today|yesterday|holiday|christmas|black friday|cyber monday|last |this |"
                     + "|".join(r"\b" + m[:3] + r"(?:\w*)\b" for m in MONTHS), question, re.I):
        for field in ("start", "end"):
            query[field] = prior.get(field, "")
    if re.search(r"\b(holiday|holidays)\b", question, re.I):
        if re.search(r"outside|normal|non.?holiday|rest of|other days|regular", question, re.I):
            query.update(group="Holiday", start="", end="")
        else:
            query.update(start=f"{end.year}-11-01", end=f"{end.year}-12-31")
            if query["group"] == "Holiday":
                query["group"] = "Total"
    if re.search(r"\b(today|yesterday)\b", question, re.I):
        today = pd.Timestamp.today().normalize()
        day = today - pd.Timedelta(days=int("yesterday" in question.lower()))
        query.update(start=str(day.date()), end=str(day.date()))
    events = mentions(question, EVENTS)
    if events and not re.search(r"week|before|after|around|since|through", question, re.I):
        dates = sorted(EVENTS[event] for event in events)
        query.update(start=dates[0], end=dates[-1], events=dates)
        if len(dates) > 1:
            query["group"] = "Day"
    if len(query["regions"]) > 1 and query["group"] == "Total":
        query["group"] = "Region"
    if len(query["categories"]) > 1 and query["group"] == "Total":
        query["group"] = "Category"
    if re.search(r"\b(lowest|least|fewest|worst|smallest)\b", question, re.I):
        query["sort"] = "lowest"
    if re.search(r"\b(highest|most|best|largest|top|peak)\b", question, re.I):
        query["sort"] = "highest"
    return query


def aggregate(orders, start, end, group):
    days = daily(orders, start, end)
    refunds = orders[orders.refund_date.between(start, end)]
    days["Refund count"] = refunds.groupby("refund_date").size().reindex(days.index, fill_value=0)
    lag = (refunds.refund_date - refunds.order_date).dt.days
    days["Lag"] = lag.groupby(refunds.refund_date).sum().reindex(days.index, fill_value=0)
    if group == "Holiday":
        parts = []
        for name, part in days.groupby("Holiday days"):
            row = summarize(part)
            row["Group"] = "Holiday" if name else "Outside holidays"
            parts.append(row)
        rows = pd.concat(parts, ignore_index=True)
    else:
        rows = summarize(days, GRAINS.get(group))
        if group in GRAINS:
            rows["Group"] = rows.From.dt.strftime("%b %d")
            if group != "Day":
                rows["Group"] += rows.To.dt.strftime(" – %b %d")
        else:
            rows["Group"] = "Selected period"
    rows["Days to refund"] = rows.Lag / rows["Refund count"].replace(0, float("nan"))
    rows["Average order value"] = rows["Gross sales"] / rows.Orders.replace(0, float("nan"))
    rows["Sales/day"] = rows["Gross sales"] / rows.Days
    rows["Returns/day"] = rows.Returns / rows.Days
    return rows


def calculate(orders, start, end, query):
    metric, group = query["metric"], query["group"]
    if metric not in MEASURES or group not in {*GRAINS, *GROUPS, "Holiday", "Total"}:
        raise Clarify("Which sales or refund metric should I check?")
    try:
        lo = pd.Timestamp(query["start"] or start)
        hi = pd.Timestamp(query["end"] or end)
        if pd.isna(lo) or pd.isna(hi) or hi < lo or hi < start or lo > end:
            raise ValueError
        lo, hi = max(start, lo), min(end, hi)
    except (ValueError, TypeError):
        raise Clarify("Those dates don’t match the active range. Change Filters or ask about dates inside the selection.")
    for key, selected in (("region", query["regions"]), ("category", query["categories"])):
        if set(selected) - set(orders[key].unique()):
            raise Clarify(f"Your {key} filter excludes a requested group. Widen the filter to compare it.")
        if selected:
            orders = orders[orders[key].isin(selected)]
    empty = "No matching activity in these filters. Try a wider date range or another group."
    if orders.empty:
        raise Clarify(empty)
    if group in GROUPS:
        parts = []
        for name, frame in orders.groupby(GROUPS[group]):
            row = aggregate(frame, lo, hi, "Total")
            row["Group"] = " · ".join(name) if isinstance(name, tuple) else name
            parts.append(row)
        rows = pd.concat(parts, ignore_index=True)
    else:
        rows = aggregate(orders, lo, hi, group)
    if len(query.get("events", [])) > 1:
        rows = rows[rows.From.isin(pd.to_datetime(query["events"]))]
        if len(rows) != len(query["events"]):
            raise Clarify("Widen the selected date range to include both events.")
    if not rows[["Orders","Refund count"]].to_numpy().any():
        raise Clarify(empty)
    if group == "Holiday" and len(rows) != 2:
        raise Clarify("Choose dates on both sides of November 1 to compare holiday and nonholiday activity.")
    if group == "Holiday":
        metric = {"Gross sales":"Sales/day", "Returns":"Returns/day"}.get(metric, metric)
    if rows[metric].isna().all():
        raise Clarify(f"{metric} is undefined for the selected activity. Try a wider date range.")
    sort = query["sort"]
    if sort in ("highest", "lowest") or group in GROUPS:
        rows = rows.sort_values(metric, ascending=sort == "lowest", kind="stable")
    cols = list(dict.fromkeys(["Group", metric, *MEASURES, "Sales/day", "Returns/day"]))
    return rows[cols].reset_index(drop=True), metric, lo, hi


def pretty(metric, amount):
    if pd.isna(amount):
        return "undefined"
    if metric in ("Orders", "Refund count"):
        return f"{amount:,.0f}"
    if metric == "Return rate":
        return f"{amount:.2f}%"
    if metric == "Days to refund":
        return f"{amount:,.1f} days"
    return f"${amount:,.2f}"


def answer(question, history, orders, start, end):
    query = interpret(question, history, start, end)
    rows, metric, lo, hi = calculate(orders, start, end, query)
    label = metric.lower()
    first = rows.iloc[0]
    if len(rows) == 2:
        second = rows.iloc[1]
        text = (f"{metric} was {pretty(metric, first[metric])} for {first.Group} "
                f"and {pretty(metric, second[metric])} for {second.Group}.")
    elif len(rows) == 1:
        text = f"{first.Group} · {metric}: {pretty(metric, first[metric])}."
        if metric in METRICS[:3]:
            text = (f"Across {int(first.Orders):,} orders, gross sales were {pretty('Gross sales', first['Gross sales'])}, "
                     f"refunds were {pretty('Returns', first.Returns)} and net sales were {pretty('Net sales', first['Net sales'])}.")
    elif query["sort"] in ("highest", "lowest") or query["group"] in GROUPS:
        winners = rows.loc[rows[metric].eq(first[metric]),"Group"]
        direction = "lowest" if query["sort"] == "lowest" else "highest"
        text = f"{', '.join(winners[:5])} had the {direction} {label} at {pretty(metric, first[metric])}."
    else:
        text = f"{metric} went from {pretty(metric, first[metric])} ({first.Group}) to {pretty(metric, rows.iloc[-1][metric])} ({rows.iloc[-1].Group})."
    if len(rows) == 2:
        diff = rows.iloc[1][metric] - first[metric]
        if pd.notna(diff):
            gap = f"{abs(diff):.2f} percentage points" if metric == "Return rate" else pretty(metric, abs(diff))
            text += f" The difference was {gap}."
    if re.search(r"\b(why|suggest|explain|recommend|opportunit\w*|improve|insights?)\b", question, re.I):
        evidence = rows.iloc[:10].round(2).to_csv(index=False)
        checks = {
            "Return rate": "Compare refund dollars by category.",
            "Orders": "Compare order counts by region and week.",
            "Average order value": "Compare average order value by category.",
        }
        try:
            choice = json.loads(model(f"Question: {question}\nObserved results:\n{evidence}", explain=True))
        except (OSError, subprocess.SubprocessError, ValueError):
            choice = None
        if choice not in checks:
            choice = "Average order value"
        observed = rows.dropna(subset=[choice])
        if len(observed) > 1:
            target = observed.loc[observed[choice].idxmax() if choice == "Return rate" else observed[choice].idxmin()]
            text += f"\n\nOne place to investigate is {target.Group} ({choice.lower()} of {pretty(choice, target[choice])})."
        text += " " + checks[choice] + " The dataset alone cannot establish the cause."
    if SUMMER.search(question) and (lo, hi) != summer_dates(lo.year):
        text = f"For the selected part of summer ({lo.date()} – {hi.date()}): " + text
    filters = [str(lo.date()) + " – " + str(hi.date()), *query["regions"], *query["categories"]]
    return dict(text=text, plan=query, source=" · ".join(filters), rows=rows)
