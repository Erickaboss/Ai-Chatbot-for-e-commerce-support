"""Start the FastAPI backend server."""
import sys
import os
# Ensure workspace root is on path so 'chatbot' package is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "chatbot.backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )
