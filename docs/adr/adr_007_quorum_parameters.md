# ADR-007: Values of N / W / R Quorum Parameters

1. **Context:** Each shard needs fault tolerance against single-node crashes and even read distribution across replicas while preserving strict read-your-writes consistency without distributed consensus complexity.
2. **Decision:** Configure **$N = 3$** replicas per shard, **$W = 2$** write acknowledgments, and **$R = 2$** read replicas queried per read ($R + W = 4 > N = 3$).
3. **Rejected Alternatives:**
   - *$W = 1, R = 3$:* Minimizes write latency but risks losing acknowledged writes if the leader crashes before asynchronous fan-out, and forces every read to wait for the slowest of all 3 replicas.
   - *$W = 3, R = 1$:* Fastest reads, but any single follower outage stalls all writes for that shard (zero write fault tolerance).
4. **Consequences:** Any 2-node write quorum and 2-node read quorum overlap on at least $2 + 2 - 3 = 1$ up-to-date replica. The cluster tolerates 1 replica failure per shard for both reads and writes, at the cost of synchronous follower replication latency on writes.