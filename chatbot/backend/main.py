"""FastAPI application entry point."""
import uuid
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from contextlib import asynccontextmanager
import os

from .db import init_db
from .orders import seed_orders
from .rag import load_index
from .embeddings import get_embedder
from .chat import handle_message
from .memory import get_history, clear_history, start_writer
from .products_api import get_products, get_product, get_order as get_order_api, get_sample_orders, search_products

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing database...")
    init_db()
    start_writer()  # background SQLite write thread
    print("Seeding orders...")
    seed_orders()
    print("Loading embedding model...")
    get_embedder()
    print("Loading FAISS product index...")
    load_index()
    print("Chatbot ready.")
    yield

app = FastAPI(title="E-commerce Chatbot API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve chatbot UI at /chat-ui
CHATBOT_FRONTEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")

# Serve platform frontend at /
PLATFORM_FRONTEND = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "platform", "frontend")

def _platform_file(name: str):
    return FileResponse(os.path.join(PLATFORM_FRONTEND, name))

@app.get("/")
async def serve_home():
    return _platform_file("index.html")

@app.get("/index.html")
async def serve_index():
    return _platform_file("index.html")

@app.get("/products.html")
async def serve_products():
    return _platform_file("products.html")

@app.get("/product.html")
async def serve_product():
    return _platform_file("product.html")

@app.get("/cart.html")
async def serve_cart():
    return _platform_file("cart.html")

@app.get("/orders.html")
async def serve_orders():
    return _platform_file("orders.html")

@app.get("/chat-ui")
async def serve_chatbot_ui():
    return FileResponse(os.path.join(CHATBOT_FRONTEND, "index.html"))

# Mount platform static assets
if os.path.exists(PLATFORM_FRONTEND):
    app.mount("/assets", StaticFiles(directory=os.path.join(PLATFORM_FRONTEND, "assets")), name="assets")

class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str

class ChatResponse(BaseModel):
    session_id: str
    reply: str

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    session_id = req.session_id or str(uuid.uuid4())
    import time
    t = time.perf_counter()
    loop = asyncio.get_event_loop()
    reply = await loop.run_in_executor(None, handle_message, session_id, req.message)
    ms = int((time.perf_counter() - t) * 1000)
    from fastapi.responses import JSONResponse
    return JSONResponse({"session_id": session_id, "reply": reply, "ms": ms})

@app.get("/history/{session_id}")
async def history(session_id: str):
    return {"session_id": session_id, "messages": get_history(session_id, limit=50)}

@app.delete("/history/{session_id}")
async def delete_history(session_id: str):
    clear_history(session_id)
    return {"status": "cleared"}

@app.get("/health")
async def health():
    return {"status": "ok"}

# ── Platform API ──────────────────────────────────────────────────────────────

@app.get("/products/search")
async def products_search(q: str = "", limit: int = 10):
    if not q.strip():
        return []
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, search_products, q, limit)

@app.get("/products")
async def products(limit: int = 100, offset: int = 0):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, get_products, limit, offset)

@app.get("/products/{product_id}")
async def product(product_id: str):
    p = get_product(product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return p

@app.get("/orders/sample")
async def sample_orders(limit: int = 5):
    return get_sample_orders(limit)

@app.get("/orders/{order_id}")
async def order_detail(order_id: str):
    o = get_order_api(order_id.upper())
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    return o
