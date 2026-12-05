# Milestone 5: Autoscaling, Live Key Rebalancing & Final YCSB Benchmark Report

## 1. Scale-Out & Background Key Migration Results
- **Initial State (2 Shards):** `500` keys distributed across `shard-1` (`286` keys) and `shard-2` (`214` keys).
- **Scale-Out Action:** Provisioned `shard-3` (`shard-3-leader`, `shard-3-follower-1`, `shard-3-follower-2`) via `docker compose --profile scale-out up -d` and triggered `POST /cluster/rebalance`.
- **Migration Outcome:** Completed at `2026-12-05T13:44:53Z` with **`188` keys migrated** (`37.6%` of dataset, matching consistent hashing's theoretical ~33.3% redistribution) and zero failed reads/writes.






## 2. End-to-End YCSB Workload A Progression (500 Records, 2,000 Ops, 50% Read / 50% Update)

| Milestone | Topology | Replication & Features | Throughput | p50 Latency | p95 Latency | p99 Latency |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Milestone 2** | 2 Shards ($N=1$) | Consistent hashing (`128` vnodes), single-node SQLite
| `446.40 ops/sec` | `2.20 ms` | `2.47 ms` | `2.72 ms` |

| **Milestone 3** | 2 Shards ($N=3$) | Quorum replication ($W=2, R=2$), append-only oplog
| `48.20 ops/sec` | `4.03 ms` | `41.75 ms` | `78.90 ms` |

| **Milestone 5** | 3 Shards ($N=3$) | Quorum ($W=2, R=2$) + LWW + Observability + MCP + Live Rebalance
| `51.41 ops/sec` | `26.99 ms` | `38.18 ms` | `46.88 ms` |






## 3. Key Takeaways
1. **Replication Cost (M2 -> M3):** Synchronous quorum writes ($W=2$) and quorum reads ($R=2$) traded raw single-node throughput (`446.40` -> `48.20 ops/sec`) for fault tolerance across node crashes.
2. **Horizontal Scaling Relief (M3 -> M5):** Adding `shard-3` and rebalancing `188` keys reduced `p99` tail latency by **40.6%** (`78.90 ms` -> `46.88 ms`), restoring compliance with our `50 ms` `p99` SLO.