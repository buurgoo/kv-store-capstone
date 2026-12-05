import os
import sqlite3
import asyncio
import httpx
from contextlib import asynccontextmanager
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

SHARD_ID = os.getenv("SHARD_ID", "shard-1")
NODE_ID = os.getenv("NODE_ID", "shard-1-leader")
ROLE = os.getenv("ROLE", "leader")  # "leader" or "follower"
NODE_HOST = os.getenv("NODE_HOST", "127.0.0.1")
NODE_PORT = int(os.getenv("NODE_PORT", "8001"))
LEADER_URL = os.getenv("LEADER_URL", "")
COORDINATOR_URL = os.getenv("COORDINATOR_URL", "http://127.0.0.1:8000")
WRITE_QUORUM = int(os.getenv("WRITE_QUORUM", "2"))  # W
DB_PATH = os.getenv("DB_PATH", f"/tmp/{NODE_ID}.db")

followers: Dict[str, str] = {}  # node_id -> base_url (tracked on leader)
write_lock = asyncio.Lock()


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
            value TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS meta (
            k TEXT PRIMARY KEY,
            v INTEGER NOT NULL
        )
        """
    )
    conn.execute("INSERT OR IGNORE INTO meta (k, v) VALUES ('last_offset', 0)")
    conn.commit()
    conn.close()


def get_last_offset() -> int:
    conn = get_conn()
    row = conn.execute("SELECT v FROM meta WHERE k = 'last_offset'").fetchone()
    conn.close()
    return int(row["v"]) if row else 0


def apply_log_entry(offset: int, op: str, table_name: str, pk: str, value: Optional[str]):
    conn = get_conn()
    current = conn.execute("SELECT v FROM meta WHERE k = 'last_offset'").fetchone()["v"]
    if offset <= current:
        conn.close()
        return  # Idempotent skip
    if op == "PUT":
        conn.execute(
            """
            INSERT INTO kv_records (table_name, pk, value, version, deleted)
            VALUES (?, ?, ?, ?, 0)
            ON CONFLICT(table_name, pk) DO UPDATE SET
                value = excluded.value,
                version = excluded.version,
                deleted = 0
            """,
            (table_name, pk, value, offset),
        )
    elif op == "DELETE":
        conn.execute(
            """
            INSERT INTO kv_records (table_name, pk, value, version, deleted)
            VALUES (?, ?, NULL, ?, 1)
            ON CONFLICT(table_name, pk) DO UPDATE SET
                value = NULL,
                version = excluded.version,
                deleted = 1
            """,
            (table_name, pk, offset),
        )
    conn.execute("UPDATE meta SET v = ? WHERE k = 'last_offset'", (offset,))
    conn.commit()
    conn.close()


async def register_node():
    my_url = f"http://{NODE_HOST}:{NODE_PORT}"
    for _ in range(20):
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                if ROLE == "follower" and LEADER_URL:
                    await client.post(
                        f"{LEADER_URL}/internal/followers/register",
                        json={"node_id": NODE_ID, "address": my_url},
                    )
                    # Catch up missed log range from last_offset
                    since = get_last_offset()
                    res = await client.get(f"{LEADER_URL}/internal/log", params={"from_offset": since})
                    if res.status_code == 200:
                        for entry in res.json()["entries"]:
                            apply_log_entry(
                                entry["offset"], entry["op"], entry["table_name"], entry["pk"], entry["value"]
                            )
                # Register replica with Coordinator so reads can load-balance across all N replicas
                resp = await client.post(
                    f"{COORDINATOR_URL}/cluster/shards/register",
                    json={
                        "shard_id": SHARD_ID,
                        "node_id": NODE_ID,
                        "role": ROLE,
                        "address": my_url,
                    },
                )
                if resp.status_code == 200:
                    print(f"[{NODE_ID}] Registered ({ROLE}) for {SHARD_ID}")
                    return
        except Exception as exc:
            print(f"[{NODE_ID}] Waiting to register: {exc}")
        await asyncio.sleep(1.5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    asyncio.create_task(register_node())
    yield


app = FastAPI(title=f"KV Replica ({NODE_ID})", lifespan=lifespan)


class PutRequest(BaseModel):
    value: str


class FollowerRegisterRequest(BaseModel):
    node_id: str
    address: str


class ReplicateEntryRequest(BaseModel):
    offset: int
    op: str
    table_name: str
    pk: str
    value: Optional[str] = None


@app.get("/health")
def health():
    return {
        "status": "ok",
        "shard_id": SHARD_ID,
        "node_id": NODE_ID,
        "role": ROLE,
        "last_offset": get_last_offset(),
        "followers": list(followers.keys()) if ROLE == "leader" else [],
    }


@app.post("/internal/followers/register")
def register_follower(req: FollowerRegisterRequest):
    followers[req.node_id] = req.address
    return {"status": "registered", "followers": followers}


@app.get("/internal/log")
def read_log(from_offset: int = 0):
    conn = get_conn()
    rows = conn.execute(
        "SELECT offset, op, table_name, pk, value FROM oplog WHERE offset > ? ORDER BY offset ASC",
        (from_offset,),
    ).fetchall()
    conn.close()
    return {"entries": [dict(r) for r in rows]}


@app.post("/internal/replicate")
def replicate_entry(req: ReplicateEntryRequest):
    apply_log_entry(req.offset, req.op, req.table_name, req.pk, req.value)
    return {"status": "acked", "node_id": NODE_ID, "offset": req.offset}


async def commit_write(op: str, table: str, key: str, value: Optional[str]) -> int:
    if ROLE != "leader":
        raise HTTPException(status_code=400, detail="Writes must be sent to shard leader")

    async with write_lock:
        conn = get_conn()
        cur = conn.execute(
            "INSERT INTO oplog (op, table_name, pk, value) VALUES (?, ?, ?, ?)",
            (op, table, key, value),
        )
        offset = cur.lastrowid
        conn.commit()
        conn.close()

        # Leader durably applies its own write (counts as 1 ack)
        apply_log_entry(offset, op, table, key, value)
        acks = 1

        # Fan-out to followers and wait for W total acks
        payload = {"offset": offset, "op": op, "table_name": table, "pk": key, "value": value}
        async with httpx.AsyncClient(timeout=2.0) as client:
            tasks = [
                client.post(f"{addr}/internal/replicate", json=payload)
                for addr in followers.values()
            ]
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for r in results:
                    if not isinstance(r, Exception) and r.status_code == 200:
                        acks += 1

        if acks < WRITE_QUORUM:
            raise HTTPException(
                status_code=503,
                detail=f"Write quorum not met: got {acks}/{WRITE_QUORUM} acks",
            )
        return offset


@app.put("/internal/kv/{table}/{key}")
async def put_item(table: str, key: str, body: PutRequest):
    version = await commit_write("PUT", table, key, body.value)
    return {"status": "created", "shard_id": SHARD_ID, "node_id": NODE_ID, "version": version}


@app.delete("/internal/kv/{table}/{key}")
async def delete_item(table: str, key: str):
    version = await commit_write("DELETE", table, key, None)
    return {"status": "deleted", "shard_id": SHARD_ID, "node_id": NODE_ID, "version": version}


@app.get("/internal/kv/{table}/{key}")
def get_item(table: str, key: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT value, version, deleted FROM kv_records WHERE table_name = ? AND pk = ?",
        (table, key),
    ).fetchone()
    conn.close()
    if not row:
        return {"found": False, "version": 0, "node_id": NODE_ID}
    return {
        "found": row["deleted"] == 0,
        "deleted": row["deleted"] == 1,
        "value": row["value"],
        "version": row["version"],
        "shard_id": SHARD_ID,
        "node_id": NODE_ID,
    }


@app.head("/internal/kv/{table}/{key}")
def exists_item(table: str, key: str):
    res = get_item(table, key)
    if not res["found"]:
        raise HTTPException(status_code=404, detail="Key not found")
    return Response(status_code=200)