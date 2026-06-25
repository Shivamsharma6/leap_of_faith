# Artha Bot

Standalone Artha Bot is a Zerodha-first AI trading research console extracted from OpenAlgo.

It keeps two application screens:

- `/artha` - Artha AI Console for broker status, learning state, Ask Artha, paper decisions, and live-capture readiness.
- `/helper` - Helper Console for volatile mover research and supporting diagnostics.

V1 is paper/data only. Zerodha authentication and market-data boundaries are present, but real broker order execution is blocked by `LiveExecutionGate`.

## Development

```bash
uv sync
uv run python app.py
```

Frontend:

```bash
cd frontend
npm install
npm run build
```

Tests:

```bash
PYTHONPATH=. uv run pytest test/artha_bot
```

## Runtime Data

Runtime data is intentionally ignored by Git:

- `data/`
- `db/`
- `logs/`
- `models/`
- `.env`
- `keys/`

To migrate runtime state from the old OpenAlgo checkout, copy only the required non-secret data on the target machine, for example:

```bash
rsync -a --exclude='secrets/' /path/to/openalgo/data/artha_bot_1m/ ./data/artha_bot_1m/
rsync -a /path/to/openalgo/db/historify_*.duckdb ./db/
```

Do not commit broker tokens, API keys, `.env`, DuckDB market data, logs, or model packages.

## Attribution

This repo contains Artha-specific code and concepts originally developed inside a fork of OpenAlgo by Marketcalls. OpenAlgo is licensed separately; preserve upstream notices when carrying over derived implementation details.

