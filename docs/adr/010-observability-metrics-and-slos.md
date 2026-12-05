# ADR-010: Observability Metrics Collection and SLO Values

1. **Context:** We need visibility into request latency, throughput, error rates, replication lag, and shard key distribution across a 7-node distributed cluster, along with actionable Service Level Objectives (SLOs).

2. **Decision:**
   - **Metrics:** Instrument all services with Prometheus client libraries exposing `/metrics` (RED metrics: `kv_http_requests_total`, `kv_http_request_duration_seconds` histograms for p50/p95/p99, plus `kv_replication_lag_offsets` and `kv_shard_keys_total`) alongside JSON structured logs correlated via `X-Trace-ID`.
   - **SLOs:**
     - Availability: **99.5%** successful non-5xx responses.
     - Read Latency: **p99 < 50 ms**; Write Latency: **p99 < 100 ms** (anchored to the Milestone 3 replicated Workload A p99 baseline of 78.90 ms).
     - Replication Lag: **< 2 offsets** under steady load.

3. **Rejected Alternatives:**
   - *CloudWatch Logs/Metrics only:* Higher sandbox cost for custom high-resolution metrics and slower local iteration during Docker Compose testing.
   - *Collecting per-key cardinality labels in Prometheus:* Rejected because unbounded key labels cause metric cardinality explosion and OOM crashes.

4. **Consequences:** Zero-cost local and cloud telemetry with sub-15-second node-down and latency alerting, while keeping metric cardinality strictly bounded by `(service, endpoint, shard_id)`.
