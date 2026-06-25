from __future__ import annotations

from datetime import UTC, datetime

from flask import Blueprint, jsonify, request

helper_bp = Blueprint("helper", __name__, url_prefix="/api/helper")


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _movers() -> list[dict[str, object]]:
    return [
        {"symbol": "NIFTY", "exchange": "NSE_INDEX", "change_pct": 0.0, "source": "sample"},
        {"symbol": "BANKNIFTY", "exchange": "NSE_INDEX", "change_pct": 0.0, "source": "sample"},
    ]


@helper_bp.get("/cron-status")
def cron_status():
    return jsonify(
        {
            "status": "success",
            "data": {"enabled": False, "standalone": True, "jobs": [], "checked_at": _now()},
        }
    )


@helper_bp.get("/top-movers")
def top_movers():
    return jsonify({"status": "success", "data": {"movers": _movers(), "count": len(_movers())}})


@helper_bp.get("/movers/live")
def movers_live():
    return jsonify({"status": "success", "data": {"movers": _movers(), "paper_only": True}})


@helper_bp.get("/source-health")
def source_health():
    return jsonify(
        {
            "status": "success",
            "data": {
                "sources": [
                    {
                        "name": "zerodha",
                        "status": "not_connected",
                        "decision_authority": "market_data_only",
                    }
                ]
            },
        }
    )


@helper_bp.get("/pipeline-health")
def pipeline_health():
    return jsonify(
        {
            "status": "success",
            "data": {
                "overall": "degraded",
                "checks": [
                    {"name": "live_execution", "status": "blocked", "detail": "paper/data only v1"},
                    {"name": "runtime_data", "status": "ready", "detail": "local ignored folders exist"},
                ],
            },
        }
    )


@helper_bp.get("/volatile/status")
def volatile_status():
    return jsonify({"status": "success", "data": {"running": False, "paper_only": True}})


@helper_bp.get("/volatile/movers")
@helper_bp.get("/volatile/master-list")
def volatile_movers():
    return jsonify({"status": "success", "data": {"items": _movers(), "count": len(_movers())}})


@helper_bp.post("/volatile/master-list")
def add_master_list():
    payload = request.get_json(silent=True) or {}
    return jsonify({"status": "success", "data": {"accepted": True, "item": payload}})


@helper_bp.get("/volatile/backfill-jobs")
@helper_bp.get("/volatile/ai-reviews")
@helper_bp.get("/volatile/paper-trades")
@helper_bp.get("/volatile/outcomes")
@helper_bp.get("/volatile/performance")
@helper_bp.get("/volatile/catalyst-events")
@helper_bp.get("/volatile/live-1s")
def empty_collection():
    return jsonify({"status": "success", "data": {"items": [], "count": 0}})


@helper_bp.post("/volatile/scan/run-once")
@helper_bp.post("/volatile/fast-discovery/run-once")
@helper_bp.post("/volatile/catalyst/run-once")
@helper_bp.post("/volatile/auto-paper/run-once")
@helper_bp.post("/volatile/performance/run-once")
def run_once():
    return jsonify(
        {
            "status": "success",
            "data": {
                "started": False,
                "completed": True,
                "paper_only": True,
                "message": "Standalone helper v1 returned a dry-run result.",
            },
        }
    )


@helper_bp.post("/volatile/capture/start")
@helper_bp.post("/volatile/scanner/start")
def start_loop():
    return jsonify({"status": "success", "data": {"running": False, "paper_only": True}})


@helper_bp.post("/volatile/capture/stop")
@helper_bp.post("/volatile/scanner/stop")
def stop_loop():
    return jsonify({"status": "success", "data": {"running": False}})


@helper_bp.get("/ai-decisions/<symbol>")
def ai_decisions(symbol: str):
    return jsonify(
        {
            "status": "success",
            "data": {
                "symbol": symbol.upper(),
                "decisions": [],
                "message": "No standalone decisions recorded yet.",
            },
        }
    )

