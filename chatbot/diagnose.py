"""Diagnose exactly where the delay comes from."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

print("=" * 50)

# 1. Raw SQLite write speed
print("\n1. SQLite write speed:")
from chatbot.backend.db import init_db, get_conn
init_db()
conn = get_conn()
for _ in range(3):
    t = time.perf_counter()
    conn.execute("INSERT INTO conversations (session_id, role, content) VALUES (?,?,?)", ("test","user","hello"))
    conn.commit()
    print(f"   {(time.perf_counter()-t)*1000:.1f}ms")
conn.close()

# 2. FAISS load + first query
print("\n2. FAISS index load:")
t = time.perf_counter()
from chatbot.backend.rag import load_index, retrieve
load_index()
print(f"   load: {(time.perf_counter()-t)*1000:.0f}ms")

print("\n3. Embedding query (cold):")
t = time.perf_counter()
retrieve("womens dress", top_k=5)
print(f"   cold: {(time.perf_counter()-t)*1000:.0f}ms")

print("\n4. Embedding query (cached):")
t = time.perf_counter()
retrieve("womens dress", top_k=5)
print(f"   cached: {(time.perf_counter()-t)*1000:.0f}ms")

# 3. Full handle_message timing
print("\n5. Full handle_message timing:")
from chatbot.backend.chat import handle_message
cases = [
    ("hello", "greeting"),
    ("return policy", "return"),
    ("track ORD-000001", "order track"),
    ("womens dress under 1000", "product search cold"),
    ("womens dress under 1000", "product search cached"),
]
for msg, label in cases:
    t = time.perf_counter()
    handle_message("diag", msg)
    print(f"   {label:25s}: {(time.perf_counter()-t)*1000:.0f}ms")

print("\n" + "=" * 50)
print("The numbers above = actual server processing time.")
print("Anything extra you see in the browser = OS TCP stack overhead on localhost.")
