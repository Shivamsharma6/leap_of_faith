from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from artha_bot.core.broker_limits import broker_limits_for


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def default_base_dir() -> Path:
    return Path(os.getenv("ARTHA_BASE_DIR", "data/artha_bot_1m"))


def fingerprint(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


class ArthaTokenStore:
    """Small token store boundary that never exposes raw tokens in status output."""

    def __init__(self, path: str | Path | None = None) -> None:
        default_path = default_base_dir() / "secrets" / "zerodha_tokens.json"
        self.path = Path(path or os.getenv("ARTHA_TOKEN_STORE", default_path))

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"tokens": {}}
        with self.path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _write(self, payload: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
        tmp.replace(self.path)

    def store_zerodha_token(
        self,
        username: str,
        access_token: str,
        api_key: str | None = None,
    ) -> dict[str, Any]:
        payload = self._read()
        payload.setdefault("tokens", {})[username] = {
            "broker": "zerodha",
            "api_key": api_key or "",
            "access_token": access_token,
            "stored_at": utc_now(),
            "fingerprint": fingerprint(access_token),
        }
        self._write(payload)
        return self.status(username)

    def get_zerodha_token(self, username: str = "admin") -> str | None:
        item = self._read().get("tokens", {}).get(username) or {}
        return item.get("access_token") or None

    def status(self, username: str = "admin") -> dict[str, Any]:
        item = self._read().get("tokens", {}).get(username) or {}
        return {
            "broker": "zerodha",
            "username": username,
            "connected": bool(item.get("access_token")),
            "stored_at": item.get("stored_at"),
            "token_fingerprint": item.get("fingerprint"),
            "access_token": None,
            "redacted": True,
        }


class ZerodhaMarketDataGateway:
    """Zerodha market-data boundary.

    V1 reports readiness without importing OpenAlgo broker plugins. A later
    phase can wire this class to Kite Connect directly.
    """

    def __init__(self, token_store: ArthaTokenStore | None = None, username: str = "admin") -> None:
        self.token_store = token_store or ArthaTokenStore()
        self.username = username

    def status(self) -> dict[str, Any]:
        token = self.token_store.get_zerodha_token(self.username)
        return {
            "broker": "zerodha",
            "username": self.username,
            "state": "token_available" if token else "no_broker",
            "quotes_available": bool(token),
            "history_available": bool(token),
            "live_ticks_available": bool(token),
            "token_fingerprint": fingerprint(token),
        }

    def quote(self, symbols: list[str]) -> dict[str, Any]:
        return {
            "status": "error",
            "message": "Zerodha quote adapter is not configured in standalone v1",
            "symbols": symbols,
            "broker_routed": False,
        }


class ArthaHistorifyStore:
    def __init__(self, db_dir: str | Path = "db") -> None:
        self.db_dir = Path(db_dir)

    def status(self) -> dict[str, Any]:
        self.db_dir.mkdir(parents=True, exist_ok=True)
        dbs = sorted(self.db_dir.glob("historify*.duckdb"))
        return {
            "db_dir": str(self.db_dir),
            "databases": [{"path": str(path), "size_bytes": path.stat().st_size} for path in dbs],
            "count": len(dbs),
        }

    def close_audit(self) -> dict[str, Any]:
        path = self.db_dir / "fd_audit.sqlite"
        self.db_dir.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(path) as connection:
            connection.execute("CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, checked_at TEXT)")
            connection.execute("INSERT INTO audit (checked_at) VALUES (?)", (utc_now(),))
            connection.commit()
        return {"status": "closed", "path": str(path)}


@dataclass(frozen=True)
class LiveExecutionResult:
    status: str
    message: str
    broker_routed: bool
    order_id: str
    raw_response: dict[str, Any]


class LiveExecutionGate:
    def place_order(self, payload: dict[str, Any] | None = None) -> LiveExecutionResult:
        return LiveExecutionResult(
            status="rejected",
            message="Live broker order execution is blocked in standalone Artha Bot v1",
            broker_routed=False,
            order_id="live-disabled",
            raw_response={
                "blocked": True,
                "reason": "paper_data_only_v1",
                "broker_limits": broker_limits_for("zerodha"),
                "request_fingerprint": fingerprint(json.dumps(payload or {}, sort_keys=True, default=str)),
            },
        )


class ArthaPaperLedger:
    def __init__(self, base_dir: str | Path | None = None) -> None:
        self.base_dir = Path(base_dir or default_base_dir())
        self.path = self.base_dir / "paper" / "ledger.jsonl"

    def record_disabled_live_attempt(self, payload: dict[str, Any]) -> dict[str, Any]:
        result = LiveExecutionGate().place_order(payload)
        row = {
            "id": secrets.token_hex(8),
            "created_at": utc_now(),
            "kind": "live_attempt_blocked",
            "result": asdict(result),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
        return row

    def summary(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"path": str(self.path), "records": 0, "latest": None}
        latest = None
        count = 0
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                count += 1
                latest = json.loads(line)
        return {"path": str(self.path), "records": count, "latest": latest}

