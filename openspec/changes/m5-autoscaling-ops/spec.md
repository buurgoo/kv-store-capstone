# Specification: Milestone 5

- **Endpoints:**
  - `GET /version`: Returns service name, semantic version, node/shard role, and quorum parameters.
  - `GET /internal/keys` (Shard): Returns active non-deleted keys with `version` and `timestamp_us`.
  - `POST /cluster/rebalance` & `GET /cluster/rebalance/status` (Coordinator): Triggers and tracks asynchronous key migration to new ring owners.
- **Autoscaling Policy:** Scale out from 2 to 3 shards when Coordinator `p99 > 50 ms` for `30s` with a `120s` cooldown, capped at 3 shards (9 EC2 nodes) to respect AWS Academy limits.
- **Ops Agent Guardrails:** Read-only Prometheus/Coordinator inspection by default; topology changes require explicit `--approve` confirmation.