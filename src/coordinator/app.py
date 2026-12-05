import os
import asyncio
import httpx
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from src.coordinator.ring import ConsistentHashRing
from src.common.observability import install_observability, log_event

READ_QUORUM = int(os.getenv("READ_QUORUM", "2"))  # R = 2 (with W = 2, N = 3 -> R + W = 4 > 3)

app = FastAPI(title="KV Store Coordinator (Milestone 4 - Observable & LWW)")
install_observability(app, "coordinator")

ring = ConsistentHashRing(vnodes_per_shard=128)
tables: Dict[str, dict] = {}
client = httpx.AsyncClient(timeout=5.0)


class TableCreateRequest(BaseModel):
    table_name: str
    partition_key: str
    sort_key: Optional[str] = None


class ReplicaRegisterRequest(BaseModel):
    shard_id: str
    node_id: str
    role: str
    address: str


class RecordCreateRequest(BaseModel):
    key: str
    value: str


def get_trace_id(request: Request) -> str:
    return getattr(request.state, "trace_id", "none")


def resolve_shard_id(table_name: str, key: str) -> str:
    if table_name not in tables:
        raise HTTPException(status_code=404, detail=f"Table '{table_name}' does not exist")
    shard_id = ring.get_shard_id(f"{table_name}:{key}")
    if not shard_id:
        raise HTTPException(status_code=503, detail="No active shards registered")
    return shard_id


async def quorum_read(shard_id: str, table_name: str, key: str, trace_id: str) -> dict:
    replicas = ring.sample_read_replicas(shard_id, READ_QUORUM)
    if len(replicas) < READ_QUORUM:
        raise HTTPException(status_code=503, detail="Insufficient replicas for read quorum")

    responses = await asyncio.gather(
        *[
            client.get(
                f"{addr}/internal/kv/{table_name}/{key}",
                headers={"X-Trace-ID": trace_id},
            )
            for _, addr in replicas
        ],
        return_exceptions=True,
    )
    valid = [r.json() for r in responses if not isinstance(r, Exception) and r.status_code == 200]
    if len(valid) < READ_QUORUM:
        raise HTTPException(status_code=503, detail=f"Read quorum failed: {len(valid)}/{READ_QUORUM}")

    # Last-Write-Wins (LWW): pick newest timestamp_us, breaking ties with monotonic log version
    newest = max(valid, key=lambda item: (item.get("timestamp_us", 0), item.get("version", 0)))
    return newest


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "quorum": {"N": 3, "W": 2, "R": READ_QUORUM},
        "conflict_resolution": "LWW (timestamp_us)",
        "shards": ring.list_shards(),
        "tables": list(tables.keys()),
    }


@app.post("/cluster/shards/register")
def register_shard(req: ReplicaRegisterRequest):
    ring.register_replica(req.shard_id, req.node_id, req.role, req.address)
    return {"status": "registered", "shards": ring.list_shards()}


@app.post("/tables")
def create_table(req: TableCreateRequest):
    if req.table_name in tables:
        raise HTTPException(status_code=409, detail="Table already exists")
    tables[req.table_name] = req.model_dump()
    return {"status": "created", "table": tables[req.table_name]}


@app.post("/tables/{table_name}/items")
async def create_item(table_name: str, req: RecordCreateRequest, request: Request):
    trace_id = get_trace_id(request)
    shard_id = resolve_shard_id(table_name, req.key)
    leader_url = ring.get_leader(shard_id)
    if not leader_url:
        raise HTTPException(status_code=503, detail=f"No leader available for {shard_id}")

    log_event("coordinator", trace_id, "route_write", shard_id=shard_id, table=table_name, key=req.key)
    resp = await client.put(
        f"{leader_url}/internal/kv/{table_name}/{req.key}",
        json={"value": req.value},
        headers={"X-Trace-ID": trace_id},
    )
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)
    return resp.json()


@app.get("/tables/{table_name}/items/{key}")
async def read_item(table_name: str, key: str, request: Request):
    trace_id = get_trace_id(request)
    shard_id = resolve_shard_id(table_name, key)
    newest = await quorum_read(shard_id, table_name, key, trace_id)
    if not newest.get("found"):
        raise HTTPException(status_code=404, detail="Item not found")
    return {
        "shard_id": shard_id,
        "served_by": newest.get("node_id"),
        "version": newest.get("version"),
        "timestamp_us": newest.get("timestamp_us"),
        "table": table_name,
        "key": key,
        "value": newest.get("value"),
    }


@app.head("/tables/{table_name}/items/{key}")
async def exists_item(table_name: str, key: str, request: Request):
    trace_id = get_trace_id(request)
    shard_id = resolve_shard_id(table_name, key)
    newest = await quorum_read(shard_id, table_name, key, trace_id)
    if not newest.get("found"):
        raise HTTPException(status_code=404, detail="Item not found")
    return Response(status_code=200)


@app.delete("/tables/{table_name}/items/{key}")
async def delete_item(table_name: str, key: str, request: Request):
    trace_id = get_trace_id(request)
    shard_id = resolve_shard_id(table_name, key)
    leader_url = ring.get_leader(shard_id)
    if not leader_url:
        raise HTTPException(status_code=503, detail=f"No leader available for {shard_id}")

    log_event("coordinator", trace_id, "route_delete", shard_id=shard_id, table=table_name, key=req.key)
    resp = await client.delete(
        f"{leader_url}/internal/kv/{table_name}/{key}",
        headers={"X-Trace-ID": trace_id},
    )
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)
    return resp.json()