"""Rebuild the demo orders with the Python standard library."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

FILE = Path(__file__).parent / "data" / "orders.csv"
# Typical ticket in dollars and probability of a full refund.
PRODUCTS = {"Apparel": (68, .19), "Beauty": (39, .05), "Electronics": (165, .08),
            "Home": (91, .09), "Accessories": (52, .12)}
PROMOS = {"07-15": 2.1, "11-27": 1.7, "11-28": 3.2, "11-29": 1.7,
          "11-30": 1.7, "12-01": 3.0, "12-24": .5, "12-25": .35}


FIELDS = ["order_id", "order_date", "region", "category", "sale_usd", "refund_date"]


def order_rows(start, end, seed):
    rng = random.Random(seed)
    order = 0
    for i in range((end - start).days + 1):
        day = start + timedelta(days=i)
        seasonal = [1, .91, 1.05, 1, 1.12, 1.08, 1.18, 1.1, 1.2, 1.26, 1.72, 1.95][day.month-1]
        promo = PROMOS.get(day.strftime("%m-%d"), 1)
        volume = 120 * seasonal * promo * (1.15 if day.weekday() >= 5 else 1)
        for _ in range(round(volume * rng.uniform(.83, 1.17))):
            order += 1
            region = rng.choices(["West", "South", "Midwest", "Northeast"], [32, 28, 19, 21])[0]
            category = rng.choices(list(PRODUCTS), [32, 15, 21, 19, 13])[0]
            price, risk = PRODUCTS[category]
            price *= rng.lognormvariate(0, .46) * (.82 if promo > 1 else 1)
            refund = ""
            if rng.random() < risk + (.025 if day.month >= 11 else 0):
                refund = day + timedelta(days=round(rng.triangular(2, 30, 9)))
            yield order, day, region, category, f"{price:.2f}", refund


def generate():
    FILE.parent.mkdir(exist_ok=True)
    with FILE.open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(FIELDS)
        writer.writerows(order_rows(date(2025, 1, 1), date(2025, 12, 31), 42))


if __name__ == "__main__":
    generate()
