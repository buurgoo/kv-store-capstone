# Change Proposal: Milestone 2 — Sharding the Load

## Why
A single-node key-value store cannot scale horizontally beyond the compute and storage limits of one EC2 instance. To distribute data and request throughput across multiple nodes, we need a stateless Coordinator proxy using consistent hashing and self-registering storage shards.

## What Changes
- **API Specification (`docs/api/openapi.yaml`):** Define REST/JSON endpoints for table registration, CRUD + `EXISTS` record operations, and internal shard membership registration.
- **Coordinator Service (`src/coordinator/`):** Implement a 64-bit consistent hashing ring with 128 virtual nodes per physical shard and an HTTP proxy routing requests to the owning shard.
- **Shard Node Service (`src/shard/`):** Implement SQLite-backed persistent key-value storage nodes that auto-register with the Coordinator on startup.
- **Infrastructure & CI/CD (`infra/app.yaml`, `.github/workflows/deploy.yml`):** Deploy the 1-Coordinator + 2-Shard topology onto the `kv-store-network` VPC and automate testing/packaging via GitHub Actions.
- **Benchmarking (`docs/milestone-2/benchmark.md`):** Establish baseline YCSB Workload A throughput and latency metrics for comparison in Milestones 3 and 5.

## Out of Scope
- Multi-replica durability, leader/follower log shipping, and quorum reads (`R + W > N`) — deferred to Milestone 3.
- Distributed tracing, Prometheus/CloudWatch dashboards, and MCP agent endpoints — deferred to Milestone 4.
