import os
import sqlite3
import asyncio
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

SHARD_ID = os.getenv("SHARD_ID", "shard-1")
SHARD_HOST = os.getenv("SHARD_HOST", "127.0.0.1")
SHARD_PORT = int(os.getenv("SHARD_PORT", "8001"))
COORDINATOR_URL = os.getenv("COORDINATOR_URL", "http://127.0.0.1:8000")
DB_PATH = os.getenv("DB_PATH", f"/tmp/{SHARD_ID}.db")

db_conn: sqlite3.Connection | None = None


def init_db():
    global db_conn
    db_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    db_conn.execute("PRAGMA journal_mode=WAL;")
    db_conn.execute("PRAGMA synchronous=NORMAL;")
    db_conn.execute(
        """
        CREATE TABLE IF NOT EXISTS kv_records (
            table_name TEXT NOT NULL,
            pk TEXT NOT NULL,
            value TEXT NOT NULL,
            PRIMARY KEY (table_name, pk)
        )
        """
    )
    db_conn.commit()


async def register_with_coordinator():
    payload = {
        "shard_id": SHARD_ID,
        "address": f"http://{SHARD_HOST}:{SHARD_PORT}",
    }
    for attempt in range(1, 16):
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.post(
                    f"{COORDINATOR_URL}/cluster/shards/register", json=payload
                )
                if resp.status_code == 200:
                    print(f"[{SHARD_ID}] Registered with Coordinator at {COORDINATOR_URL}")
                    return
        except Exception as exc:
            print(f"[{SHARD_ID}] Waiting for Coordinator (attempt {attempt}/15): {exc}")
        await asyncio.sleep(2)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    asyncio.create_task(register_with_coordinator())
    yield
    if db_conn:
        db_conn.close()


app = FastAPI(title=f"KV Shard ({SHARD_ID})", lifespan=lifespan)


class PutRequest(BaseModel):
    value: str


@app.get("/health")
def health():
    return {"status": "ok", "shard_id": SHARD_ID}


@app.put("/internal/kv/{table}/{key}")
def put_item(table: str, key: str, body: PutRequest):
    db_conn.execute(
        "INSERT OR REPLACE INTO kv_records (table_name, pk, value) VALUES (?, ?, ?)",
        (table, key, body.value),
    )
    db_conn.commit()
    return {"status": "created", "shard_id": SHARD_ID, "table": table, "key": key}


@app.get("/internal/kv/{table}/{key}")
def get_item(table: str, key: str):
    row = db_conn.execute(
        "SELECT value FROM kv_records WHERE table_name = ? AND pk = ?",
        (table, key),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Key not found")
    return {"shard_id": SHARD_ID, "table": table, "key": key, "value": row[0]}


@app.head("/internal/kv/{table}/{key}")
def exists_item(table: str, key: str):
    row = db_conn.execute(
        "SELECT 1 FROM kv_records WHERE table_name = ? AND pk = ?",
        (table, key),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Key not found")
    return Response(status_code=200)


@app.delete("/internal/kv/{table}/{key}")
def delete_item(table: str, key: str):
    cur = db_conn.execute(
        "DELETE FROM kv_records WHERE table_name = ? AND pk = ?",
        (table, key),
    )
    db_conn.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Key not found")
    return {"status": "deleted", "shard_id": SHARD_ID, "table": table, "key": key}