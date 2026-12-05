# Observability, LWW & MCP Specification (Milestone 4)

## Requirement: Metrics, Trace Logging & Alerting
The Coordinator and all Shard replicas SHALL expose `/metrics` in Prometheus format and emit JSON logs containing a propagated `X-Trace-ID`.
- **Scenario: Critical Node Failure Alert**
  - WHEN any shard replica becomes unreachable (`up == 0`) for 10 seconds
  - THEN Prometheus SHALL transition the `KVNodeDown` alert to `FIRING`.

## Requirement: Last-Write-Wins (LWW) Conflict Resolution
Every mutation SHALL carry a UTC microsecond timestamp (`timestamp_us`).
- **Scenario: Concurrent or Out-of-Order Updates**
  - WHEN two writes target the same key with different `timestamp_us` values
  - THEN storage nodes and quorum reads SHALL converge on the record with the higher `timestamp_us` (breaking ties by higher `offset`).

## Requirement: Authorized MCP Tool Interface
The MCP server SHALL expose `kv_exists`, `kv_create`, `kv_read`, and `kv_delete`.
- **Scenario: Unauthorized Table Access**
  - WHEN an AI agent invokes an MCP tool targeting a table outside `ALLOWED_TABLES` or with an invalid `api_key`
  - THEN the server SHALL reject the call with `PermissionError` without contacting the storage layer.
