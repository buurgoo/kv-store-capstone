# Milestone 2 — YCSB Baseline Benchmark & Verification

## 1. Functional Sharding Verification
Using Docker Compose (`1 Coordinator + 2 Shards`), both shards self-registered via `POST /cluster/shards/register` (`shard-1` and `shard-2`). Inserting 6 sequential keys (`user-1` through `user-6`) into the `users` table demonstrated deterministic consistent-hash distribution across both nodes:
- **`shard-1`:** `user-1`, `user-2`, `user-3`, `user-6`
- **`shard-2`:** `user-4`, `user-5`

All four required operations (`CREATE`, `READ`, `EXISTS` via HTTP `HEAD` returning `200 OK`, and `DELETE`) were verified end-to-end.

## 2. YCSB Workload A Benchmark Setup
- **Workload Profile:** **YCSB Workload A** (50% `READ` / 50% `UPDATE` over a pre-loaded dataset of 500 records with 256-byte payloads, 2,000 total operations).
- **Why Workload A:** A balanced 50/50 read/write ratio exercises both the Coordinator's read-routing path and each shard's SQLite write/commit path equally, providing an unbiased single-leader baseline before replication overhead is introduced in Milestone 3.
- **Target Endpoint:** `http://127.0.0.1:8000` (local multi-container deployment).





## 3. Baseline Results (Comparison Anchor for M3 & M5)

| Metric | Milestone 2 Baseline (No Replication) |
| :--- | :--- |
| **Workload** | YCSB Workload A (50% READ / 50% UPDATE) |
| **Dataset / Operations** | 500 records / 2,000 operations |
| **Throughput**           | **450.70 ops/sec** |
| **p50 Latency**          | **2.20 ms** |
| **p95 Latency**          | **2.49 ms** |
| **p99 Latency**          | **2.75 ms** |





## 4. Bottleneck Analysis
1. **Synchronous SQLite Commits:** Every `CREATE`/`UPDATE` executes a blocking `sqlite3` `COMMIT` on the shard's main FastAPI threadpool, bounding single-client throughput at ~451 ops/sec.
2. **Extra Network Hop:** All traffic traverses `Client -> Coordinator -> Shard`, adding ~1–2 ms of HTTP proxy overhead compared to direct shard access.
