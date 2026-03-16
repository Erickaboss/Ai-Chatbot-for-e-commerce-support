"""Order management — seed from ecommerce CSV, query by customer/order ID."""
import os
import re
import pandas as pd
from dotenv import load_dotenv
from .db import get_conn

load_dotenv()
ECOMMERCE_CSV = os.getenv("ECOMMERCE_CSV", "ecommerce_preprocessed.csv")

# Simulated shipment statuses
SHIPMENT_STATUSES = ["Processing", "Confirmed", "Shipped", "Out for Delivery", "Delivered"]

def seed_orders():
    """Load ecommerce CSV into SQLite orders table (once)."""
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    if count > 0:
        conn.close()
        return
    if not os.path.exists(ECOMMERCE_CSV):
        conn.close()
        return
    df = pd.read_csv(ECOMMERCE_CSV)
    df = df.head(10000)  # seed first 10k orders
    for i, row in df.iterrows():
        order_id = f"ORD-{i+1:06d}"
        # Deterministic status based on aging_days
        aging = int(row.get("aging_days", 0) or 0)
        if aging <= 1:
            status = "Processing"
        elif aging <= 3:
            status = "Shipped"
        elif aging <= 7:
            status = "Out for Delivery"
        else:
            status = "Delivered"
        conn.execute(
            """INSERT OR IGNORE INTO orders
               (order_id, customer_id, product, category, quantity, sales,
                status, order_date, shipping_cost, payment_method)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                order_id,
                str(row.get("customer_id", "")),
                str(row.get("product", "")),
                str(row.get("category", "")),
                int(row.get("quantity", 1) or 1),
                float(row.get("sales", 0) or 0),
                status,
                str(row.get("order_date", "")),
                float(row.get("shipping_cost", 0) or 0),
                str(row.get("payment_method", "")),
            )
        )
    conn.commit()
    conn.close()
    print(f"Seeded orders from {ECOMMERCE_CSV}")

def get_order(order_id: str) -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def get_customer_orders(customer_id: str) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM orders WHERE customer_id = ? LIMIT 10", (customer_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def extract_order_id(text: str) -> str | None:
    match = re.search(r"ORD-\d{6}", text.upper())
    return match.group(0) if match else None

def extract_customer_id(text: str) -> str | None:
    match = re.search(r"\b(\d{4,6})\b", text)
    return match.group(1) if match else None

def format_order(order: dict) -> str:
    return (
        f"Order ID: {order['order_id']}\n"
        f"Product: {order['product']} ({order['category']})\n"
        f"Quantity: {order['quantity']} | Total: ${order['sales']:.2f}\n"
        f"Status: {order['status']}\n"
        f"Order Date: {order['order_date']}\n"
        f"Payment: {order['payment_method']}"
    )
