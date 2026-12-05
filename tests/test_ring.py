from src.coordinator.ring import ConsistentHashRing


def test_ring_distribution_and_consistency():
    ring = ConsistentHashRing(vnodes_per_shard=128)
    ring.add_shard("shard-1", "http://10.0.10.10:8001")
    ring.add_shard("shard-2", "http://10.0.11.10:8001")

    counts = {"shard-1": 0, "shard-2": 0}
    assignments = {}
    for i in range(1000):
        key = f"users:user-{i}"
        sid, _ = ring.get_shard(key)
        counts[sid] += 1
        assignments[key] = sid

    # Verify balanced distribution (>35% each)
    assert counts["shard-1"] > 350
    assert counts["shard-2"] > 350

    # Adding a 3rd shard should only remap ~1/3 of keys
    ring.add_shard("shard-3", "http://10.0.10.11:8001")
    moved = sum(1 for k, old_sid in assignments.items() if ring.get_shard(k)[0] != old_sid)
    assert 200 < moved < 500