"""
Chat handler — instant responses for all known intents.
Embedder is ONLY called for product_search / general intents.
Everything else (greetings, orders, returns, size, help) returns in <50ms.
"""
import os
import re
import ollama as ollama_client
from dotenv import load_dotenv

from .intent import classify_intent, extract_price_filter, extract_gender, extract_discount_filter
from .rag import retrieve
from .orders import get_order, get_customer_orders, extract_order_id, extract_customer_id, format_order
from .memory import get_history, save_message

load_dotenv()
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# ── Static responses (zero latency) ──────────────────────────────────────────

WELCOME = (
    "Hi! 👋 I'm **ShopBot**.\n\n"
    "• 👗 Find clothes — *\"women's kurta under ₹800\"*\n"
    "• 📦 Track order — *\"track ORD-000123\"*\n"
    "• 🔄 Returns — *\"how do I return an item?\"*\n"
    "• 📏 Sizing — *\"what size should I pick?\"*\n\n"
    "What are you looking for?"
)

HELP = (
    "Here's what I can do:\n\n"
    "🔍 **Find products** — type, gender, budget, discount\n"
    "📦 **Track order** — give me `ORD-000123`\n"
    "📋 **Order history** — give me your Customer ID\n"
    "🔄 **Returns & refunds** — ask about our policy\n"
    "📏 **Size guide** — ask *\"what size should I get?\"*"
)

RETURN_POLICY = (
    "**Return Policy:**\n\n"
    "✅ Returns within **30 days** of delivery\n"
    "✅ Items must be unused with original tags\n"
    "✅ Refunds in **5–7 business days**\n"
    "✅ Damaged/defective → full refund, no return shipping\n"
    "✅ Exchanges available with your Order ID\n\n"
    "To start a return, share your Order ID."
)

SIZE_GUIDE = (
    "**Size Guide:**\n\n"
    "| Size | Bust | Waist | Hip |\n"
    "|------|------|-------|-----|\n"
    "| XS   | 32\"  | 24\"   | 34\" |\n"
    "| S    | 34\"  | 26\"   | 36\" |\n"
    "| M    | 36\"  | 28\"   | 38\" |\n"
    "| L    | 38\"  | 30\"   | 40\" |\n"
    "| XL   | 40\"  | 32\"   | 42\" |\n"
    "| XXL  | 42\"  | 34\"   | 44\" |\n\n"
    "💡 When between sizes, size up for comfort."
)

FAREWELL = "Thanks for visiting! Have a great day. 👋"

ORDER_ASK = (
    "Please share your **Order ID** (e.g. `ORD-000123`) "
    "or **Customer ID** and I'll pull it up right away."
)

NO_RESULTS = (
    "I couldn't find exact matches. Try being more specific — e.g.:\n"
    "• *\"women's dress under ₹1000\"*\n"
    "• *\"men's jacket with 40% discount\"*\n"
    "• *\"kurta size M\"*"
)

# ── Helpers ───────────────────────────────────────────────────────────────────

def _filter(products, min_price=None, max_price=None, gender=None, min_discount=None):
    out = []
    for p in products:
        if min_price and p.get("price", 0) < min_price:
            continue
        if max_price and p.get("price", 0) > max_price:
            continue
        if min_discount and p.get("discount_pct", 0) < min_discount:
            continue
        if gender and p.get("source") == "fashion":
            if gender.lower() not in p.get("gender", "").lower():
                continue
        out.append(p)
    return out


def _fmt_products(products):
    lines = []
    for i, p in enumerate(products[:5], 1):
        if p.get("source") == "fashion":
            name = p.get("description") or p.get("name", "")
            brand = p.get("brand", "")
            price = p.get("price", 0)
            disc = f"  🏷️ {p['discount_pct']:.0f}% off" if p.get("discount_pct", 0) > 0 else ""
            sizes = p.get("sizes", "")
            lines.append(
                f"**{i}. {brand}** — {name}\n"
                f"   💰 ₹{price:.0f}{disc}  |  📏 {sizes}"
            )
        else:
            name = p.get("title") or p.get("name", "")
            price = p.get("price", 0)
            disc = f"  🏷️ {p['discount_pct']:.0f}% off" if p.get("discount_pct", 0) > 0 else ""
            stars = f"  ⭐ {p['rating']}" if p.get("rating") else ""
            # Convert CAD to INR if source is amazon and price looks like CAD
            display_price = f"₹{price * 65:.0f}" if price < 500 else f"₹{price:.0f}"
            lines.append(
                f"**{i}. {name[:65]}**\n"
                f"   💰 {display_price}{disc}{stars}"
            )
    return "\n\n".join(lines)


