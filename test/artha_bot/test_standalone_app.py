from __future__ import annotations

import sys

from artha_bot.core.boundaries import ArthaHistorifyStore, ArthaTokenStore, LiveExecutionGate
from artha_bot.web.app import create_app


def test_app_import_does_not_import_removed_openalgo_modules() -> None:
    create_app()
    removed = ["restx_api", "websocket_proxy", "mcp", "services.telegram_bot_service"]
    assert all(name not in sys.modules for name in removed)


def test_smoke_routes(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ARTHA_BASE_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ARTHA_TOKEN_STORE", str(tmp_path / "data" / "secrets" / "tokens.json"))
    app = create_app()
    client = app.test_client()

    assert client.get("/auth/csrf-token").status_code == 200
    assert client.get("/api/artha/mission-control").status_code == 200
    assert client.get("/api/artha/control").status_code == 200
    assert client.get("/api/helper/cron-status").status_code == 200
    assert client.get("/api/helper/volatile/status").status_code == 200


def test_live_execution_is_blocked() -> None:
    result = LiveExecutionGate().place_order({"symbol": "INFY", "action": "BUY"})
    assert result.status == "rejected"
    assert result.broker_routed is False
    assert result.raw_response["blocked"] is True


def test_token_store_redacts_secret(tmp_path) -> None:
    store = ArthaTokenStore(tmp_path / "tokens.json")
    status = store.store_zerodha_token("sentri", "super-secret-token", api_key="kite-key")
    assert status["connected"] is True
    assert status["access_token"] is None
    assert status["redacted"] is True
    assert "super-secret-token" not in str(status)


def test_sqlite_handle_closes_cleanly(tmp_path) -> None:
    result = ArthaHistorifyStore(tmp_path).close_audit()
    assert result["status"] == "closed"
    assert (tmp_path / "fd_audit.sqlite").exists()

