"""Test with persistent HTTP connection — shows true server latency."""
import http.client, json, time

conn = http.client.HTTPConnection("localhost", 8000)

def chat(msg, sid=None):
    body = json.dumps({"message": msg, "session_id": sid}).encode()
    t = time.perf_counter()
    conn.request("POST", "/chat", body, {"Content-Type": "application/json"})
    resp = conn.getresponse()
    data = json.loads(resp.read())
    total_ms = (time.perf_counter() - t) * 1000
    server_ms = data.get("ms", "?")
    return data["session_id"], data["reply"], total_ms, server_ms

print("Using persistent connection (true latency)\n")
print(f"{'Query':<35} {'Total':>8}  {'Server':>8}  {'Network':>9}")
print("-" * 65)

sid = None
tests = [
    "hello",
    "return policy",
    "size guide",
    "what can you do",
    "track order ORD-000001",
    "show me womens dresses",
    "mens jacket under 2000",
    "kurta for women with 50% off",
    "show me womens dresses",   # repeat — cached
    "track order ORD-000042",
]

for msg in tests:
    sid, reply, total, srv = chat(msg, sid)
    net = total - srv if isinstance(srv, (int, float)) else "?"
    print(f"{msg:<35} {total:>7.0f}ms  {srv:>6}ms  {net:>7.0f}ms")

conn.close()
print("\nServer ms = actual processing time on server")
print("Network ms = localhost TCP overhead (not internet)")
