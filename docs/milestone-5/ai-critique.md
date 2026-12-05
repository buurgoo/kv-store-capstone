# Milestone 5: AI Design Critique — Autoscaling, Live Rebalancing & Ops Agent

## 1. Where AI Accelerated Delivery
- Generated clean scaffolding for the `/version` operational endpoints, background key migration worker (`POST /cluster/rebalance`), and Prometheus-backed `Ops Agent` (`src/ops_agent/agent.py`).
- Structured the human-in-the-loop `--approve` boundary so diagnostic queries run automatically while topology mutations require operator confirmation.

## 2. Subtle Failure Modes Caught & Fixed During Verification
1. **Unfiltered Histogram Dilution in Ops Agent:** Querying `kv_http_request_duration_seconds_bucket{service="coordinator"}` without filtering endpoints diluted `p99` latency (`1.99 ms`) because internal `POST /cluster/shards/register` heartbeats ran every 3 seconds across 10 containers. Scoping the PromQL query to `endpoint=~"/tables.*"` isolated true client latency (`49.94 ms`).
2. **Cold-Start Metric Visibility:** Newly provisioned `shard-3-leader` had no Prometheus `kv_shard_keys_total` series until its first write arrived, causing the skew detector (`len(counts) >= 3`) to skip it initially. Initializing `SHARD_KEY_COUNT.set(0)` on startup resolved blind spots for empty shards.
3. **Stale Ring State on Container Stop:** Stopping `shard-3` containers without restarting the Coordinator left `shard-3` in the Coordinator's in-memory ring, causing `RemoteProtocolError` disconnects on routed writes. Resetting via `docker compose down` (or adding heartbeat TTL eviction) prevents routing to stopped nodes.

## 3. Production Hardening Roadmap
- Add heartbeat TTL expiration (`>15s` missed heartbeats) in `ConsistentHashRing` so stopped or terminated nodes are automatically marked unhealthy and bypassed without requiring a Coordinator restart.