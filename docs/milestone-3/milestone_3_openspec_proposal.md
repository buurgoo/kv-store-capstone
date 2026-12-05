# Change Proposal: Milestone 3 — Adding Durability with Replication

## Why
In Milestone 2, each shard ran as a single node without redundancy, meaning any node crash caused immediate data loss and unavailability for its partition range. Milestone 3 introduces multi-replica durability and read load distribution across replicas.

## What Changes
- **Replica Sets (`src/shard/app.py`):** Expand each shard into a 3-replica set (`1 leader + 2 followers`, $N=3$) using single-leader replication.
- **Append-Only Event Log & Offset Resync (`src/shard/app.py`):** Maintain a monotonic `oplog` on each leader and track `last_applied_offset` on followers so restarted followers catch up only missing entries via `/internal/log`.
- **Quorum Reads & Writes (`src/coordinator/app.py`, `src/coordinator/ring.py`):** Enforce $R + W > N$ ($N=3, W=2, R=2$), routing writes to shard leaders and load-balancing reads across $R$ sampled replicas.
- **Cluster Topology (`docker-compose.yml`):** Deploy 1 Coordinator + 6 shard replicas (2 shards $\times$ 3 replicas).

## Out of Scope
- Multi-master conflict resolution (vector clocks / LWW) — deferred to Milestone 4.
- Automated leader election failover — deferred to Milestone 4/5.