#!/usr/bin/env python3
"""Build daily_by_sku.csv from a sales export.

Usage: python daily_by_sku.py [input.csv] [output.csv]
Defaults: input = sales.csv, output = daily_by_sku.csv

Rules (from the task):
- orders: number of distinct orders per sku per day, cancelled included
- revenue: sum(quantity * price) for orders with status "delivered" only
- each order counts once even if its row appears twice in the export
- output sorted by sku, then order_date
"""

import csv
import sys
from collections import defaultdict

DELIVERED = "delivered"
CANCELLED = "cancelled"


def normalize_status(raw):
    """Lowercase + strip; treat 'canceled' as a typo of 'cancelled'."""
    s = (raw or "").strip().lower()
    if s == "canceled":
        s = CANCELLED
    return s


def to_int(raw):
    """Parse an integer field; empty/invalid -> 0."""
    try:
        return int(str(raw).strip())
    except (ValueError, TypeError):
        return 0


def main():
    input_csv = sys.argv[1] if len(sys.argv) > 1 else "sales.csv"
    output_csv = sys.argv[2] if len(sys.argv) > 2 else "daily_by_sku.csv"

    # key: (sku, order_date) -> {"orders": set(order_id), "revenue": float}
    agg = defaultdict(lambda: {"orders": set(), "revenue": 0})
    seen = set()  # order_ids already counted, so duplicates count once

    with open(input_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            order_id = (row.get("order_id") or "").strip()
            if not order_id or order_id in seen:
                continue
            seen.add(order_id)

            key = ((row.get("sku") or "").strip(), (row.get("order_date") or "").strip())
            agg[key]["orders"].add(order_id)

            if normalize_status(row.get("status")) == DELIVERED:
                agg[key]["revenue"] += to_int(row.get("quantity")) * to_int(row.get("price"))

    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sku", "order_date", "orders", "revenue"])
        for (sku, order_date), v in sorted(agg.items()):
            w.writerow([sku, order_date, len(v["orders"]), v["revenue"]])

    print(f"{len(seen)} unique orders -> {output_csv}")


if __name__ == "__main__":
    main()
