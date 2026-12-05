# ADR-010: Observability Metrics, Trace Correlation, and SLO Targets

1. **Context:** In Milestone 3, enabling synchronous quorum replication ($N=3, W=2, R=2$) increased Workload A `p99` latency from `2.72 ms` to `78.90 ms`. Operating a 7-node replicated cluster requires real-time detection of node failures, replication lag, and latency regressions, alongside cross-service request tracing.

2. **Decision:**
   - Expose Prometheus `/metrics` endpoints on the Coordinator and every Shard replica tracking **RED metrics** (`kv_http_requests_total`, `kv_http_request_duration_seconds` histograms), `kv_replication_lag_offsets`, and `kv_shard_keys_total` at a `5s` scrape interval.
   - Propagate an `X-Trace-ID` HTTP header across all Coordinator-to-Shard sub-requests and emit single-line structured JSON logs.
   - Define the following Service Level Objectives (SLOs):
     - **Availability:** $\ge 99.5\%$ successful responses (`non-5xx`).
     - **Read Tail Latency (`p99`):** $< 50\text{ ms}$.
     - **Write Tail Latency (`p99`):** $< 100\text{ ms}$ (calibrated with headroom above our `78.90 ms` Milestone 3 baseline).
     - **Replication Lag:** $< 5\text{ log offsets}$ (`KVNodeDown` fires after `10s`; `HighReplicationLag` after `15s`).

3. **Rejected Alternatives:**
   - *CloudWatch Embedded Metric Format (EMF) only:* Increases AWS API costs in the learner sandbox and provides slower dashboard iteration than local/containerized Prometheus + Grafana.
   - *Full OpenTelemetry + Jaeger Collector:* Adds heavy memory overhead (`>500 MB` RAM) to `t3.micro` instances where `X-Trace-ID` JSON log correlation already links Coordinator and Shard hops cleanly.

4. **Consequences:** Immediate Prometheus alerting and Grafana visualization are available across all 7 KV nodes with minimal CPU/RAM footprint, though developers must query container logs by `trace_id` rather than viewing a visual span waterfall.