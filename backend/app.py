"""Flask application factory, frontend static/page serving, and API wiring."""
import os
import logging
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from backend.config import Config
from backend.db import init_db
from backend.routes.admin_routes import admin_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.booking_routes import booking_bp
from backend.routes.payment_routes import payment_bp
from backend.routes.review_routes import review_bp
from backend.routes.trainer_routes import trainer_bp
from backend.routes.user_routes import user_bp


def create_app(test_config: dict = None) -> Flask:
    """Create and configure the FTBS Flask application."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    flask_app = Flask(__name__, static_folder=None)
    flask_app.config.from_object(Config)

    if test_config:
        flask_app.config.update(test_config)
    upload_folder = flask_app.config["UPLOAD_FOLDER"]

    if os.environ.get("VERCEL"):
        upload_folder = "/tmp/ftbs_uploads"

    flask_app.config["UPLOAD_FOLDER"] = upload_folder
    Path(upload_folder).mkdir(parents=True, exist_ok=True)

    with flask_app.app_context():
        init_db(auto_seed=flask_app.config.get("AUTO_SEED", True))

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(user_bp)
    flask_app.register_blueprint(trainer_bp)
    flask_app.register_blueprint(booking_bp)
    flask_app.register_blueprint(payment_bp)
    flask_app.register_blueprint(review_bp)
    flask_app.register_blueprint(admin_bp)

    frontend_dir = Path(flask_app.config["FRONTEND_DIR"])

    @flask_app.get("/health")
    def health_check():
        return jsonify(
            {
                "success": True,
                "status": "ok",
                "db_engine": flask_app.config.get("DB_ENGINE", "sqlite"),
            }
        )

    @flask_app.get("/uploads/<path:filename>")
    def serve_upload(filename: str):
        return send_from_directory(flask_app.config["UPLOAD_FOLDER"], filename)

    @flask_app.get("/")
    def serve_index():
        return send_from_directory(frontend_dir, "index.html")

    @flask_app.get("/pages/<path:filename>")
    def serve_pages(filename: str):
        return send_from_directory(frontend_dir / "pages", filename)

    @flask_app.get("/css/<path:filename>")
    def serve_css(filename: str):
        return send_from_directory(frontend_dir / "css", filename)

    @flask_app.get("/js/<path:filename>")
    def serve_js(filename: str):
        return send_from_directory(frontend_dir / "js", filename)

    @flask_app.get("/assets/<path:filename>")
    def serve_assets(filename: str):
        return send_from_directory(frontend_dir / "assets", filename)

    @flask_app.errorhandler(413)
    def handle_too_large(_err):
        return jsonify({"success": False, "message": "Uploaded file exceeds maximum allowed size (5 MB)."}), 413

    @flask_app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": err.description}), err.code
        return err

    @flask_app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        flask_app.logger.exception("Unhandled exception: %s", err)
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": "An internal server error occurred."}), 500
        return jsonify({"success": False, "message": "Internal server error."}), 500

    return flask_app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=app.config["PORT"], debug=app.config["DEBUG"])
