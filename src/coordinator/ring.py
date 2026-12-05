import bisect
import hashlib
import random
from typing import Dict, List, Optional, Tuple


def hash_64(key: str) -> int:
    digest = hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, byteorder="big", signed=False)


class ConsistentHashRing:
    def __init__(self, vnodes_per_shard: int = 128):
        self.vnodes_per_shard = vnodes_per_shard
        self._ring: List[Tuple[int, str]] = []
        # shard_id -> {"leader": str, "replicas": Dict[node_id, address]}
        self._shards: Dict[str, dict] = {}

    def register_replica(self, shard_id: str, node_id: str, role: str, address: str) -> None:
        is_new_shard = shard_id not in self._shards
        if is_new_shard:
            self._shards[shard_id] = {"leader": None, "replicas": {}}
            for i in range(self.vnodes_per_shard):
                token = hash_64(f"{shard_id}#vnode-{i}")
                bisect.insort(self._ring, (token, shard_id))

        self._shards[shard_id]["replicas"][node_id] = address
        if role == "leader":
            self._shards[shard_id]["leader"] = address

    def get_shard_id(self, routing_key: str) -> Optional[str]:
        if not self._ring:
            return None
        token = hash_64(routing_key)
        idx = bisect.bisect_right(self._ring, (token, ""))
        if idx == len(self._ring):
            idx = 0
        return self._ring[idx][1]

    def get_leader(self, shard_id: str) -> Optional[str]:
        shard = self._shards.get(shard_id)
        return shard["leader"] if shard else None

    def sample_read_replicas(self, shard_id: str, r_quorum: int) -> List[Tuple[str, str]]:
        shard = self._shards.get(shard_id)
        if not shard or not shard["replicas"]:
            return []
        items = list(shard["replicas"].items())
        k = min(r_quorum, len(items))
        return random.sample(items, k)

    def list_shards(self) -> Dict[str, dict]:
        return dict(self._shards)