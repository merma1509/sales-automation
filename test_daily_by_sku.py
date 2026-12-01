#!/usr/bin/env python3
"""Smoke tests for daily_by_sku.py — stdlib only, run: python test_daily_by_sku.py"""

import csv
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daily_by_sku


def run_case(rows):
    """Write rows to a temp CSV, run the script logic, return parsed output."""
    with tempfile.TemporaryDirectory() as d:
        inp = os.path.join(d, "in.csv")
        out = os.path.join(d, "out.csv")
        with open(inp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["order_id", "order_date", "sku", "quantity", "price", "status"])
            w.writeheader()
            w.writerows(rows)

        argv = sys.argv
        sys.argv = ["daily_by_sku.py", inp, out]
        try:
            daily_by_sku.main()
        finally:
            sys.argv = argv

        with open(out, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))


def test_basic_aggregation():
    rows = [
        {"order_id": "1", "order_date": "2026-01-01", "sku": "A", "quantity": "2", "price": "100", "status": "delivered"},
        {"order_id": "2", "order_date": "2026-01-01", "sku": "A", "quantity": "1", "price": "50", "status": "cancelled"},
        {"order_id": "3", "order_date": "2026-01-02", "sku": "A", "quantity": "1", "price": "10", "status": "delivered"},
        {"order_id": "4", "order_date": "2026-01-01", "sku": "B", "quantity": "3", "price": "5", "status": "delivered"},
    ]
    out = run_case(rows)
    assert out == [
        {"sku": "A", "order_date": "2026-01-01", "orders": "2", "revenue": "200"},
        {"sku": "A", "order_date": "2026-01-02", "orders": "1", "revenue": "10"},
        {"sku": "B", "order_date": "2026-01-01", "orders": "1", "revenue": "15"},
    ]


def test_duplicate_order_counts_once():
    row = {"order_id": "1", "order_date": "2026-01-01", "sku": "A", "quantity": "2", "price": "100", "status": "delivered"}
    out = run_case([row, dict(row)])
    assert out[0]["orders"] == "1"
    assert out[0]["revenue"] == "200"  # not 400


def test_status_typos_normalized():
    rows = [
        {"order_id": "1", "order_date": "2026-01-01", "sku": "A", "quantity": "1", "price": "100", "status": "Delivered "},
        {"order_id": "2", "order_date": "2026-01-01", "sku": "A", "quantity": "1", "price": "100", "status": "DELIVERED"},
        {"order_id": "3", "order_date": "2026-01-01", "sku": "A", "quantity": "1", "price": "100", "status": "canceled"},
        {"order_id": "4", "order_date": "2026-01-01", "sku": "A", "quantity": "1", "price": "100", "status": "Cancelled"},
    ]
    out = run_case(rows)
    assert out[0]["orders"] == "4"          # cancelled тоже считаются
    assert out[0]["revenue"] == "200"       # только два delivered-варианта


def test_empty_quantity_cancelled():
    rows = [
        {"order_id": "1", "order_date": "2026-01-01", "sku": "A", "quantity": "", "price": "100", "status": "cancelled"},
    ]
    out = run_case(rows)
    assert out[0]["orders"] == "1"
    assert out[0]["revenue"] == "0"


if __name__ == "__main__":
    for name, fn in sorted({k: v for k, v in globals().items() if k.startswith("test_")}.items()):
        fn()
        print(f"PASS {name}")
    print("all tests passed")
