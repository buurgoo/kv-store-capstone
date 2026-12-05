# ADR-008: Replica Synchronization Mechanism

1. **Context:** Followers must stay synchronized with their shard leader during normal operation and recover missed mutations efficiently after temporary crashes or restarts.
2. **Decision:** Use **single-leader replication** with synchronous quorum push during writes (`POST /internal/replicate`) and pull-based incremental catch-up (`GET /internal/log?from_offset=...`) on follower startup.
3. **Rejected Alternatives:**
   - *Leaderless (Dynamo-style) replication:* Eliminates single-leader bottlenecks but requires vector clocks and read-repair conflict resolution prematurely (scoped for Milestone 4).
   - *Full-database snapshot transfer on restart:* Simple to implement, but wastes network bandwidth and stalls recovery as dataset size grows.
4. **Consequences:** Followers persist `last_applied_offset` locally in SQLite and replay only missing log deltas upon reconnection, keeping recovery fast and deterministic.