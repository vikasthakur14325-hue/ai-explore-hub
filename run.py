"""Launcher for AI Explore Hub (works locally, in Codespaces, and on cloud hosts)."""

import os
import uvicorn

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0" if "PORT" in os.environ or os.environ.get("CODESPACES") else "127.0.0.1")
    reload_enabled = os.environ.get("RELOAD", "1" if host == "127.0.0.1" else "0") == "1"

    print("\n=== AI Explore Hub ===")
    print(f"User Explorer Portal : http://{host}:{port}")
    print(f"Admin Caller Console : http://{host}:{port}/admin")
    print("Admin Setup/Login    : Use your own email & password at /admin\n")

    uvicorn.run("backend.main:app", host=host, port=port, reload=reload_enabled)
