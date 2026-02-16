"""
Entry point — Starts the FastAPI server with Uvicorn.
"""

import uvicorn
from backend.config import API_HOST, API_PORT


def main():
    """Run the AI Agent server."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║        🤖 Autonomous AI PC Control Agent v1.0.0             ║
    ║        ────────────────────────────────────────              ║
    ║        Backend:  FastAPI + LangGraph                        ║
    ║        Model:    Ollama / llama3:8b (Q4)                    ║
    ║        Safety:   3-Layer Validation                         ║
    ║                                                             ║
    ║        API:      http://localhost:8000                       ║
    ║        Docs:     http://localhost:8000/docs                  ║
    ║        Frontend: http://localhost:5173                       ║
    ╚══════════════════════════════════════════════════════════════╝
    """)

    uvicorn.run(
        "backend.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
