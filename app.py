"""Root-level launcher for FTBS.

Supports:
  - `python app.py` from the project root
  - `gunicorn app:app` for production deployment
"""

from backend.app import app

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=app.config["PORT"], debug=app.config["DEBUG"])
