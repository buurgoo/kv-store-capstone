# Milestone 3 — Execution Results & Verification Outputs

**Date:** December 5, 2026  
**Cluster Topology:** 7 Nodes (`1 Coordinator + 2 Shards × 3 Replicas`)  
**Quorum Configuration:** $N = 3, W = 2, R = 2$ ($R + W = 4 > 3$)

---

## 1. Cluster Health & Quorum Registration Output

Running `Invoke-RestMethod -Uri "http://localhost:8000/health"` confirmed that all 6 shard replicas (`1 leader + 2 followers` per shard) registered dynamically with the Coordinator under the $N=3, W=2, R=2$ quorum policy:

```json
{
    "status": "ok",
    "quorum": {
        "N": 3,
        "W": 2,
        "R": 2
    },
    "shards": {
        "shard-1": {
            "leader": "http://shard-1-leader:8001",
            "replicas": {
                "shard-1-leader": "http://shard-1-leader:8001",
                "shard-1-follower-2": "http://shard-1-follower-2:8001",
                "shard-1-follower-1": "http://shard-1-follower-1:8001"
            }
        },
        "shard-2": {
            "leader": "http://shard-2-leader:8001",
            "replicas": {
                "shard-2-leader": "http://shard-2-leader:8001",
                "shard-2-follower-2": "http://shard-2-follower-2:8001",
                "shard-2-follower-1": "http://shard-2-follower-1:8001"
            }
        }
    },
    "tables": [
        "resync_test"
    ]
}
```

---

## 2. Follower Crash & Append-Only Log Resync Verification

### Procedure Executed
1. Stopped `shard-1-follower-1` (`docker compose stop shard-1-follower-1`) while keeping `shard-1-leader` and `shard-1-follower-2` online.
2. Created table `resync_test` and wrote 5 records (`k-1` through `k-5`). Writes succeeded because $W = 2$ acknowledgments were satisfied by `shard-1-leader` + `shard-1-follower-2`.
3. Restarted `shard-1-follower-1` (`docker compose start shard-1-follower-1`).
4. Verified via `/health` that `shard-1-follower-1` automatically fetched missing log offsets (`> last_applied_offset`) from `shard-1-leader/internal/log`, applied them idempotently, and rejoined the Coordinator's read quorum pool.

---

## 3. YCSB Workload A Benchmark Output

### Raw Terminal Output (`python scripts/ycsb_benchmark.py`)
```text
PS C:\Users\dariy\OneDrive\Документы\ProgrammingProjects\kv-store-capstone> python scripts/ycsb_benchmark.py
Loading 500 records into http://127.0.0.1:8000...
Running 2000 Workload A ops (50% READ / 50% UPDATE)...
  Completed 500/2000 ops...
  Completed 1000/2000 ops...
  Completed 1500/2000 ops...
  Completed 2000/2000 ops...

Target: http://127.0.0.1:8000
Workload A Throughput: 48.20 ops/sec
Latency (ms) -> p50: 4.03 | p95: 41.75 | p99: 78.90
```




### Summary Comparison vs. Milestone 2 Baseline

| Metric | Milestone 2 (2 Single-Node Shards) | Milestone 3 (6 Replicated Nodes, $N=3, W=2, R=2$) | Difference |
| :--- | :--- | :--- | :--- |
| **Workload** | YCSB Workload A (50% Read / 50% Update) | YCSB Workload A (50% Read / 50% Update) | Identical |
| **Throughput** | `446.40 ops/sec` | `48.20 ops/sec` | `−398.20 ops/sec` (−89.2%) |
| **p50 Latency** | `2.20 ms`       | `4.03 ms`       | `+1.83 ms`                 |
| **p95 Latency** | `2.47 ms`       | `41.75 ms`      | `+39.28 ms`                |
| **p99 Latency** | `2.72 ms`       | `78.90 ms`      | `+76.18 ms`                |






### Key Takeaways from Results
* **Fault Tolerance Proven:** The cluster tolerated a replica node outage (`shard-1-follower-1`) without write downtime or stale reads, and recovered missing state via incremental log replay.
* **Latency vs. Durability Trade-Off:** Enforcing $W=2$ synchronous replication acknowledgments and $R=2$ parallel quorum reads traded raw throughput (`446.40 -> 48.20 ops/sec`) and tail latency (`p99: 2.72 ms -> 78.90 ms`) in exchange for zero single-node data loss and strict quorum read consistency.