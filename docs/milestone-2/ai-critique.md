# Milestone 2 — AI Design Review & Defense Rebuttal

## AI Critique Prompt
> Review our Milestone 2 distributed KV store (`src/coordinator/ring.py`, `src/coordinator/app.py`, `src/shard/app.py`, and `infra/app.yaml`) for architectural weaknesses, failure modes, and scalability bottlenecks.

## AI Critique Findings
1. **Single Point of Failure & In-Memory Ring State on Coordinator:** The Coordinator stores `tables` and `_ring` solely in process memory. If the Coordinator crashes or restarts, table definitions are lost and shards do not automatically re-register unless restarted.
2. **Private Subnet Package Installation Without NAT Gateway:** In `infra/app.yaml`, `Shard1Instance` and `Shard2Instance` reside in private subnets with no NAT Gateway, meaning `pip3 install` against public PyPI will fail unless dependencies are vendored offline and S3 traffic is routed through a VPC Gateway Endpoint.
3. **Lack of Shard Health Checks / Dead-Node Eviction:** Once a shard calls `POST /cluster/shards/register`, it remains in `ring._shards` forever—even if the shard node crashes—causing the Coordinator to return `500`/`502` errors for keys mapped to that shard.

## Engineering Decisions (Accept / Refute)

### Point 1 — Coordinator In-Memory State (Accepted for M3/M5 Roadmap, Deferred in M2)
- **Decision:** **Accept the critique, intentionally deferred in M2.**
- **Argument:** Keeping table and ring state in memory allowed us to isolate and benchmark pure consistent-hashing routing latency (`p99 = 2.75 ms`) without introducing external consensus latency (e.g., etcd/DynamoDB metadata lookups) on every request. In Milestone 5, when dynamic shard addition and rebalancing are required, we will add periodic shard heartbeats and persist table metadata.

### Point 2 — Offline Wheel Bundling + S3 Gateway Endpoint for Private Subnets (Accepted)
- **Decision:** **Accept and implement in CI/CD.**
- **Argument:** Adding a NAT Gateway ($32.85/month) would consume over half of our AWS Academy sandbox credits. By bundling pre-downloaded Python wheels inside `kv-store-m2.zip` in `.github/workflows/deploy.yml` (`pip download -r requirements.txt -d wheels/`) and using a free S3 Gateway VPC Endpoint, private-subnet shards bootstrap cleanly with zero internet access and $0 additional AWS cost.

### Point 3 — Adding an Application Load Balancer (ALB) in Front of Multiple Coordinators Now (Refuted for M2)
- **Decision:** **Refute for Milestone 2.**
- **Argument:** Running an AWS ALB costs ~$16.43/month plus LCU charges, and horizontal Coordinator scaling requires shared external ring state. With our current workload at 451 ops/sec (`p50 = 2.20 ms`), a single `t3.micro` Coordinator is not yet CPU- or network-saturated. Scaling the Coordinator tier is premature until shard replication and autoscaling are implemented in Milestones 3–5.
