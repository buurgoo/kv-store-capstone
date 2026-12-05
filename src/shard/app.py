import os
import time
import sqlite3
import asyncio
import httpx
from contextlib import asynccontextmanager
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from src.common.observability import install_observability, log_event, SHARD_KEY_COUNT, REPLICATION_LAG

SHARD_ID = os.getenv("SHARD_ID", "shard-1")
NODE_ID = os.getenv("NODE_ID", "shard-1-leader")
ROLE = os.getenv("ROLE", "leader")
NODE_HOST = os.getenv("NODE_HOST", "127.0.0.1")
NODE_PORT = int(os.getenv("NODE_PORT", "8001"))
LEADER_URL = os.getenv("LEADER_URL", "")
COORDINATOR_URL = os.getenv("COORDINATOR_URL", "http://127.0.0.1:8000")
WRITE_QUORUM = int(os.getenv("WRITE_QUORUM", "2"))
DB_PATH = os.getenv("DB_PATH", f"/tmp/{NODE_ID}.db")
APP_VERSION = os.getenv("APP_VERSION", "v5.0.0-m5")

followers: Dict[str, str] = {}
write_lock = asyncio.Lock()
http_client = httpx.AsyncClient(timeout=2.5)


def now_us() -> int:
    return int(time.time() * 1_000_000)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS kv_records (
            table_name TEXT NOT NULL,
            pk TEXT NOT NULL,
            value TEXT,
            version INTEGER NOT NULL,
            timestamp_us INTEGER NOT NULL,
            deleted INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (table_name, pk)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS oplog (
            offset INTEGER PRIMARY KEY AUTOINCREMENT,
            op TEXT NOT NULL,
            table_name TEXT NOT NULL,
            pk TEXT NOT NULL,
            value TEXT,
            timestamp_us INTEGER NOT NULL
        )
        """
    )
    conn.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v INTEGER NOT NULL)")
    conn.execute("INSERT OR IGNORE INTO meta (k, v) VALUES ('last_offset', 0)")
    conn.commit()
    conn.close()


def refresh_key_gauge(conn: sqlite3.Connection):
    count = conn.execute("SELECT COUNT(*) AS c FROM kv_records WHERE deleted = 0").fetchone()["c"]
    SHARD_KEY_COUNT.labels(shard_id=SHARD_ID, node_id=NODE_ID).set(count)


def apply_lww_entry(offset: int, op: str, table_name: str, pk: str, value: Optional[str], timestamp_us: int):
    conn = get_conn()
    existing = conn.execute(
        "SELECT timestamp_us, version FROM kv_records WHERE table_name = ? AND pk = ?",
        (table_name, pk),
    ).fetchone()

    should_apply = (
        existing is None
        or timestamp_us > existing["timestamp_us"]
        or (timestamp_us == existing["timestamp_us"] and offset > existing["version"])
    )
    if should_apply:
        deleted_flag = 1 if op == "DELETE" else 0
        stored_val = None if op == "DELETE" else value
        conn.execute(
            """
            INSERT INTO kv_records (table_name, pk, value, version, timestamp_us, deleted)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(table_name, pk) DO UPDATE SET
                value = excluded.value,
                version = excluded.version,
                timestamp_us = excluded.timestamp_us,
                deleted = excluded.deleted
            """,
            (table_name, pk, stored_val, offset, timestamp_us, deleted_flag),
        )
    conn.execute("UPDATE meta SET v = MAX(v, ?) WHERE k = 'last_offset'", (offset,))
    refresh_key_gauge(conn)
    conn.commit()
    conn.close()


async def register_and_heartbeat():
    my_url = f"http://{NODE_HOST}:{NODE_PORT}"
    while True:
        try:
            if ROLE == "follower" and LEADER_URL:
                await http_client.post(
                    f"{LEADER_URL}/internal/followers/register",
                    json={"node_id": NODE_ID, "address": my_url},
                )
                conn = get_conn()
                since = conn.execute("SELECT v FROM meta WHERE k = 'last_offset'").fetchone()["v"]
                conn.close()
                res = await http_client.get(f"{LEADER_URL}/internal/log", params={"from_offset": since})
                if res.status_code == 200:
                    data = res.json()
                    for entry in data["entries"]:
                        apply_lww_entry(
                            entry["offset"],
                            entry["op"],
                            entry["table_name"],
                            entry["pk"],
                            entry["value"],
                            entry["timestamp_us"],
                        )
                    REPLICATION_LAG.labels(shard_id=SHARD_ID, node_id=NODE_ID).set(
                        max(0, data.get("leader_offset", since) - since)
                    )
            await http_client.post(
                f"{COORDINATOR_URL}/cluster/shards/register",
                json={"shard_id": SHARD_ID, "node_id": NODE_ID, "role": ROLE, "address": my_url},
            )
        except Exception as exc:
            log_event(NODE_ID, "heartbeat", "registration_retry", error=str(exc))
        await asyncio.sleep(3.0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    task = asyncio.create_task(register_and_heartbeat())
    yield
    task.cancel()
    await http_client.aclose()


app = FastAPI(title=f"KV Replica ({NODE_ID})", lifespan=lifespan)
install_observability(app, NODE_ID)


class PutRequest(BaseModel):
    value: str
    timestamp_us: Optional[int] = None


class FollowerRegisterRequest(BaseModel):
    node_id: str
    address: str


class ReplicateEntryRequest(BaseModel):
    offset: int
    op: str
    table_name: str
    pk: str
    value: Optional[str] = None
    timestamp_us: int


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    conn = get_conn()
    last_off = conn.execute("SELECT v FROM meta WHERE k = 'last_offset'").fetchone()["v"]
    conn.close()
    return {
        "status": "ok",
        "shard_id": SHARD_ID,
        "node_id": NODE_ID,
        "role": ROLE,
        "last_offset": last_off,
    }


@app.get("/version")
def version():
    return {
        "service": "kv-shard",
        "version": APP_VERSION,
        "shard_id": SHARD_ID,
        "node_id": NODE_ID,
        "role": ROLE,
    }


@app.post("/internal/followers/register")
def register_follower(req: FollowerRegisterRequest):
    followers[req.node_id] = req.address
    return {"status": "registered"}


@app.get("/internal/log")
def read_log(from_offset: int = 0):
    conn = get_conn()
    rows = conn.execute(
        "SELECT offset, op, table_name, pk, value, timestamp_us FROM oplog WHERE offset > ? ORDER BY offset ASC",
        (from_offset,),
    ).fetchall()
    leader_off = conn.execute("SELECT v FROM meta WHERE k = 'last_offset'").fetchone()["v"]
    conn.close()
    return {"leader_offset": leader_off, "entries": [dict(r) for r in rows]}


@app.get("/internal/keys")
def list_local_keys():
    conn = get_conn()
    rows = conn.execute(
        "SELECT table_name, pk, value, version, timestamp_us FROM kv_records WHERE deleted = 0"
    ).fetchall()
    conn.close()
    return {"shard_id": SHARD_ID, "items": [dict(r) for r in rows]}


@app.post("/internal/replicate")
def replicate_entry(req: ReplicateEntryRequest):
    apply_lww_entry(req.offset, req.op, req.table_name, req.pk, req.value, req.timestamp_us)
    return {"status": "acked", "node_id": NODE_ID, "offset": req.offset}


async def commit_write(op: str, table: str, key: str, value: Optional[str], ts_us: int, trace_id: str) -> int:
    if ROLE != "leader":
        raise HTTPException(status_code=400, detail="Writes must go to leader")
    async with write_lock:
        conn = get_conn()
        cur = conn.execute(
            "INSERT INTO oplog (op, table_name, pk, value, timestamp_us) VALUES (?, ?, ?, ?, ?)",
            (op, table, key, value, ts_us),
        )
        offset = cur.lastrowid
        conn.commit()
        conn.close()

        apply_lww_entry(offset, op, table, key, value, ts_us)
        acks = 1
        payload = {
            "offset": offset,
            "op": op,
            "table_name": table,
            "pk": key,
            "value": value,
            "timestamp_us": ts_us,
        }
        if followers:
            results = await asyncio.gather(
                *[
                    http_client.post(f"{addr}/internal/replicate", json=payload, headers={"X-Trace-ID": trace_id})
                    for addr in followers.values()
                ],
                return_exceptions=True,
            )
            acks += sum(1 for r in results if not isinstance(r, Exception) and r.status_code == 200)

        if acks < WRITE_QUORUM:
            raise HTTPException(status_code=503, detail=f"Write quorum failed: {acks}/{WRITE_QUORUM}")
        return offset


@app.put("/internal/kv/{table}/{key}")
async def put_item(table: str, key: str, body: PutRequest, request: Request):
    ts_us = body.timestamp_us or now_us()
    trace_id = getattr(request.state, "trace_id", "none")
    version_num = await commit_write("PUT", table, key, body.value, ts_us, trace_id)
    return {"status": "created", "shard_id": SHARD_ID, "version": version_num, "timestamp_us": ts_us}


@app.delete("/internal/kv/{table}/{key}")
async def delete_item(table: str, key: str, request: Request):
    ts_us = now_us()
    trace_id = getattr(request.state, "trace_id", "none")
    version_num = await commit_write("DELETE", table, key, None, ts_us, trace_id)
    return {"status": "deleted", "shard_id": SHARD_ID, "version": version_num, "timestamp_us": ts_us}


@app.get("/internal/kv/{table}/{key}")
def get_item(table: str, key: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT value, version, timestamp_us, deleted FROM kv_records WHERE table_name = ? AND pk = ?",
        (table, key),
    ).fetchone()
    conn.close()
    if not row:
        return {"found": False, "version": 0, "timestamp_us": 0, "node_id": NODE_ID}
    return {
        "found": row["deleted"] == 0,
        "value": row["value"],
        "version": row["version"],
        "timestamp_us": row["timestamp_us"],
        "shard_id": SHARD_ID,
        "node_id": NODE_ID,
    }


@app.head("/internal/kv/{table}/{key}")
def exists_item(table: str, key: str):
    if not get_item(table, key)["found"]:
        raise HTTPException(status_code=404, detail="Key not found")
    return Response(status_code=200)
