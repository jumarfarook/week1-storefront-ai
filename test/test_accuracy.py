"""End-to-end checks against an independent ledger built from raw CSV strings."""
import base64
import csv
import io
import json
import unittest
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from analytics_core import daily, load, sales_opportunity


def ledger():
    events = defaultdict(lambda: [0, 0, 0])
    ids = set()
    with open("data/orders.csv", newline="") as source:
        for row in csv.DictReader(source):
            order = row["order_id"]
            if not order or order in ids:
                raise ValueError("Missing or duplicate ID")
            ids.add(order)
            sale = date.fromisoformat(row["order_date"])
            cents = Decimal(row["sale_usd"]) * 100
            if cents <= 0 or cents != int(cents) or sale.year != 2025:
                raise ValueError(order)
            refund = row["refund_date"] and date.fromisoformat(row["refund_date"])
            if refund and refund < sale:
                raise ValueError(order)
            for region in (row["region"], "All regions"):
                for category in (row["category"], "All categories"):
                    activity = events[sale, region, category]
                    activity[0] += int(cents)
                    activity[2] += 1
                    if refund:
                        events[refund, region, category][1] += int(cents)
    return events


def values(trace):
    y = trace["y"]
    if isinstance(y, dict):
        return np.frombuffer(base64.b64decode(y["bdata"]), dtype=y["dtype"])
    return np.array(y, dtype=float)


def select(app, label, value):
    next(x for x in app.selectbox if x.label == label).select(value)


def run_export(app):
    exports = []
    original = pd.DataFrame.to_csv

    def capture(frame, *args, **kwargs):
        result = original(frame, *args, **kwargs)
        exports.append(result)
        return result

    with patch.object(pd.DataFrame, "to_csv", capture):
        app.run()
    if app.exception:
        raise AssertionError(app.exception[0].message)
    return pd.read_csv(io.StringIO(exports[-1]))


