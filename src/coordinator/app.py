import httpx
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel
from src.coordinator.ring import ConsistentHashRing

app = FastAPI(title="KV Store Coordinator (Milestone 2)")
ring = ConsistentHashRing(vnodes_per_shard=128)
tables: Dict[str, dict] = {}
client = httpx.AsyncClient(timeout=5.0)


class TableCreateRequest(BaseModel):
    table_name: str
    partition_key: str
    sort_key: Optional[str] = None


class ShardRegisterRequest(BaseModel):
    shard_id: str
    address: str


class RecordCreateRequest(BaseModel):
    key: str
    value: str


def resolve_target(table_name: str, key: str) -> str:
    if table_name not in tables:
        raise HTTPException(status_code=404, detail=f"Table '{table_name}' does not exist")
    target = ring.get_shard(f"{table_name}:{key}")
    if not target:
        raise HTTPException(status_code=503, detail="No active shards registered in ring")
    return target[1]


@app.get("/health")
def health():
    return {"status": "ok", "active_shards": ring.list_shards(), "tables": list(tables.keys())}


@app.post("/cluster/shards/register")
def register_shard(req: ShardRegisterRequest):
    ring.add_shard(req.shard_id, req.address)
    return {"status": "registered", "shards": ring.list_shards()}


@app.post("/tables")
def create_table(req: TableCreateRequest):
    if req.table_name in tables:
        raise HTTPException(status_code=409, detail="Table already exists")
    tables[req.table_name] = req.model_dump()
    return {"status": "created", "table": tables[req.table_name]}


@app.post("/tables/{table_name}/items")
async def create_item(table_name: str, req: RecordCreateRequest):
    shard_url = resolve_target(table_name, req.key)
    resp = await client.put(
        f"{shard_url}/internal/kv/{table_name}/{req.key}",
        json={"value": req.value},
    )
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)
    return resp.json()


@app.get("/tables/{table_name}/items/{key}")
async def read_item(table_name: str, key: str):
    shard_url = resolve_target(table_name, key)
    resp = await client.get(f"{shard_url}/internal/kv/{table_name}/{key}")
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail="Item not found")
    return resp.json()


@app.head("/tables/{table_name}/items/{key}")
async def exists_item(table_name: str, key: str):
    shard_url = resolve_target(table_name, key)
    resp = await client.head(f"{shard_url}/internal/kv/{table_name}/{key}")
    if resp.status_code == 200:
        return Response(status_code=200)
    raise HTTPException(status_code=404, detail="Item not found")


@app.delete("/tables/{table_name}/items/{key}")
async def delete_item(table_name: str, key: str):
    shard_url = resolve_target(table_name, key)
    resp = await client.delete(f"{shard_url}/internal/kv/{table_name}/{key}")
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail="Item not found")
    return resp.json()