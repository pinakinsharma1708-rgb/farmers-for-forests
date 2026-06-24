"""
Flask application entrypoint for Farmers For Forests document verification.
Run with: python app.py   (dev)   or via gunicorn in production (see Dockerfile).
"""
from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from utils.logger import get_logger
from routes.upload import upload_bp
from routes.verify import verify_bp
from routes.report import report_bp

log = get_logger(__name__)


def create_app():
    Config.ensure_dirs()

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    CORS(app, resources={r"/api/*": {"origins": ["http://localhost:3000", "http://127.0.0.1:3000"]}})

    app.register_blueprint(upload_bp)
    app.register_blueprint(verify_bp)
    app.register_blueprint(report_bp)

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({
            "status": "ok",
            "claude_api": bool(Config.ANTHROPIC_API_KEY),
        })

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found", "detail": str(e)}), 404

    @app.errorhandler(413)
    def too_large(e):
        return jsonify({
            "error": "File too large",
            "detail": f"Max upload size is {Config.MAX_CONTENT_LENGTH // (1024 * 1024)}MB.",
        }), 413

    @app.errorhandler(500)
    def server_error(e):
        log.error(f"Internal server error: {e}")
        return jsonify({"error": "Internal server error", "detail": str(e)}), 500

    return app


app = create_app()

if __name__ == "__main__":
    if not Config.ANTHROPIC_API_KEY:
        log.warning(
            "ANTHROPIC_API_KEY is not set! Extraction/classification calls will fail. "
            "Copy .env.example to .env and add your key."
        )
    app.run(host="0.0.0.0", port=5000, debug=Config.FLASK_DEBUG)