class Accuracy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = ledger()
        cls.dates = [date(2025, 1, 1) + timedelta(days=i) for i in range(365)]

    def expected(self, region="All regions", category="All categories"):
        return np.array([self.events[d, region, category] for d in self.dates])

    def app(self):
        return AppTest.from_file("app.py", default_timeout=60).run()

    def test_all_daily_filters(self):
        orders = load()
        for r in ["All regions", *orders.region.unique()]:
            for c in ["All categories", *orders.category.unique()]:
                actual = daily(orders, self.dates[0], self.dates[-1], r, c)
                np.testing.assert_allclose(actual[["Gross sales", "Returns", "Orders"]],
                                           self.expected(r,c) / [100,100,1], rtol=0, atol=1e-9)

    def test_overview_chart_and_csv(self):
        app = self.app()
        for grain, key in [("Day", lambda d:d), ("Week", lambda d:d.isocalendar()[:2]),
                           ("Month", lambda d:d.month), ("Quarter", lambda d:(d.month-1)//3)]:
            groups = defaultdict(list)
            for d, event in zip(self.dates, self.expected()):
                groups[key(d)].append((d,event))
            sums = np.array([sum(e for _, e in group) for group in groups.values()])
            gross, refunds, count = (sums / [100,100,1]).T
            reference = {"Gross sales":gross, "Returns":refunds, "Orders":count,
                         "Return rate":100*refunds/gross, "Net sales":gross-refunds}
            app.radio(key="interval").set_value(grain)
            for metric in ["Sales vs. returns", *reference]:
                for mode in ["Trend", "Change vs. previous"]:
                    with self.subTest(grain=grain, metric=metric, mode=mode):
                        select(app,"Metric",metric)
                        select(app,"Display",mode)
                        exported = run_export(app).sort_values("From")
                        self.assertEqual(list(exported.From), [str(g[0][0]) for g in groups.values()])
                        self.assertEqual(list(exported.To), [str(g[-1][0]) for g in groups.values()])
                        traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
                        names = ["Gross sales","Returns"] if metric == "Sales vs. returns" else [metric]
                        self.assertEqual([t["name"] for t in traces], names)
                        for t in traces:
                            name = t["name"]
                            expected = reference[name]
                            col = name + ("" if name == "Orders" else " (%)" if name == "Return rate" else " (USD)")
                            if mode != "Trend":
                                delta = np.diff(expected)
                                if name != "Return rate":
                                    denominator = abs(expected[:-1])
                                    delta = np.divide(100*delta, denominator,
                                                      out=np.full_like(delta, np.nan),
                                                      where=denominator != 0)
                                expected = np.r_[np.nan,delta]
                                col = "Rate Δ (pp)" if name == "Return rate" else name+" Δ (%)"
                            np.testing.assert_allclose(values(t), expected, atol=1e-8)
                            np.testing.assert_allclose(exported[col], expected, atol=.005001)

    def test_holidays_and_spotlight(self):
        app = self.app()
        before, peak = np.split(self.expected(), [304])
        for metric, i in zip(app.metric[4:6], [0,1]):
            self.assertEqual(metric.value, f"${peak[:,i].mean()/100:,.0f}")
            self.assertEqual(metric.delta, f"{100*(peak[:,i].mean()/before[:,i].mean()-1):+.1f}%")
        rate = lambda a: 100*a[:,1].sum()/a[:,0].sum()
        self.assertEqual(app.metric[6].value, f"{rate(peak):.2f}%")
        self.assertEqual(app.metric[6].delta, f"{rate(peak)-rate(before):+.2f} pp")
        note = app.markdown[0].value
        day = next(i for i,d in enumerate(self.dates) if d.strftime("%B %d") in note)
        sales, refunds, n = self.expected()[day]
        for fact in [f"{n:,} orders", f"${sales/100:,.0f}", f"${refunds/100:,.0f}"]:
            self.assertIn(fact,note)
        self.assertIsNone(sales_opportunity(pd.DataFrame({"West":[100]*20, "South":[100]*20})))

    def test_rankings_and_traces(self):
        app = self.app()
        app.radio(key="page").set_value("Regions & categories").run()
        for dim in ["Region", "Category"]:
            app.radio(key="breakdown").set_value(dim)
            app.radio(key="interval").set_value("Day")
            exported = run_export(app)
            traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
            self.assertEqual([t["name"] for t in traces],list(exported[dim]))
            for t in traces:
                label = t["name"]
                events = self.expected(**{dim.lower():label})
                np.testing.assert_allclose(values(t),events[:,0]/100)
                row = exported.loc[exported[dim]==label].iloc[0]
                sale, refund, count = events.sum(axis=0)
                self.assertAlmostEqual(row["Gross sales (USD)"],sale/100)
                self.assertAlmostEqual(row["Returns (USD)"],refund/100)
                self.assertAlmostEqual(row["Net sales (USD)"],(sale-refund)/100)
                self.assertEqual(row["Orders"],count)
                self.assertAlmostEqual(row["Share (%)"],100*sale/self.expected()[:,0].sum(),delta=.005)
                self.assertAlmostEqual(row["Return rate (%)"],100*refund/sale,delta=.005)

    def test_undefined_changes_and_refund_only(self):
        app = self.app()
        select(app, "Date range", "Custom dates")
        app.run()
        app.date_input[0].set_value((date(2025,1,1),)).run()
        self.assertIn("end date", app.info[0].value)
        app.date_input[0].set_value((date(2025,1,1),date(2025,1,3))).run()
        select(app, "Metric", "Returns")
        select(app, "Display", "Change vs. previous")
        result = run_export(app)
        self.assertTrue(result["Returns Δ (%)"].isna().all())
        self.assertIn("No comparable periods", app.info[0].value)
        self.assertFalse(app.get("plotly_chart"))
        select(app, "Metric", "Return rate")
        select(app, "Display", "Trend")
        select(app, "Region", "South")
        select(app, "Category", "Accessories")
        d = date(2025,1,26)
        app.date_input[0].set_value((d,d))
        result = run_export(app)
        self.assertTrue(result["Return rate (%)"].isna().all())
        self.assertEqual(result["Net sales (USD)"].item(), -47.66)
        self.assertIn("undefined", app.info[0].value)
        app.radio(key="page").set_value("Returns")
        refunds = run_export(app)
        self.assertEqual(refunds["Refund (USD)"].item(),47.66)
        self.assertLess(refunds["Order date"].item(),str(d))

    def test_transaction_exports_and_controls(self):
        app = self.app()
        select(app, "Date range", "Holiday season")
        select(app, "Region", "West")
        app.run()
        with open("data/orders.csv",newline="") as source:
            west = [r for r in csv.DictReader(source) if r["region"]=="West"]
        for page, event, amount in [("Sales","order_date","Sale (USD)"),
                                    ("Returns","refund_date","Refund (USD)")]:
            app.radio(key="page").set_value(page).run()
            app.radio(key="scope").set_value("Selected dates")
            app.text_input(key="search").set_value("")
            result = run_export(app)
            expected = {int(r["order_id"]):float(r["sale_usd"]) for r in west
                        if "2025-11-01" <= r[event] <= "2025-12-31"}
            self.assertEqual(len(expected),len(result))
            self.assertEqual(result.set_index("Order ID")[amount].to_dict(),expected)
            if page == "Returns":
                elapsed = pd.to_datetime(result["Refund date"]) - pd.to_datetime(result["Order date"])
                self.assertTrue(elapsed.dt.days.eq(result["Days to refund"]).all())
            for option in ("Lowest amount", "Highest amount", "Oldest first", "Newest first"):
                select(app, "Sort rows", option)
                output = run_export(app)
                col = amount if "amount" in option else ("Order date" if page=="Sales" else "Refund date")
                series = output[col]
                self.assertTrue(series.is_monotonic_increasing if option.startswith(("Oldest","Lowest"))
                                else series.is_monotonic_decreasing)
            for size in (25,50,10):
                app.selectbox(key="limit").select(size).run()
                body = next(h.proto.body for h in app.get("html") if "<table " in h.proto.body)
                self.assertEqual(body.count("<tr>")-1,size)
            app.text_input(key="search").set_value("#"+str(next(iter(expected))))
            self.assertEqual(len(run_export(app)),1)
            app.text_input(key="search").set_value("beauty")
            result = run_export(app)
            self.assertGreater(len(result),0)
            self.assertTrue(result.Category.eq("Beauty").all())

    def test_opportunity_math(self):
        from sklearn.ensemble import IsolationForest
        for key, names in [("region", ["West","South","Northeast","Midwest"]),
                           ("category", ["Electronics","Apparel","Home","Accessories","Beauty"])]:
            amounts = np.stack([self.expected(**{key:name})[:,0] for name in names],axis=1)
            volume = amounts.sum(axis=1)
            shares = amounts / volume[:,None]
            median = np.median(shares,axis=0)
            flagged = IsolationForest(random_state=42).fit_predict(shares) < 0
            gaps = median * volume[:,None] - amounts
            gaps[~flagged] = 0
            gaps[gaps <= .5] = 0
            best = gaps.sum(axis=0).argmax()
            sample = pd.DataFrame(amounts/100,columns=names,index=self.dates)
            result = sales_opportunity(sample)
            self.assertEqual(result["name"],names[best])
            self.assertEqual(result["date"],self.dates[gaps[:,best].argmax()])
            self.assertAlmostEqual(result["gap"],gaps[:,best].sum()/100,places=2)
            self.assertAlmostEqual(result["typical"],median[best]*100)
            self.assertAlmostEqual(result["observed"],shares[gaps[:,best]>0,best].mean()*100)
