# Standalone Extraction Notes

Artha Bot is now structured as a standalone v1 application with two screens:

- `/artha`
- `/helper`

The extraction intentionally does not include OpenAlgo's RESTX API, broker plugin loader, Telegram/WhatsApp services, MCP transports, Flow builder, Python strategy host, options tools, sandbox UI, analyzer UI, external webhook platforms, examples, collections, or install/upgrade scripts.

## V1 Boundaries

- Zerodha is the only broker target.
- Broker data boundaries exist for auth, quotes, history, and live ticks.
- Live broker order placement is blocked by `LiveExecutionGate`.
- Runtime data, model packages, logs, secrets, and DuckDB files stay outside Git.

## Runtime Migration

Copy runtime state manually only when needed:

```bash
rsync -a --exclude='secrets/' /path/to/openalgo/data/artha_bot_1m/ ./data/artha_bot_1m/
rsync -a /path/to/openalgo/db/historify_*.duckdb ./db/
```

Do not copy or commit broker tokens, request tokens, API secrets, `.env`, log files, or model packages.

