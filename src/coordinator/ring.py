import bisect
import hashlib
from typing import Dict, List, Optional, Tuple


def hash_64(key: str) -> int:
    digest = hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, byteorder="big", signed=False)


class ConsistentHashRing:
    def __init__(self, vnodes_per_shard: int = 128):
        self.vnodes_per_shard = vnodes_per_shard
        self._ring: List[Tuple[int, str]] = []  # sorted list of (token, shard_id)
        self._shards: Dict[str, str] = {}        # shard_id -> base_url

    def add_shard(self, shard_id: str, address: str) -> None:
        if shard_id in self._shards:
            self._shards[shard_id] = address
            return
        self._shards[shard_id] = address
        for i in range(self.vnodes_per_shard):
            token = hash_64(f"{shard_id}#vnode-{i}")
            bisect.insort(self._ring, (token, shard_id))

    def remove_shard(self, shard_id: str) -> None:
        if shard_id not in self._shards:
            return
        del self._shards[shard_id]
        self._ring = [(tok, sid) for tok, sid in self._ring if sid != shard_id]

    def get_shard(self, routing_key: str) -> Optional[Tuple[str, str]]:
        if not self._ring:
            return None
        token = hash_64(routing_key)
        idx = bisect.bisect_right(self._ring, (token, ""))
        if idx == len(self._ring):
            idx = 0
        shard_id = self._ring[idx][1]
        return shard_id, self._shards[shard_id]

    def list_shards(self) -> Dict[str, str]:
        return dict(self._shards)