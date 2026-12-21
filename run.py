"""Convenient launcher for AI Explore Hub."""

import uvicorn

if __name__ == "__main__":
    print("\n=== AI Explore Hub ===")
    print("User Explorer Portal : http://127.0.0.1:8000")
    print("Admin Caller Console : http://127.0.0.1:8000/admin")
    print("Default Admin Login  : admin@aiexplore.hub / admin123\n")
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
