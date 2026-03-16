import urllib.request, json, time

def chat(msg):
    data = json.dumps({"message": msg}).encode()
    req = urllib.request.Request(
        "http://localhost:8000/chat", data=data,
        headers={"Content-Type": "application/json"}, method="POST"
    )
    t = time.time()
    resp = urllib.request.urlopen(req, timeout=120)
    elapsed = time.time() - t
    r = json.loads(resp.read())
    print(f"{elapsed:.2f}s | {msg[:30]:30s} -> {r['reply'][:60]}")

queries = [
    "hello",
    "show me womens dresses",
    "mens jacket under 2000",
    "return policy",
    "size guide",
    "track order ORD-000001",
    "kurta for women with 50% off",
    "what can you do",
]

print("Testing response times...\n")
for q in queries:
    chat(q)
