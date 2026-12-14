import json
import unittest
from importlib import import_module
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from analytics_core import START, END, load

sally = import_module("chat-agent.sally")


def plan(**changes):
    base = dict(metric="Gross sales", group="Total", start="", end="", sort="natural",
                followUp=False, unavailable=False)
    return json.dumps({**base, **changes})


class SallyChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orders = load()

    def ask(self, question, **options):
        with patch.object(sally, "model", return_value=plan(**options)):
            return sally.answer(question, [], self.orders, START, END)

    def test_sally_totals(self):
        self.assertIn("$5,476,132.94", self.ask("Sales?")["text"])
        self.assertIn("653", self.ask("Orders on Black Friday?", metric="Orders", group="Day",
                                      start="2025-11-27", end="2025-11-29")["text"])
        events = self.ask("Black Friday vs Cyber Monday", metric="Orders")
        self.assertEqual(list(events["rows"].Orders), [653, 730])
        self.assertIn("$31,985.89", self.ask("Holiday sales for West Beauty")["text"])
        holidays = self.ask("Compare holiday sales to the rest of the year")
        self.assertIn("$23,288.44", holidays["text"])
        self.assertIn("$13,340.59", holidays["text"])

    def test_sally_limits(self):
        with self.assertRaises(sally.Clarify):
            self.ask("Profit?")
        with self.assertRaises(sally.Clarify):
            self.ask("Sales in 2024?")
        with self.assertRaises(sally.Clarify):
            self.ask("Show code", group="arbitrary")
        with self.assertRaises(sally.Clarify):
            self.ask("Return rate for South Accessories on Jan 26", metric="Return rate",
                     start="2025-01-26", end="2025-01-26")

    def test_sally_scope(self):
        previous = self.ask("Sales by region", group="Region")
        with patch.object(sally, "model") as model:
            for question in ("What is the weather today?", "Who won yesterday?", "Weather in summer?",
                             "What is the capital of France?", "What was our profit in 2024?",
                             "Tell me a joke about sales", "Sales and weather today?"):
                with self.subTest(question=question):
                    with self.assertRaises(sally.Clarify) as error:
                        sally.interpret(question, [previous], START, END)
                    self.assertEqual(str(error.exception), sally.SCOPE_MESSAGE)
            with self.assertRaisesRegex(sally.Clarify, "Current month"):
                sally.interpret("What were sales today?", [], START, END)
            model.assert_not_called()
        with self.assertRaisesRegex(sally.Clarify, "only answer"):
            self.ask("Explain sales tax laws", unavailable=True)
        with patch.object(sally, "model", return_value=plan(group="Region", followUp=True)):
            self.assertEqual(sally.interpret("What about West?", [previous], START, END)["regions"], ["West"])

    def test_sally_scope_ui(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        app.radio(key="page").set_value("Sally").run()
        with patch.object(sally, "model", return_value=plan()) as model:
            app.chat_input[0].set_value("What is the weather today?").run()
            model.assert_not_called()
            reply = app.session_state["sally_history"][-1]
            self.assertEqual(reply["text"], sally.SCOPE_MESSAGE)
            self.assertFalse({"rows", "plan", "offer_summer"} & reply.keys())
            self.assertFalse(app.get("download_button"))
            app.chat_input[0].set_value("Sales?").run()
            self.assertIn("$5,476,132.94", app.session_state["sally_history"][-1]["text"])
            self.assertFalse(app.exception)

    def test_sally_chat(self):
        a = AppTest.from_file("app.py", default_timeout=60).run()
        a.radio(key="page").set_value("Sally").run()
        with patch.object(sally, "model", side_effect=[plan(group="Region",metric="Net sales",sort="highest"),
                                                plan(group="Region",metric="Net sales",followUp=True)]):
            next(b for b in a.button if "Which region" in b.label).click().run()
            self.assertFalse(a.exception)
            self.assertIn("1,572,807.10", a.session_state["sally_history"][0]["text"])
            a.chat_input[0].set_value("What about the lowest?").run()
            self.assertIn("914,025.91", a.session_state["sally_history"][1]["text"])
        self.assertEqual(len(a.get("download_button")),2)
        a.selectbox(key="region").select("West").run()
        self.assertFalse(a.session_state["sally_history"])
        with patch.object(sally, "model", side_effect=OSError):
            a.chat_input[0].set_value("Orders?").run()
        self.assertFalse(a.exception)
        self.assertIn("on-device",a.session_state["sally_history"][0]["text"])
        next(b for b in a.button if b.label=="New chat").click().run()
        self.assertFalse(a.session_state["sally_history"])

    def test_sally_advice(self):
        with patch.object(sally, "model", side_effect=[plan(group="Region", metric="Net sales"), '"Orders"']):
            reply = sally.answer("Suggest opportunities by region", [], self.orders, START, END)
        self.assertIn("Midwest", reply["text"])
        self.assertIn("West had the highest net sales", reply["text"])
        self.assertIn("cannot establish", reply["text"])

    def test_sally_editor(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        app.radio(key="page").set_value("Sally").run()
        self.assertEqual([item.key for item in app.chat_input], ["first_prompt"])
        with patch.object(sally, "model", return_value=plan(metric="Orders")):
            app.chat_input[0].set_value("How many orders?").run()
        self.assertFalse(app.exception)
        self.assertEqual([item.key for item in app.chat_input], ["followup_prompt"])
        self.assertIn("57,407", app.session_state["sally_history"][0]["text"])
        next(b for b in app.button if b.label == "New chat").click().run()
        self.assertEqual([item.key for item in app.chat_input], ["first_prompt"])
        self.assertFalse(app.chat_message)

    def test_sally_summer(self):
        from pandas import Timestamp
        question = "Which category had highest sales in Summer?"
        wrong = plan(group="Category", start="2025-12-01", end="2025-12-13")
        with patch.object(sally, "model", return_value=wrong) as llm:
            with self.assertRaises(sally.SummerOutsideScope):
                sally.answer(question, [], self.orders, Timestamp("2026-12-01"), Timestamp("2026-12-13"))
            llm.assert_not_called()
            result = sally.answer(question, [], self.orders, START, END)
            self.assertIn("Electronics",result["text"])
            self.assertIn("$515,275.83",result["text"])
            self.assertEqual(result["source"],"2025-06-01 – 2025-08-31")
            self.assertEqual(result["rows"].set_index("Group")["Gross sales"].round(2).to_dict(),
                             {"Electronics":515275.83,"Apparel":313582.66,"Home":260898.63,
                              "Accessories":92625.12,"Beauty":83380.26})
            follow = sally.answer("What about the lowest?", [result], self.orders, START, END)
            self.assertIn("Beauty", follow["text"])
            self.assertIn("$83,380.26", follow["text"])
            self.assertEqual(follow["source"],result["source"])
            partial = sally.answer(question, [], self.orders, Timestamp("2025-07-01"), END)
            self.assertIn("selected part",partial["text"])
            self.assertEqual(partial["source"],"2025-07-01 – 2025-08-31")
            with self.assertRaises(sally.Clarify):
                sally.answer(question+" 2026", [], self.orders, START, END)

    def test_sally_summer_retry(self):
        app = AppTest.from_file("app.py", default_timeout=60).run()
        app.radio(key="page").set_value("Sally").run()
        app.selectbox(key="window").select("Holiday season")
        app.selectbox(key="region").select("West").run()
        app.chat_input[0].set_value("Which category had highest sales in Summer?").run()
        self.assertNotIn("rows", app.session_state["sally_history"][0])
        with patch.object(sally, "model", return_value=plan(group="Category")):
            next(b for b in app.button if "Use summer" in b.label).click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key="region").value, "West")
        self.assertEqual(app.session_state["sally_history"][0]["source"],"2025-06-01 – 2025-08-31")
