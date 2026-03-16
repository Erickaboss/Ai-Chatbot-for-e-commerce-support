"""Run this once to build the FAISS product index before starting the server."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chatbot.backend.rag import build_index

if __name__ == "__main__":
    build_index()
    print("Done. You can now start the server.")