def _llm(prompt, history=None):
    """LLM fallback — only for truly open-ended questions."""
    try:
        msgs = [{"role": "system", "content":
                 "You are ShopBot, a clothing store assistant. "
                 "Answer in 2-3 sentences max. Be direct."}]
        if history:
            msgs += history[-4:]
        msgs.append({"role": "user", "content": prompt})
        r = ollama_client.chat(model=MODEL, messages=msgs,
                               options={"num_predict": 150, "temperature": 0.2})
        return r["message"]["content"].strip()
    except Exception as e:
        return f"Sorry, I'm having trouble right now. ({str(e)[:50]})"


# ── Main handler ──────────────────────────────────────────────────────────────

def handle_message(session_id: str, user_message: str) -> str:
    save_message(session_id, "user", user_message)
    intent = classify_intent(user_message)

    # ── Instant responses — no embedder, no LLM ──────────────────────────────
    if intent == "greeting":
        return _save(session_id, WELCOME)

    if intent == "farewell":
        return _save(session_id, FAREWELL)

    if intent == "help":
        return _save(session_id, HELP)

    if intent == "size_help":
        return _save(session_id, SIZE_GUIDE)

    if intent == "return_refund":
        order_id = extract_order_id(user_message)
        if order_id:
            order = get_order(order_id)
            if order:
                reply = f"For order **{order_id}** ({order['product']}, status: *{order['status']}*):\n\n{RETURN_POLICY}"
                return _save(session_id, reply)
        return _save(session_id, RETURN_POLICY)

    if intent in ("track_order", "order_lookup"):
        order_id = extract_order_id(user_message)
        if order_id:
            order = get_order(order_id)
            reply = f"📦 **Order found:**\n\n{format_order(order)}" if order else \
                    f"No order found for **{order_id}**. Please check the ID."
            return _save(session_id, reply)

        cid = extract_customer_id(user_message)
        if cid:
            orders = get_customer_orders(cid)
            if orders:
                body = "\n\n---\n".join(format_order(o) for o in orders[:3])
                reply = f"Found **{len(orders)}** order(s) for customer `{cid}`:\n\n{body}"
            else:
                reply = f"No orders found for customer ID `{cid}`."
            return _save(session_id, reply)

        return _save(session_id, ORDER_ASK)

    # ── Product search — uses embedder (cached after first call) ──────────────
    if intent in ("product_search", "price_check"):
        min_p, max_p = extract_price_filter(user_message)
        gender       = extract_gender(user_message)
        min_disc     = extract_discount_filter(user_message)

        raw = retrieve(user_message, top_k=20)
        filtered = _filter(raw, min_p, max_p, gender, min_disc)
        results = filtered[:5] if filtered else raw[:5]

        if not results:
            return _save(session_id, NO_RESULTS)

        tags = []
        if gender:     tags.append(gender)
        if max_p:      tags.append(f"under ₹{max_p:.0f}")
        if min_disc:   tags.append(f"{min_disc:.0f}%+ off")

        header = "Here are the best matches"
        if tags:
            header += f" ({', '.join(tags)})"
        header += ":\n\n"

        reply = header + _fmt_products(results)
        reply += "\n\n_Want more details or different filters? Just ask!_\n[🛍️ Browse all products](products.html)"
        return _save(session_id, reply)

    # ── General fallback — LLM with RAG context ───────────────────────────────
    raw = retrieve(user_message, top_k=5)
    ctx = _fmt_products(raw) if raw else "No specific products found."
    history = get_history(session_id, limit=6)
    prompt = (
        f"Customer: {user_message}\n\n"
        f"Relevant products:\n{ctx}\n\n"
        "Answer directly. Mention 1-2 products with price if relevant."
    )
    return _save(session_id, _llm(prompt, history))


def _save(session_id: str, reply: str) -> str:
    save_message(session_id, "assistant", reply)
    return reply
