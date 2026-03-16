"""Products API — serves fashion + amazon products to the platform frontend."""
import os
import pandas as pd
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()
FASHION_CSV   = os.getenv("FASHION_CSV",   "fashion_preprocessed.csv")
AMZ_CSV       = os.getenv("AMZ_CSV",       "amz_ca_preprocessed.csv")
ECOMMERCE_CSV = os.getenv("ECOMMERCE_CSV", "ecommerce_preprocessed.csv")

def _safe_int(v, default=0):
    try: return int(float(v) if v == v else default)  # v==v is False for NaN
    except: return default

def _safe_float(v, default=0.0):
    try: return float(v) if v == v else default
    except: return default

@lru_cache(maxsize=1)
def _load_products() -> list[dict]:
    products = []
    pid = 1

    # Fashion dataset
    if os.path.exists(FASHION_CSV):
        df = pd.read_csv(FASHION_CSV)
        for _, row in df.iterrows():
            products.append({
                "id": f"F{pid:06d}",
                "name": str(row.get("description", "")),
                "brand": str(row.get("brand", "")),
                "price": _safe_float(row.get("sell_price", 0)),
                "mrp": _safe_float(row.get("mrp", 0)),
                "discount_pct": _safe_int(row.get("discount_pct", 0)),
                "category": str(row.get("category", "")),
                "category_type": str(row.get("category_type", "")),
                "gender": str(row.get("category_gender", "")),
                "sizes": str(row.get("sizes", "")),
                "source": "fashion",
            })
            pid += 1

    # Amazon — clothing only
    if os.path.exists(AMZ_CSV):
        df = pd.read_csv(AMZ_CSV, nrows=50000)
        clothing_kw = ["clothing","fashion","apparel","shoes","accessories",
                       "women","men","kids","sports","luggage","watches","jewellery"]
        mask = df["category"].str.lower().str.contains("|".join(clothing_kw), na=False)
        df = df[mask].head(10000)
        for _, row in df.iterrows():
            price = _safe_float(row.get("price_cad", 0))
            if price <= 0:
                continue
            products.append({
                "id": f"A{pid:06d}",
                "name": str(row.get("title", "")),
                "brand": "",
                "price": round(price * 65, 0),
                "mrp": round(_safe_float(row.get("list_price_cad", 0) or price) * 65, 0),
                "discount_pct": _safe_int(row.get("discount_pct", 0)),
                "category": str(row.get("category", "")),
                "category_type": str(row.get("category", "")),
                "gender": "",
                "sizes": "XS,S,M,L,XL",
                "rating": _safe_float(row.get("rating", 0)),
                "source": "amazon",
            })
            pid += 1

    return products

@lru_cache(maxsize=1)
def _load_orders() -> list[dict]:
    if not os.path.exists(ECOMMERCE_CSV):
        return []
    df = pd.read_csv(ECOMMERCE_CSV).head(10000)
    orders = []
    for i, row in df.iterrows():
        aging = int(row.get("aging_days", 0) or 0)
        if aging <= 1:   status = "Processing"
        elif aging <= 3: status = "Shipped"
        elif aging <= 7: status = "Out for Delivery"
        else:            status = "Delivered"
        orders.append({
            "order_id": f"ORD-{i+1:06d}",
            "customer_id": str(row.get("customer_id", "")),
            "product": str(row.get("product", "")),
            "category": str(row.get("category", "")),
            "quantity": int(row.get("quantity", 1) or 1),
            "sales": float(row.get("sales", 0) or 0),
            "status": status,
            "order_date": str(row.get("order_date", "")),
            "payment_method": str(row.get("payment_method", "")),
        })
    return orders

@lru_cache(maxsize=1)
def _products_by_id() -> dict:
    return {p["id"]: p for p in _load_products()}

@lru_cache(maxsize=1)
def _orders_by_id() -> dict:
    return {o["order_id"]: o for o in _load_orders()}

def get_products(limit=100, offset=0) -> dict:
    all_p = _load_products()
    return {"total": len(all_p), "products": all_p[offset:offset+limit]}

def search_products(q: str, limit=10) -> list[dict]:
    """Fast keyword search across name, brand, category."""
    q_lower = q.lower()
    results = []
    for p in _load_products():
        if (q_lower in p["name"].lower()
                or q_lower in p.get("brand", "").lower()
                or q_lower in p.get("category", "").lower()):
            results.append(p)
            if len(results) >= limit:
                break
    return results

def get_product(pid: str) -> dict | None:
    return _products_by_id().get(pid)

def get_order(order_id: str) -> dict | None:
    return _orders_by_id().get(order_id)

def get_sample_orders(limit=5) -> list[dict]:
    return _load_orders()[:limit]
