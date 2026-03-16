import pandas as pd
import numpy as np

print("Loading dataset...")
df = pd.read_csv('E-commerce Dataset.csv', encoding='utf-8', encoding_errors='replace')
print(f"Original shape: {df.shape}")

# ── 1. Parse datetime ─────────────────────────────────────────────────────────
df['Order_Date'] = pd.to_datetime(df['Order_Date'], errors='coerce')
df['Time'] = pd.to_datetime(df['Time'], format='%H:%M:%S', errors='coerce').dt.time

# Extract useful date parts
df['order_year']  = df['Order_Date'].dt.year
df['order_month'] = df['Order_Date'].dt.month
df['order_day']   = df['Order_Date'].dt.day
df['order_dow']   = df['Order_Date'].dt.day_name()

# ── 2. Handle nulls ───────────────────────────────────────────────────────────
# Numeric: fill with median
for col in ['Aging', 'Sales', 'Quantity', 'Discount', 'Shipping_Cost']:
    median = df[col].median()
    df[col] = df[col].fillna(median)
    print(f"  Filled {col} nulls with median={median}")

# Categorical: fill with mode
df['Order_Priority'] = df['Order_Priority'].fillna(df['Order_Priority'].mode()[0])
print(f"  Filled Order_Priority nulls with mode={df['Order_Priority'].mode()[0]}")

# ── 3. Clean & standardise text ───────────────────────────────────────────────
for col in ['Gender', 'Device_Type', 'Customer_Login_type',
            'Product_Category', 'Product', 'Order_Priority', 'Payment_method']:
    df[col] = df[col].str.strip().str.title()

# Normalise payment method values
df['Payment_method'] = df['Payment_method'].str.replace('_', ' ')

# ── 4. Discount: stored as fraction (0.1–0.5) → convert to percentage ─────────
df['Discount'] = (df['Discount'] * 100).round(2)

# ── 5. Quantity: should be integer ───────────────────────────────────────────
df['Quantity'] = df['Quantity'].astype(int)

# ── 6. Aging: days since order — ensure non-negative int ─────────────────────
df['Aging'] = df['Aging'].clip(lower=0).astype(int)

# ── 7. Derived: revenue after discount, profit margin ────────────────────────
df['revenue'] = (df['Sales'] * (1 - df['Discount'] / 100)).round(2)
df['profit_margin_pct'] = ((df['Profit'] / df['Sales']) * 100).round(2)

# ── 8. Rename columns to snake_case ──────────────────────────────────────────
df.rename(columns={
    'Order_Date': 'order_date',
    'Time': 'order_time',
    'Aging': 'aging_days',
    'Customer_Id': 'customer_id',
    'Gender': 'gender',
    'Device_Type': 'device_type',
    'Customer_Login_type': 'login_type',
    'Product_Category': 'category',
    'Product': 'product',
    'Sales': 'sales',
    'Quantity': 'quantity',
    'Discount': 'discount_pct',
    'Profit': 'profit',
    'Shipping_Cost': 'shipping_cost',
    'Order_Priority': 'order_priority',
    'Payment_method': 'payment_method'
}, inplace=True)

# ── 9. Final summary ──────────────────────────────────────────────────────────
print(f"\nFinal shape: {df.shape}")
print(f"\nDtypes:\n{df.dtypes}")
print(f"\nNull counts:\n{df.isnull().sum()}")
print(f"\nSample:\n{df.head(3).to_string()}")

# ── 10. Save ──────────────────────────────────────────────────────────────────
out = 'ecommerce_preprocessed.csv'
df.to_csv(out, index=False)
print(f"\nSaved to {out}")
