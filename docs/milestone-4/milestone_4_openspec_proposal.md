# Change Proposal: Milestone 4 — Observability, LWW Conflict Resolution & MCP Server

## Why
With a 7-node replicated key-value cluster ($N=3, W=2, R=2$) active, we need deep visibility into tail latency and replication lag, deterministic conflict resolution across concurrent updates, and a safe Model Context Protocol (MCP) interface so AI agents can interact with authorized data without threatening cluster integrity.

## What Changes
- **Observability Stack (`src/common/observability.py`, `monitoring/`):**
  - Instrument Coordinator and all Shard replicas with Prometheus `/metrics` endpoints (RED metrics, `kv_replication_lag_offsets`, and `kv_shard_keys_total`).
  - Add structured JSON logging with `X-Trace-ID` header propagation across HTTP hops.
  - Deploy Prometheus (`:9090`) with alert rules (`KVNodeDown`, `HighP99Latency`, `HighReplicationLag`) and Grafana (`:3000`).
- **Conflict Resolution (`src/shard/app.py`, `src/coordinator/app.py`):**
  - Attach UTC microsecond timestamps (`timestamp_us`) to every write and resolve divergent replicas using Last-Write-Wins (LWW) with monotonic log `version` tie-breaking.
- **MCP Server (`src/mcp_server/server.py`):**
  - Expose `kv_create`, `kv_read`, `kv_exists`, and `kv_delete` tools over MCP, authenticated via `MCP_API_KEY` and restricted to an allowlist of sandbox tables (`agent_sandbox`, `agent_notes`).

## Out of Scope
- Automated horizontal shard scaling and background key rebalancing (deferred to Milestone 5).
- Full distributed tracing storage/UI (e.g., Jaeger/Tempo) beyond structured log `X-Trace-ID` correlation.