import pandas as pd
import numpy as np

print("Loading dataset...")
df = pd.read_csv('FashionDataset.csv', encoding='utf-8', encoding_errors='replace')
print(f"Original shape: {df.shape}")

# ── 1. Drop unnamed index column ──────────────────────────────────────────────
df.drop(columns=['Unnamed: 0'], inplace=True)

# ── 2. Rename columns (fix typo + snake_case) ─────────────────────────────────
df.rename(columns={
    'BrandName': 'brand',
    'Deatils': 'description',
    'Sizes': 'sizes',
    'MRP': 'mrp',
    'SellPrice': 'sell_price',
    'Discount': 'discount_pct',
    'Category': 'category'
}, inplace=True)

# ── 3. Clean MRP: strip 'Rs\n' and convert to numeric ───────────────────────
df['mrp'] = df['mrp'].str.replace(r'Rs\s*\n?', '', regex=True).str.strip()
df['mrp'] = pd.to_numeric(df['mrp'], errors='coerce')
null_mrp = df['mrp'].isnull().sum()
print(f"  MRP nulls after parse: {null_mrp} (dropping)")
df.dropna(subset=['mrp'], inplace=True)
df['mrp'] = df['mrp'].astype(int)

# ── 3b. Clean SellPrice: convert to numeric ───────────────────────────────────
df['sell_price'] = pd.to_numeric(df['sell_price'], errors='coerce')
df.dropna(subset=['sell_price'], inplace=True)
df['sell_price'] = df['sell_price'].astype(int)

# ── 4. Clean Discount: strip '% off' and convert to int ──────────────────────
df['discount_pct'] = df['discount_pct'].str.replace(r'%\s*off', '', regex=True).str.strip().astype(int)

# ── 5. Validate: sell_price should be <= mrp ─────────────────────────────────
invalid = (df['sell_price'] > df['mrp']).sum()
print(f"  Rows where sell_price > mrp: {invalid} (dropping)")
df = df[df['sell_price'] <= df['mrp']]

# ── 6. Verify discount consistency: recalculate and flag large mismatches ─────
df['discount_pct_calc'] = ((1 - df['sell_price'] / df['mrp']) * 100).round(0).astype(int)
mismatch = (abs(df['discount_pct'] - df['discount_pct_calc']) > 5).sum()
print(f"  Discount mismatches (>5% diff): {mismatch} — using calculated value")
df['discount_pct'] = df['discount_pct_calc']
df.drop(columns=['discount_pct_calc'], inplace=True)

# ── 7. Clean sizes: strip 'Size:' prefix, split into list-like string ─────────
df['sizes'] = df['sizes'].str.replace(r'^Size:', '', regex=True).str.strip()

# ── 8. Clean text fields ──────────────────────────────────────────────────────
df['brand'] = df['brand'].str.strip().str.title()
df['description'] = df['description'].str.strip()
df['category'] = df['category'].str.strip()

# Split category into sub-parts: e.g. 'Westernwear-Women' → type + gender
df['category_type'] = df['category'].str.split('-').str[0]
df['category_gender'] = df['category'].str.split('-').str[1]

# ── 9. Drop duplicates ────────────────────────────────────────────────────────
before = len(df)
df.drop_duplicates(inplace=True)
print(f"  Dropped {before - len(df)} duplicate rows")

# ── 10. Final summary ─────────────────────────────────────────────────────────
print(f"\nFinal shape: {df.shape}")
print(f"\nDtypes:\n{df.dtypes}")
print(f"\nNull counts:\n{df.isnull().sum()}")
print(f"\nSample:\n{df.head(3).to_string()}")

# ── 11. Save ──────────────────────────────────────────────────────────────────
out = 'fashion_preprocessed.csv'
df.to_csv(out, index=False)
print(f"\nSaved to {out}")
