import urllib.request, json

base = "http://localhost:8000"

# Test products
r = urllib.request.urlopen(f"{base}/products?limit=3")
d = json.loads(r.read())
print(f"Total products: {d['total']}")
for p in d["products"][:3]:
    print(f"  {p['id']} | {p['brand']} | {p['name'][:40]} | Rs{p['price']}")

# Test single product
pid = d["products"][0]["id"]
r = urllib.request.urlopen(f"{base}/products/{pid}")
p = json.loads(r.read())
print(f"\nProduct detail: {p['name'][:50]}")

# Test order
r = urllib.request.urlopen(f"{base}/orders/ORD-000001")
o = json.loads(r.read())
print(f"\nOrder: {o['order_id']} | {o['product']} | {o['status']}")

# Test sample orders
r = urllib.request.urlopen(f"{base}/orders/sample?limit=3")
orders = json.loads(r.read())
print(f"\nSample orders: {len(orders)}")

print("\nAll platform APIs working!")
