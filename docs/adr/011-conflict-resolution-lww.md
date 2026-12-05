# ADR-011: Versioning and Last-Write-Wins (LWW) Conflict Resolution

1. **Context:** During network partitions, replica restarts, or concurrent read-repair checks, replicas may temporarily hold divergent versions of a record.

2. **Decision:** Attach a UTC microsecond wall-clock timestamp (`timestamp_us`) to every write and resolve conflicts via **Last-Write-Wins (LWW)**, selecting the record with the highest `timestamp_us` and breaking exact timestamp ties deterministically using the leader-assigned monotonic `offset`.

3. **Rejected Alternatives:**
   - *Vector Clocks:* Accurately detects causal concurrency without relying on synchronized clocks, but grows in metadata size with writer count and requires client-side sibling resolution.
   - *Custom CRDT merge functions:* Only valid for specific data types (counters, sets), whereas our store manages opaque string payloads.

4. **Consequences:** Constant $O(1)$ version metadata overhead and deterministic convergence across all replicas, accepting the trade-off that severe NTP clock skew between nodes could cause a slightly newer write to be overwritten.
