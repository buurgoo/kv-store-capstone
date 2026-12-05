# Milestone 3 — AI Architecture Design Review

**Reviewed Artifacts:** `src/shard/app.py`, `src/coordinator/app.py`, `src/coordinator/ring.py`, `docker-compose.yml`, `docs/adr/007-009`  
**Reviewer Model:** Gemini (Architecture Critique Session)

---

## 1. AI Critique Transcript

> **Prompt:** Review our Milestone 3 leader-based replication implementation (`N=3, W=2, R=2`), append-only log resync mechanism, and quorum read routing for correctness bugs, tail-latency bottlenecks, and distributed failure modes.
>
> **AI Reviewer Findings:**
> 1. **Per-Request `httpx.AsyncClient()` Creation in `commit_write`:** `src/shard/app.py` creates and tears down a new `httpx.AsyncClient` on every single write mutation instead of sharing a persistent module-level client pool. Under load, this causes ephemeral port churn and inflates `p95`/`p99` write latency.
> 2. **Static Leader Assignment (No Automatic Failover):** If `shard-1-leader` crashes, `shard-1-follower-1` and `shard-1-follower-2` remain in `follower` mode and reject writes (`400 Writes must be sent to shard leader`), making the shard read-only until manual intervention.
> 3. **Follower Registration Not Retried After Startup Failure:** `register_node()` runs once in a 20-attempt loop during `lifespan` startup. If the leader or Coordinator restarts later, followers do not periodically re-heartbeat to re-register themselves.
> 4. **Missing Merkle Tree Anti-Entropy:** While offset-based catch-up handles clean restarts, silent bit-rot or manual database tampering on a follower would go undetected without periodic checksum/Merkle-tree comparison.

---

## 2. Student Architectural Response (Accept / Refute)

### Point 1: Ephemeral `httpx.AsyncClient` Inside `commit_write` — **ACCEPTED**
* **Decision:** Accept the critique and refactor to a shared connection-pooled `httpx.AsyncClient` in Milestone 4.
* **Argument:** Our YCSB benchmark confirmed that `p99` jumped from `2.72 ms` (M2) to `78.90 ms` (M3). Reusing a persistent HTTP connection pool (matching how `src/coordinator/app.py` already declares a module-level `client`) will eliminate per-write TCP connection setup overhead without compromising $W=2$ durability guarantees.

### Point 2: Lack of Automated Leader Election / Failover — **REFUTED (Scoped to Future Milestones)**
* **Decision:** Refute implementing Raft/Paxos leader election in Milestone 3.
* **Argument:** Per the Milestone 3 specification, the primary goal is implementing a durable replica set with an append-only event log, offset resync, and $R + W > N$ quorum reads, while keeping leader failover and failure detection for Milestone 4 (*"Monitoring and handling failures"*). Adding consensus-based leader election in M3 would introduce split-brain edge cases prematurely before node health monitoring and heartbeat timeouts are built in M4.

### Point 3: Periodic Re-Heartbeat Registration — **ACCEPTED**
* **Decision:** Accept for Milestone 4 health-check integration.
* **Argument:** Converting the one-shot startup registration loop into a background periodic heartbeat loop ensures followers automatically re-register if the Coordinator restarts and allows the Coordinator to evict dead replicas from the read pool within a bounded detection window.