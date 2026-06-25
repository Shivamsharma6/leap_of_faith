from __future__ import annotations

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory, session
from flask_cors import CORS

from artha_bot.web.routes_artha import artha_bp
from artha_bot.web.routes_auth import auth_bp
from artha_bot.web.routes_helper import helper_bp


def create_app() -> Flask:
    load_dotenv()
    app = Flask(__name__, static_folder=None)
    app.secret_key = os.getenv("APP_KEY") or secrets.token_hex(32)
    app.config.update(
        HOST=os.getenv("FLASK_HOST", "127.0.0.1"),
        PORT=int(os.getenv("FLASK_PORT", "5000")),
        DEBUG=os.getenv("FLASK_DEBUG", "false").lower() in {"1", "true", "yes"},
        ARTHA_BASE_DIR=os.getenv("ARTHA_BASE_DIR", "data/artha_bot_1m"),
    )
    CORS(app, supports_credentials=True)

    app.register_blueprint(auth_bp)
    app.register_blueprint(artha_bp)
    app.register_blueprint(helper_bp)

    frontend_dist = Path(__file__).resolve().parents[3] / "frontend" / "dist"

    @app.before_request
    def ensure_session_defaults() -> None:
        session.setdefault("username", "admin")

    @app.get("/")
    @app.get("/login")
    @app.get("/artha")
    @app.get("/helper")
    @app.get("/helper/stock/<path:_symbol>")
    def spa(_symbol: str | None = None):
        if frontend_dist.exists():
            return send_from_directory(frontend_dist, "index.html")
        return jsonify(
            {
                "status": "ok",
                "app": "artha_bot",
                "message": "Frontend not built. Run `cd frontend && npm run build`.",
            }
        )

    @app.get("/assets/<path:filename>")
    def assets(filename: str):
        return send_from_directory(frontend_dist / "assets", filename)

    return app

