# Milestone 4 — AI Architecture Design Review

**Reviewed Artifacts:** `src/common/observability.py`, `src/shard/app.py`, `src/coordinator/app.py`, `src/mcp_server/server.py`, `monitoring/alerts.yml`  
**Reviewer Model:** Gemini (Architecture Critique Session)

---

## 1. AI Critique Transcript

> **Prompt:** Review our Milestone 4 observability setup, Last-Write-Wins (LWW) conflict resolution, and MCP server implementation for operational blind spots, distributed-systems edge cases, and security vulnerabilities.
>
> **AI Reviewer Findings:**
> 1. **High-Cardinality Endpoint Labels in Prometheus Metrics:** In `src/common/observability.py`, `REQUEST_LATENCY` and `REQUEST_COUNT` record `endpoint = request.url.path` directly. Because paths contain dynamic keys (e.g., `/tables/ycsb/items/user123`), every unique key generates a new Prometheus time series, causing rapid memory growth (cardinality explosion).
> 2. **Wall-Clock Skew Vulnerability in LWW (`now_us()`):** `src/shard/app.py` generates `timestamp_us = int(time.time() * 1_000_000)` using local system clocks without Hybrid Logical Clocks (HLC). If a leader fails over to a node whose clock lags behind by even `50 ms`, subsequent writes could receive smaller `timestamp_us` values and be silently ignored by LWW.
> 3. **Client-Supplied `api_key` Parameter in MCP Tool Signatures:** In `src/mcp_server/server.py`, `api_key` is passed as a tool argument (`api_key: str = MCP_API_KEY`) rather than extracted from transport-level connection metadata/headers, meaning an LLM prompt can see or leak the secret token inside tool-call arguments and logs.

---

## 2. Student Architectural Response (Accept / Refute)

### Point 1: High-Cardinality `request.url.path` Labels in Prometheus — **ACCEPTED**
* **Decision:** Accept the critique and normalize route templates.
* **Argument:** Using raw `request.url.path` creates one time series per unique key accessed (`user0` through `user499`), which degrades Prometheus scrape performance and memory usage under YCSB load. Instead of raw paths, FastAPI's matched route template (`request.scope["route"].path`, e.g., `/tables/{table_name}/items/{key}`) should be used as the `endpoint` label so cardinality remains bounded to the number of API routes.

### Point 2: Wall-Clock Skew Risk in LWW (`timestamp_us`) — **ACCEPTED (Trade-Off Documented)**
* **Decision:** Acknowledge the limitation per **ADR-011** while noting our tie-breaker mitigation.
* **Argument:** Pure physical timestamps are vulnerable to NTP clock drift during leader failover. However, in our current single-leader-per-shard architecture, only one leader assigns timestamps per shard, and we break ties using the leader's monotonic `offset` (`(timestamp_us, version)`). For multi-leader or automated failover in production, upgrading `timestamp_us` to a **Hybrid Logical Clock (HLC)** (`max(physical_time, last_seen_hlc + 1)`) guarantees monotonicity even across clock skew.

### Point 3: Passing `api_key` as an MCP Tool Argument — **ACCEPTED (for Remote SSE/HTTP Transport)**
* **Decision:** Accept for network-exposed MCP transports; explain local `stdio` context.
* **Argument:** When running over local `stdio` (spawned as a child process by the agent host), environment variables isolate the secret, though exposing `api_key` in the JSON schema still risks leaking it into LLM conversation traces. When migrating the MCP server to SSE/Streamable HTTP for remote agents, authentication must move out of tool parameters into an HTTP `Authorization: Bearer <token>` header validated by transport middleware.