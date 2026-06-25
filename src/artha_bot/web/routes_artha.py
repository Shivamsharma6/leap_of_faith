from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from flask import Blueprint, current_app, jsonify, request, session

from artha_bot import __version__
from artha_bot.core.boundaries import (
    ArthaHistorifyStore,
    ArthaPaperLedger,
    ArthaTokenStore,
    LiveExecutionGate,
    ZerodhaMarketDataGateway,
    default_base_dir,
    utc_now,
)
from artha_bot.core.broker_limits import broker_limits_for

artha_bp = Blueprint("artha", __name__, url_prefix="/api/artha")


def _username() -> str:
    return str(session.get("username") or "admin")


def _base_dir() -> Path:
    return Path(current_app.config.get("ARTHA_BASE_DIR") or default_base_dir())


def _notifications() -> dict[str, Any]:
    items = []
    token_status = ArthaTokenStore().status(_username())
    if not token_status["connected"]:
        items.append(
            {
                "id": "artha.zerodha_token_missing",
                "severity": "warning",
                "title": "Zerodha token not connected",
                "message": "Market data calls remain unavailable until a token is stored.",
                "created_at": utc_now(),
                "resolved": False,
            }
        )
    return {"items": items, "active": [item for item in items if not item["resolved"]], "count": len(items)}


def _control_payload() -> dict[str, Any]:
    username = _username()
    token_store = ArthaTokenStore()
    market = ZerodhaMarketDataGateway(token_store, username=username)
    historify = ArthaHistorifyStore()
    paper = ArthaPaperLedger(_base_dir())
    broker_status = market.status()
    readiness = [
        {
            "id": "zerodha_token",
            "label": "Zerodha market-data token",
            "status": "ready" if broker_status["state"] == "token_available" else "blocked",
            "detail": "Token is stored" if broker_status["state"] == "token_available" else "Token is missing",
        },
        {
            "id": "live_execution",
            "label": "Live broker orders",
            "status": "blocked",
            "detail": "Standalone Artha Bot v1 is paper/data only",
        },
    ]
    return {
        "status": "success",
        "version": __version__,
        "base_dir": str(_base_dir()),
        "frontend_build": {"standalone": True},
        "collections": [],
        "models": [],
        "readiness": readiness,
        "agent_config": {
            "broker": "zerodha",
            "mode": "paper",
            "live_enabled": False,
            "features": {"news_sentiment": False},
        },
        "agent_runtime": {"status": "idle", "paper_only": True, "broker_routed": False},
        "infrastructure_runtime": {"status": "online", "standalone": True},
        "paper_loop": {"running": False, "paper_only": True},
        "dual_ledger": paper.summary(),
        "tick_recorder": {
            "running": False,
            "broker": "zerodha",
            "readiness": broker_status,
            "archive": {"days": [], "count": 0},
        },
        "daily_movers": {"status": "idle", "latest_candidates": [], "paper_only": True},
        "broker_limits": broker_limits_for("zerodha"),
        "operations": {
            "broker": broker_status,
            "historify": historify.status(),
            "live_execution": {"enabled": False, "broker_routed": False},
        },
        "factors": {"status": "disabled", "decision_authority": "none"},
        "intelligence": {"status": "online", "default_provider": "local_mock", "latest_runs": []},
        "notifications": _notifications(),
        "memory": {"events": 0, "path": str(_base_dir() / "memory")},
        "token_store": token_store.status(username),
    }


@artha_bp.get("/mission-control")
def mission_control():
    return jsonify({"status": "success", "data": _control_payload()})


@artha_bp.get("/control")
def control():
    return jsonify({"status": "success", "data": _control_payload()})


@artha_bp.get("/operations")
def operations():
    return jsonify({"status": "success", "data": _control_payload()["operations"]})


@artha_bp.get("/broker-limits")
def broker_limits():
    return jsonify({"status": "success", "data": broker_limits_for("zerodha")})


@artha_bp.get("/notifications")
def notifications():
    return jsonify({"status": "success", "data": _notifications()})


@artha_bp.post("/notifications/<notification_id>/ack")
def acknowledge_notification(notification_id: str):
    return jsonify({"status": "success", "data": {"id": notification_id, "acknowledged": True}})


@artha_bp.get("/intelligence/status")
def intelligence_status():
    return jsonify({"status": "success", "data": _control_payload()["intelligence"]})


@artha_bp.post("/intelligence/ask")
def intelligence_ask():
    payload = request.get_json(silent=True) or {}
    prompt = str(payload.get("prompt") or payload.get("message") or "").strip()
    return jsonify(
        {
            "status": "success",
            "data": {
                "task": payload.get("task") or "operations",
                "provider": "local_mock",
                "model": "artha-standalone-v1",
                "response": (
                    "Artha standalone v1 can inspect local status, broker readiness, "
                    "paper decisions, and helper research. Live broker order execution is blocked."
                ),
                "prompt_received": bool(prompt),
                "broker_limits": broker_limits_for("zerodha"),
                "created_at": utc_now(),
            },
        }
    )


@artha_bp.post("/zerodha/token")
def store_zerodha_token():
    payload = request.get_json(silent=True) or {}
    token = str(payload.get("access_token") or payload.get("request_token") or "").strip()
    if not token:
        return jsonify({"status": "error", "message": "access_token or request_token is required"}), 400
    status = ArthaTokenStore().store_zerodha_token(
        _username(),
        token,
        api_key=str(payload.get("api_key") or ""),
    )
    return jsonify({"status": "success", "data": status})


@artha_bp.get("/daily")
def daily():
    return jsonify(
        {
            "status": "success",
            "data": {
                "date": request.args.get("date"),
                "paper": {"trades": [], "positions": [], "orders": []},
                "live": {"trades": [], "positions": [], "orders": [], "broker_routed": False},
                "summary": {"paper_only": True},
                "operations": _control_payload()["operations"],
            },
        }
    )


@artha_bp.get("/tick-recorder/status")
def tick_recorder_status():
    return jsonify({"status": "success", "data": _control_payload()["tick_recorder"]})


@artha_bp.get("/tick-recorder/archive")
def tick_recorder_archive():
    return jsonify({"status": "success", "data": {"days": [], "count": 0}})


@artha_bp.post("/live-order")
def live_order_blocked():
    result = LiveExecutionGate().place_order(request.get_json(silent=True) or {})
    return jsonify({"status": "success", "data": asdict(result)})


@artha_bp.post("/paper-decision")
def paper_decision():
    payload = request.get_json(silent=True) or {}
    row = ArthaPaperLedger(_base_dir()).record_disabled_live_attempt(payload)
    return jsonify({"status": "success", "data": row})


@artha_bp.post("/fd-audit")
def fd_audit():
    return jsonify({"status": "success", "data": ArthaHistorifyStore().close_audit()})

