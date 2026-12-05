# Distributed Key-Value Store ("Light" DynamoDB) — Cloud Architectures Capstone

A distributed, horizontally sharded, replicated, and observable key-value store with MCP AI agent integration, built iteratively across 5 milestones and deployed on AWS.

## Architecture Overview

* **Network Layer (`infra/network.yaml`):** Multi-AZ VPC (`10.0.0.0/16`) with public subnets (`10.0.1.0/24`, `10.0.2.0/24`) for the Coordinator and isolated private subnets (`10.0.10.0/24`, `10.0.11.0/24`) for storage shards.
* **Sharding & Routing (`src/coordinator/`):** 64-bit BLAKE2b consistent hashing ring with `128` virtual nodes per shard and $O(\log N)$ binary-search lookup.
* **Replication & Quorum (`src/shard/`):** Leader-based replication ($N=3$ replicas per shard, $W=2$ write quorum, $R=2$ read quorum; $R + W > N$) backed by SQLite storage and an append-only event log (`oplog`) for incremental follower resync.
* **Conflict Resolution:** Last-Write-Wins (LWW) using UTC microsecond timestamps (`timestamp_us`) and monotonic log `version` tie-breaking.
* **Observability (`src/common/observability.py`, `monitoring/`):** Prometheus `/metrics` endpoints on all 7 KV nodes, structured JSON logs with `X-Trace-ID` propagation, Prometheus alert rules (`KVNodeDown`, `HighP99Latency`, `HighReplicationLag`), and Grafana dashboards.
* **MCP Server (`src/mcp_server/server.py`):** Exposes `kv_create`, `kv_read`, `kv_exists`, and `kv_delete` to AI agents with `MCP_API_KEY` authentication and table allowlisting (`agent_sandbox`, `agent_notes`).

## Repository Structure

```text
├── docs/
│   ├── adr/                         # Architectural Decision Records (001–012)
│   ├── milestone-1/                 # IAM dissection, quotas/budget, recreatability, AI critique
│   ├── milestone-2/                 # YCSB baseline benchmarks & AI critique
│   ├── milestone-3/                 # Replication benchmarks & AI critique
│   └── milestone-4/                 # Observability & MCP AI critique
├── infra/
│   ├── iam-deliverable.yaml         # Unattached read-only IAM policy & role
│   ├── network.yaml                 # Base VPC, public/private subnets, IGW, route tables
│   └── app.yaml                     # Layered EC2 stack (Coordinator + Shards)
├── monitoring/
│   ├── alerts.yml                   # Prometheus alert rules
│   └── prometheus.yml               # Prometheus scrape config for 7-node cluster
├── openspec/
│   └── changes/                     # Spec-before-code proposals (m1 through m4)
├── scripts/
│   ├── test_mcp.py                  # End-to-end MCP tool & authorization test suite
│   └── ycsb_benchmark.py            # YCSB Workload A (50/50 Read/Update) benchmark
└── src/
    ├── common/observability.py      # Trace-ID middleware, JSON logger, Prometheus metrics
    ├── coordinator/                 # Consistent hashing ring & quorum router
    ├── mcp_server/server.py         # Model Context Protocol (MCP) server
    └── shard/app.py                 # Leader/follower replicated KV node
```

## Quick Start (Local 9-Container Cluster)

1. **Start the KV cluster, Prometheus, and Grafana:**
   ```powershell
   docker compose up --build -d
   ```

2. **Verify cluster health and quorum configuration ($N=3, W=2, R=2$):**
   ```powershell
   Invoke-RestMethod -Uri "http://localhost:8000/health" | ConvertTo-Json -Depth 4
   ```

3. **Access Observability UIs:**
   * **Prometheus Targets & Alerts:** `http://localhost:9090/targets` (`7 / 7 up`) and `http://localhost:9090/alerts`
   * **Grafana Dashboards:** `http://localhost:3000` (login: `admin` / `admin`, data source: `http://prometheus:9090`)

4. **Run the YCSB Workload A Benchmark:**
   ```powershell
   python scripts/ycsb_benchmark.py
   ```

5. **Verify the MCP Server & Agent Table Boundaries:**
   ```powershell
   python scripts/test_mcp.py
   ```

## AWS Infrastructure Deployment (Layered Stacks)

1. **Deploy the base VPC network stack:**
   ```powershell
   aws cloudformation deploy --stack-name kv-store-network --template-file infra/network.yaml
   ```

2. **Tear down stacks when finished to conserve AWS Academy sandbox credits:**
   ```powershell
   aws cloudformation delete-stack --stack-name kv-store-app
   aws cloudformation delete-stack --stack-name kv-store-network
   ```

## Benchmark Progression Summary

| Milestone | Topology | Throughput (ops/sec) | p50 Latency | p95 Latency | p99 Latency |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Milestone 2** | 1 Coordinator + 2 Single-Node Shards | `446.40` | `2.20 ms` | `2.47 ms` | `2.72 ms` |
| **Milestone 3** | 1 Coordinator + 2 Shards × 3 Replicas ($N=3, W=2, R=2$) | `48.20` | `4.03 ms` | `41.75 ms` | `78.90 ms` |