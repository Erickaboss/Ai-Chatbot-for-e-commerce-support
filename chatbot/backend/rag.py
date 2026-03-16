"""RAG pipeline: build FAISS index from product CSVs, retrieve relevant products."""
import os
import json
import faiss
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from .embeddings import embed, get_embedder, embed_query

load_dotenv()

FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "chatbot/data/faiss_index")
AMZ_CSV = os.getenv("AMZ_CSV", "amz_ca_preprocessed.csv")
FASHION_CSV = os.getenv("FASHION_CSV", "fashion_preprocessed.csv")

_index = None
_docs: list[dict] = []

def _build_fashion_docs(path: str) -> list[dict]:
    df = pd.read_csv(path)
    docs = []
    for _, row in df.iterrows():
        text = (
            f"{row.get('brand','')} {row.get('description','')} "
            f"Category: {row.get('category','')} Gender: {row.get('category_gender','')} "
            f"Sizes: {row.get('sizes','')} Price: {row.get('sell_price','')} "
            f"Discount: {row.get('discount_pct','')}%"
        )
        docs.append({
            "source": "fashion",
            "text": text,
            "brand": str(row.get("brand", "")),
            "description": str(row.get("description", "")),
            "category": str(row.get("category", "")),
            "gender": str(row.get("category_gender", "")),
            "sizes": str(row.get("sizes", "")),
            "price": float(row.get("sell_price", 0) or 0),
            "mrp": float(row.get("mrp", 0) or 0),
            "discount_pct": float(row.get("discount_pct", 0) or 0),
        })
    return docs

def _build_amz_docs(path: str, max_rows: int = 50000) -> list[dict]:
    df = pd.read_csv(path, nrows=max_rows)
    # Filter clothing-related categories
    clothing_keywords = ["clothing", "fashion", "apparel", "shoes", "accessories",
                         "women", "men", "kids", "sports", "outdoor", "luggage"]
    mask = df["category"].str.lower().str.contains("|".join(clothing_keywords), na=False)
    df = df[mask].head(10000)  # cap at 10k for performance
    docs = []
    for _, row in df.iterrows():
        price = row.get("price_cad", "") or ""
        text = (
            f"{row.get('title','')} Category: {row.get('category','')} "
            f"Price: CAD {price} Rating: {row.get('rating','')} "
            f"Reviews: {row.get('review_count','')} Discount: {row.get('discount_pct','')}%"
        )
        docs.append({
            "source": "amazon",
            "text": text,
            "title": str(row.get("title", "")),
            "category": str(row.get("category", "")),
            "price": float(price) if price else 0.0,
            "rating": float(row.get("rating", 0) or 0),
            "review_count": int(row.get("review_count", 0) or 0),
            "is_best_seller": str(row.get("is_best_seller", "")),
            "discount_pct": float(row.get("discount_pct", 0) or 0),
        })
    return docs

def build_index():
    """Build and persist FAISS index from product datasets."""
    global _index, _docs
    os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
    print("Loading product data...")
    _docs = []
    if os.path.exists(FASHION_CSV):
        _docs += _build_fashion_docs(FASHION_CSV)
        print(f"  Fashion: {sum(1 for d in _docs if d['source']=='fashion')} products")
    if os.path.exists(AMZ_CSV):
        amz = _build_amz_docs(AMZ_CSV)
        _docs += amz
        print(f"  Amazon: {len(amz)} products")

    print(f"Embedding {len(_docs)} products (this may take a few minutes on CPU)...")
    texts = [d["text"] for d in _docs]
    # Use sentence-transformers encode directly for progress bar
    embedder = get_embedder()
    matrix = embedder.encode(
        texts,
        batch_size=256,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    all_vecs = matrix.tolist()

    matrix_np = np.array(all_vecs, dtype="float32")
    dim = matrix_np.shape[1]
    _index = faiss.IndexFlatIP(dim)  # Inner product (cosine after normalize)
    faiss.normalize_L2(matrix_np)
    _index.add(matrix_np)

    faiss.write_index(_index, os.path.join(FAISS_INDEX_PATH, "products.index"))
    with open(os.path.join(FAISS_INDEX_PATH, "docs.json"), "w", encoding="utf-8") as f:
        json.dump(_docs, f, ensure_ascii=False)
    print(f"Index built: {_index.ntotal} vectors saved.")

def load_index():
    global _index, _docs
    idx_file = os.path.join(FAISS_INDEX_PATH, "products.index")
    docs_file = os.path.join(FAISS_INDEX_PATH, "docs.json")
    if not os.path.exists(idx_file):
        print("FAISS index not found, building...")
        build_index()
        return
    _index = faiss.read_index(idx_file)
    with open(docs_file, "r", encoding="utf-8") as f:
        _docs = json.load(f)
    print(f"FAISS index loaded: {_index.ntotal} vectors, {len(_docs)} docs")

def retrieve(query: str, top_k: int = 5) -> list[dict]:
    global _index, _docs
    if _index is None:
        load_index()
    vec = embed_query(query)  # cached — same query = instant
    scores, indices = _index.search(vec, top_k)
    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < len(_docs):
            doc = dict(_docs[idx])
            doc["score"] = float(score)
            results.append(doc)
    return results
