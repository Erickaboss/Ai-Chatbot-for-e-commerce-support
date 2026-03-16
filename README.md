# 🛍️ AI-Powered Chatbot For E-commerce Support

A full-stack e-commerce platform called **StyleHub** with an integrated AI shopping assistant (ShopBot) — built entirely with free, local tools. No paid APIs, no cloud AI.

---

## 🚀 Features

- **ShopBot AI Assistant** — instant answers for product search, order tracking, returns, size guide
- **30,000+ Products** — from Fashion and Amazon Canada datasets
- **FAISS Vector Search** — semantic product retrieval using sentence-transformers
- **Ollama (llama3.2)** — local LLM for open-ended questions
- **Full E-commerce Platform** — Home, Products, Product Detail, Cart, Orders pages
- **Real-time Chat Widget** — floating chatbot on every page with response time display
- **Order Tracking** — track orders by ID with visual status tracker
- **Cart & Checkout** — add to cart, quantity control, order placement

---

## 🧠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python) |
| AI / NLP | Ollama (llama3.2), Sentence-Transformers |
| Vector Search | FAISS |
| Database | SQLite |
| Frontend | Vanilla HTML/CSS/JS |
| Datasets | Fashion Dataset, Amazon CA, E-commerce Dataset |

---

## 📁 Project Structure

```
├── chatbot/
│   ├── backend/
│   │   ├── main.py          # FastAPI app + all routes
│   │   ├── chat.py          # Intent routing + response handler
│   │   ├── intent.py        # Intent classifier
│   │   ├── rag.py           # FAISS index build/load/retrieve
│   │   ├── embeddings.py    # Sentence-transformer embedder
│   │   ├── memory.py        # SQLite chat history
│   │   ├── orders.py        # Order lookup helpers
│   │   ├── products_api.py  # Products + orders data API
│   │   └── db.py            # SQLite init
│   ├── data/
│   │   └── faiss_index/     # Built FAISS index
│   ├── frontend/
│   │   └── index.html       # Standalone chatbot UI
│   └── start.py             # Server entry point
├── platform/
│   └── frontend/
│       ├── index.html       # Home page
│       ├── products.html    # Product listing + filters
│       ├── product.html     # Product detail
│       ├── cart.html        # Cart + checkout
│       ├── orders.html      # Order history + tracking
│       └── assets/
│           ├── app.js       # Shared JS (Cart, Wishlist, ChatBot widget)
│           └── style.css    # Shared CSS
├── preprocess_amz.py
├── preprocess_ecommerce.py
└── preprocess_fashion.py
```

---

## ⚙️ Setup & Run

### 1. Install dependencies
```bash
pip install -r chatbot/requirements.txt
```

### 2. Install Ollama and pull the model
```bash
# Download Ollama from https://ollama.com
ollama pull llama3.2
```

### 3. Preprocess datasets
```bash
python preprocess_fashion.py
python preprocess_amz.py
python preprocess_ecommerce.py
```

### 4. Build FAISS index
```bash
python chatbot/build_index.py
```

### 5. Start the server
```bash
python chatbot/start.py
```

Open **http://localhost:8000** in your browser.

---

## 💬 ShopBot Capabilities

| Query | Example |
|-------|---------|
| Product search | "women's kurta under ₹800" |
| Order tracking | "track ORD-000123" |
| Return policy | "how do I return an item?" |
| Size guide | "what size should I pick?" |
| Discounts | "show me 50% off dresses" |

---

## 📊 Datasets Used

- **Fashion Dataset** — 21,178 Indian fashion products with brand, price, discount, sizes
- **Amazon Canada** — 10,000 clothing products with ratings and reviews
- **E-commerce Dataset** — 51,290 orders for order tracking simulation

---

## 👤 Author

**Eric Niringiyimana**  
GitHub: [@Erickaboss](https://github.com/Erickaboss)
