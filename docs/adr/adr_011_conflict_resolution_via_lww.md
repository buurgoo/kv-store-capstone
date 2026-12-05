# ADR-011: Versioning and Conflict Resolution via Last-Write-Wins (LWW)

1. **Context:** When replicas catch up after network delays or serve quorum reads ($R=2$), the Coordinator must deterministically select the freshest value and prevent out-of-order replication replays from overwriting newer mutations.

2. **Decision:** Attach a UTC microsecond wall-clock timestamp (`timestamp_us`) to every `PUT` and `DELETE` operation alongside the shard leader's monotonic log `offset` (`version`). Both follower log application and Coordinator `quorum_read` resolve conflicts using **Last-Write-Wins (LWW)** — selecting the record with the highest `(timestamp_us, version)` tuple.

3. **Rejected Alternatives:**
   - *Vector Clocks / Dotted Version Vectors:* Accurately detect concurrent conflicting writes in leaderless topologies, but require unbounded metadata growth per writer and force client-side sibling merge logic.
   - *Monotonic Offset Only (No Timestamp):* Works strictly within a single immutable leader epoch, but cannot order writes safely across leader failovers or multi-writer scenarios.

4. **Consequences:** Constant $O(1)$ version metadata per record and deterministic conflict resolution across all replicas, at the trade-off that severe NTP clock skew between nodes could cause a slightly older write with a fast clock to overwrite a newer write.