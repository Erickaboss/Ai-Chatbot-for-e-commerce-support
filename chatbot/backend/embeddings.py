"""Singleton embedder with query-level LRU cache."""
import os
import functools
import numpy as np
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()
_model: SentenceTransformer | None = None

def get_embedder() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2"))
    return _model

@functools.lru_cache(maxsize=512)
def embed_query(text: str) -> np.ndarray:
    """Embed a single query string — cached so identical queries are instant."""
    vec = get_embedder().encode([text], normalize_embeddings=True, convert_to_numpy=True)
    return vec

def embed(texts: list[str]) -> list:
    return get_embedder().encode(texts, show_progress_bar=False).tolist()
