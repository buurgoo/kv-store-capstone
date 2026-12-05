# Change Proposal: Milestone 4 — Observability, Conflict Resolution & MCP Server

## Why
To operate the replicated key-value store reliably in production and expose data safely to AI agents, we need end-to-end telemetry (metrics, trace IDs, alerting), deterministic eventual-consistency conflict resolution, and an authorized Model Context Protocol (MCP) interface.

## What Changes
- **Observability Stack (`src/common/observability.py`, `monitoring/`):** Instrument Coordinator and Shard replicas with Prometheus `/metrics` endpoints, structured JSON logs with `X-Trace-ID` propagation, Grafana dashboards, and Prometheus alert rules.
- **Conflict Resolution (`src/shard/app.py`, `src/coordinator/app.py`):** Add UTC microsecond timestamps (`timestamp_us`) to every record and implement Last-Write-Wins (LWW) resolution on replicas and quorum reads.
- **MCP Server (`src/mcp_server/server.py`):** Expose `kv_exists`, `kv_create`, `kv_read`, and `kv_delete` tools over MCP with API key authorization and table-level allowlisting.

## Out of Scope
- Automated incident remediation and metric-driven autoscaling (deferred to Milestone 5).
