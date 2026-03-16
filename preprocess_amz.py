import pandas as pd
import numpy as np

print("Loading dataset...")
df = pd.read_csv('amz_ca_total_products_data_processed.csv', encoding='utf-8', encoding_errors='replace')
print(f"Original shape: {df.shape}")

# ── 1. Drop rows with missing title (only 6) ──────────────────────────────────
df.dropna(subset=['title'], inplace=True)
print(f"After dropping null titles: {df.shape}")

# ── 2. Clean text fields ──────────────────────────────────────────────────────
df['title'] = df['title'].str.strip()
df['categoryName'] = df['categoryName'].str.strip()

# ── 3. Fix price / listPrice ──────────────────────────────────────────────────
# listPrice of 0.0 means no list price was provided — replace with NaN
df['listPrice'] = df['listPrice'].replace(0.0, np.nan)

# price of 0.0 likely means unavailable — replace with NaN
df['price'] = df['price'].replace(0.0, np.nan)

# ── 4. Derive discount_pct where both prices exist ────────────────────────────
mask = df['listPrice'].notna() & df['price'].notna() & (df['listPrice'] > 0)
df['discount_pct'] = np.nan
df.loc[mask, 'discount_pct'] = (
    (df.loc[mask, 'listPrice'] - df.loc[mask, 'price']) / df.loc[mask, 'listPrice'] * 100
).round(2)
# Clamp negatives (price > listPrice edge cases) to 0
df['discount_pct'] = df['discount_pct'].clip(lower=0)

# ── 5. stars: already float, but cap to valid range [0, 5] ───────────────────
df['stars'] = df['stars'].clip(0, 5)

# ── 6. reviews / boughtInLastMonth: ensure non-negative ──────────────────────
df['reviews'] = df['reviews'].clip(lower=0)
df['boughtInLastMonth'] = df['boughtInLastMonth'].clip(lower=0)

# ── 7. isBestSeller: ensure bool ─────────────────────────────────────────────
df['isBestSeller'] = df['isBestSeller'].astype(bool)

# ── 8. Drop URL columns (not useful for ML/analysis) ─────────────────────────
df.drop(columns=['imgUrl', 'productURL'], inplace=True)

# ── 9. Rename columns to snake_case ──────────────────────────────────────────
df.rename(columns={
    'asin': 'asin',
    'title': 'title',
    'stars': 'rating',
    'reviews': 'review_count',
    'price': 'price_cad',
    'listPrice': 'list_price_cad',
    'categoryName': 'category',
    'isBestSeller': 'is_best_seller',
    'boughtInLastMonth': 'bought_last_month'
}, inplace=True)

# ── 10. Final summary ─────────────────────────────────────────────────────────
print(f"\nFinal shape: {df.shape}")
print(f"\nDtypes:\n{df.dtypes}")
print(f"\nNull counts:\n{df.isnull().sum()}")
print(f"\nSample:\n{df.head(3).to_string()}")

# ── 11. Save ──────────────────────────────────────────────────────────────────
out = 'amz_ca_preprocessed.csv'
df.to_csv(out, index=False)
print(f"\nSaved to {out}")
