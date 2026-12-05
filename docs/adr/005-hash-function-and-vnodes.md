# ADR-005: Hash Function and Number of Virtual Nodes

1. **Context:** With only 2 physical shards in Milestone 2, mapping each physical node to a single point on the hash ring causes severe key skew (one node can easily receive >75% of the keyspace). Furthermore, adding or removing a shard in Milestone 5 must minimize key movement.

2. **Decision:** Use **64-bit BLAKE2b** (`hashlib.blake2b(..., digest_size=8)`) mapped onto an unsigned 64-bit ring $[0, 2^{64}-1]$, configured with **128 virtual nodes (`vnodes`) per physical shard** and $O(\log(S \cdot V))$ binary search (`bisect_right`).

3. **Rejected Alternatives:**
   - *Modulo Hashing (`hash(key) % N`):* Re-maps nearly 100% of keys whenever $N$ changes, causing massive data migration storms during scaling.
   - *1–8 Vnodes per Shard:* Produces high standard deviation in partition ownership across small clusters (2–4 nodes).
   - *SHA-256 (256-bit):* Slower than BLAKE2b and unnecessarily wide for a small cluster ring.

4. **Consequences:** Keys distribute evenly across shards (~50/50 split on 2 shards) while keeping the in-memory ring compact (256 tuples for 2 shards) and limiting key remapping to $\approx \frac{1}{N+1}$ when a new shard joins.
