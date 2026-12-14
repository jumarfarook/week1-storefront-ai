import json
import unittest
from unittest.mock import patch
import pandas as pd
from streamlit.testing.v1 import AppTest
from analytics_core import START, END, HOLIDAY, FREQ, daily, load, summarize


def grid(app):
    return next(h.proto.body for h in app.get("html") if "<table " in h.proto.body)


class Checks(unittest.TestCase):
    def test_totals(self):
        orders = load()
        days = daily(orders, START, END)
        for grain in FREQ:
            rows = summarize(days, grain)
            self.assertEqual(rows.Orders.sum(), len(orders))
            self.assertEqual(rows["Holiday days"].sum(), 61)
            self.assertAlmostEqual(rows["Gross sales"].sum(), orders.sale_usd.sum())
            self.assertAlmostEqual(rows.Returns.sum(), orders.loc[orders.refund_date <= END,"sale_usd"].sum())
            self.assertAlmostEqual(rows["Net sales"].sum(), rows["Gross sales"].sum()-rows.Returns.sum())
        self.assertEqual(summarize(days,"Weekly").Partial.sum(), 2)
        one = orders[orders.refund_date.between(HOLIDAY, END)].iloc[:1]
        date = one.refund_date.iloc[0]
        row = summarize(daily(one,date,date)).iloc[0]
        self.assertEqual(row.Returns, one.sale_usd.iloc[0])
        self.assertTrue(row.isna()["Return rate"])

    def test_views(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value,"$5,476,133")
        app.selectbox(key="window").select("Holiday season")
        app.selectbox(key="region").select("West")
        app.selectbox(key="category").select("Beauty").run()
        expected = [m.value for m in app.metric[:4]]
        self.assertNotEqual(expected[0], "$5,476,133")
        self.assertEqual(len(app.radio(key="page").options), 5)
        app.radio(key="interval").set_value("Month").run()
        next(x for x in app.selectbox if x.label == "Display").select("Change vs. previous").run()
        self.assertIn("Gross sales Δ (%)", grid(app))
        for name in ["Sales", "Returns", "Regions & categories", "Sally", "Overview"]:
            app.radio(key="page").set_value(name).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox(key="region").value, "West")
            self.assertEqual(app.selectbox(key="window").value, "Holiday season")
        self.assertEqual(expected,[m.value for m in app.metric[:4]])
        app.button[0].click().run()
        self.assertEqual(app.metric[0].value,"$5,476,133")

    def test_executive_briefing(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()

        def briefing():
            self.assertFalse(app.exception)
            return "".join(h.proto.body for h in app.get("html") if '<section class="briefing"' in h.proto.body)

        original = briefing()
        for value in ["AI executive briefing", "+74.6%", "+101.2%", "faster than sales",
                      "Electronics", "$33,066", "36 flagged days", "Sep 28"]:
            self.assertIn(value, original)
        app.radio(key="interval").set_value("Quarter").run()
        self.assertEqual(briefing(), original)
        app.selectbox(key="window").select("Holiday season")
        app.selectbox(key="region").select("West")
        app.selectbox(key="category").select("Beauty").run()
        self.assertIn("$524.36", briefing())
        self.assertIn("741 orders", briefing())
        self.assertNotIn("Electronics", briefing())
        self.assertNotIn("Holiday days compared", briefing())
        app.radio(key="page").set_value("Sales").run()
        self.assertFalse(briefing())
        app.radio(key="page").set_value("Overview").run()
        app.selectbox(key="window").select("Custom dates").run()
        app.selectbox(key="region").select("South")
        app.selectbox(key="category").select("Accessories")
        day = pd.Timestamp("2025-01-26").date()
        app.date_input[0].set_value((day, day)).run()
        self.assertIn("$47.66 refunded", briefing())
        self.assertIn("undefined", briefing())
        self.assertNotIn("flagged", briefing())
        app.selectbox(key="region").select("Midwest")
        app.selectbox(key="category").select("Beauty")
        app.date_input[0].set_value((START.date(), START.date())).run()
        self.assertFalse(briefing())

    def test_empty(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        app.selectbox(key="window").select("Custom dates").run()
        app.selectbox(key="region").select("Midwest")
        app.selectbox(key="category").select("Beauty")
        app.date_input[0].set_value((START.date(), START.date())).run()
        for view in ["Overview", "Sales", "Returns", "Regions & categories", "Sally"]:
            app.radio(key="page").set_value(view).run()
            self.assertFalse(app.exception)
            self.assertIn("No sales or returns", app.info[0].value)
            self.assertFalse(app.metric)

    def test_activity(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        for page, amount in [("Sales", "Sale (USD)"), ("Returns", "Refund (USD)")]:
            app.radio(key="page").set_value(page).run()
            self.assertEqual(app.selectbox(key="window").value, "Current month")
            for index, scope in [(0, "Today"), (2, "Month to date")]:
                exports = []
                original = pd.DataFrame.to_csv
                def capture(frame, *args, **kwargs):
                    exports.append(frame.copy())
                    return original(frame, *args, **kwargs)
                with patch.object(pd.DataFrame, "to_csv", capture):
                    app.radio(key="scope").set_value(scope).run()
                self.assertFalse(app.exception)
                rows = exports[-1]
                self.assertEqual(app.metric[index].value, f"${rows[amount].sum():,.2f}")
                self.assertEqual(app.metric[index+1].value, f"{len(rows):,}")
                self.assertEqual(len(app.get("download_button")), 1)
        app.selectbox(key="region").select("West").run()
        app.radio(key="page").set_value("Sales").run()
        self.assertIn(">West</td>", grid(app))
        app.button[0].click().run()
        self.assertEqual(app.selectbox(key="region").value, "All regions")

    def test_month_boundary(self):
        from analytics_core import current_orders, transactions
        day = END.replace(day=1)
        orders = current_orders(day)
        refunds = transactions(orders, day, day, True)
        self.assertGreater(len(refunds), 0)
        self.assertTrue((refunds["Order date"] < day.date()).all())
        self.assertAlmostEqual(refunds["Refund (USD)"].sum(), daily(orders,day,day).Returns.sum())

    def test_intervals_and_search(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        app.selectbox(key="window").select("Holiday season").run()
        app.selectbox(key="window").select("Full year").run()
        for page in ("Sales", "Returns"):
            app.radio(key="page").set_value(page).run()
            for label, count in [("Day",365), ("Week",53), ("Month",12), ("Quarter",4)]:
                app.radio(key="interval").set_value(label).run()
                self.assertFalse(app.exception)
                series = json.loads(app.get("plotly_chart")[0].proto.spec)["data"][0]
                self.assertEqual(len(series["customdata"]), count)
        app.radio(key="scope").set_value("Selected dates").run()
        first = grid(app)
        next(b for b in app.button if b.label == "›").click().run()
        self.assertNotEqual(first, grid(app))
        app.text_input(key="search").set_value("Beauty").run()
        self.assertIn("Beauty", grid(app))
        self.assertNotIn("Electronics", grid(app))
        app.text_input(key="search").set_value("no-such-order").run()
        self.assertTrue(any("No matching orders" in i.value for i in app.info))

    def test_rankings(self):
        from analytics_core import sales_breakdown, sales_opportunity
        orders = load()
        for key in ["region", "category"]:
            totals, sales = sales_breakdown(orders, START, END, key)
            expected = orders.groupby(key).cents.sum().sort_values(ascending=False)
            self.assertEqual(list(expected.index), list(totals.index))
            self.assertAlmostEqual(totals["Share (%)"].sum(), 100)
            self.assertAlmostEqual(totals.Returns.sum(), orders.loc[orders.refund_date <= END,"sale_usd"].sum())
            for name in expected.index:
                self.assertAlmostEqual(expected[name] / 100, sales[name].sum())
                self.assertAlmostEqual(totals.at[name, "Gross sales"], sales[name].sum())
            for grain in FREQ.values():
                grouped = sales.groupby(sales.index.to_period(grain)).sum()
                self.assertAlmostEqual(grouped.sum().sum(), expected.sum() / 100)
            self.assertIsNone(sales_opportunity(sales.iloc[:13]))
            self.assertIsNone(sales_opportunity(sales.iloc[:, :1]))
            self.assertEqual(sales_opportunity(sales), sales_opportunity(sales))
        tied = pd.DataFrame({"A": [1]*20, "B": [1]*20})
        self.assertIsNone(sales_opportunity(tied))

    def test_comparison(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        app.radio(key="page").set_value("Regions & categories").run()
        self.assertFalse(app.exception)
        self.assertIn("West", grid(app))
        self.assertEqual(len([m for m in app.markdown if "gap totaled" in m.value]), 2)
        app.radio(key="breakdown").set_value("Category").run()
        app.radio(key="interval").set_value("Quarter").run()
        chart = json.loads(app.get("plotly_chart")[0].proto.spec)
        self.assertEqual(len(chart["data"]), 5)
        self.assertEqual(len(chart["data"][0]["customdata"]), 4)
        self.assertIn("Electronics", grid(app))
        app.selectbox(key="category").select("Home").run()
        self.assertNotIn("Electronics", grid(app))
        self.assertTrue(any("Clear the category" in item.value for item in app.caption))
        app.button[0].click().run()
        self.assertIn("Electronics", grid(app))
