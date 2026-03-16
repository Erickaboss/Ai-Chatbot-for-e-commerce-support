"""Profile exactly where time is spent in handle_message."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

# Patch save_message to measure it
import chatbot.backend.memory as mem_mod
_orig_save = mem_mod.save_message
def timed_save(sid, role, content):
    t = time.perf_counter()
    _orig_save(sid, role, content)
    print(f"  save_message({role}): {(time.perf_counter()-t)*1000:.1f}ms")
mem_mod.save_message = timed_save

import chatbot.backend.rag as rag_mod
_orig_retrieve = rag_mod.retrieve
def timed_retrieve(query, top_k=5):
    t = time.perf_counter()
    r = _orig_retrieve(query, top_k)
    print(f"  retrieve(): {(time.perf_counter()-t)*1000:.1f}ms")
    return r
rag_mod.retrieve = timed_retrieve

from chatbot.backend.db import init_db
from chatbot.backend.orders import seed_orders
from chatbot.backend.rag import load_index
from chatbot.backend.embeddings import get_embedder
from chatbot.backend.chat import handle_message

print("Initializing...")
init_db(); seed_orders(); get_embedder(); load_index()
print("Ready.\n")

tests = [
    ("hello", "greeting"),
    ("return policy", "return_refund"),
    ("track order ORD-000001", "track_order"),
    ("show me womens dresses under 1000", "product_search — cold"),
    ("show me womens dresses under 1000", "product_search — cached"),
    ("mens jacket 40% off", "product_search"),
]

sid = "profile-session"
for msg, label in tests:
    t = time.perf_counter()
    reply = handle_message(sid, msg)
    total = (time.perf_counter() - t) * 1000
    print(f"[{total:.0f}ms] {label}")
    print()
