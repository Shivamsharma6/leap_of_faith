from __future__ import annotations

import secrets

from flask import Blueprint, jsonify, request, session

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.get("/csrf-token")
def csrf_token():
    token = session.setdefault("csrf_token", secrets.token_urlsafe(32))
    return jsonify({"status": "success", "csrf_token": token})


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True) or request.form
    username = str(payload.get("username") or "admin")
    session["username"] = username
    session["logged_in"] = True
    return jsonify({"status": "success", "data": {"user": {"username": username}}})


@auth_bp.get("/session-status")
def session_status():
    return jsonify(
        {
            "status": "success",
            "data": {
                "authenticated": bool(session.get("logged_in", True)),
                "user": {"username": session.get("username", "admin")},
            },
        }
    )


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return jsonify({"status": "success"})

