import os
import httpx
from mcp.server.fastmcp import FastMCP

COORDINATOR_URL = os.getenv("COORDINATOR_URL", "http://127.0.0.1:8000")
MCP_API_KEY = os.getenv("MCP_API_KEY", "dev-agent-secret")
ALLOWED_TABLES = set(os.getenv("ALLOWED_TABLES", "agent_sandbox,agent_notes").split(","))

mcp = FastMCP("KV-Store-MCP-Server")


def authorize_and_validate(api_key: str, table: str) -> None:
    if api_key != MCP_API_KEY:
        raise PermissionError("Unauthorized: invalid MCP API key")
    if table not in ALLOWED_TABLES:
        raise PermissionError(f"Access denied: agent is restricted to tables {sorted(ALLOWED_TABLES)}")


@mcp.tool()
async def kv_create(table: str, key: str, value: str, api_key: str = MCP_API_KEY) -> dict:
    """Create or update a key-value pair in an authorized table."""
    authorize_and_validate(api_key, table)
    async with httpx.AsyncClient(timeout=5.0) as client:
        # Auto-ensure sandbox table exists
        await client.post(f"{COORDINATOR_URL}/tables", json={"table_name": table, "partition_key": "pk"})
        resp = await client.post(
            f"{COORDINATOR_URL}/tables/{table}/items",
            json={"key": key, "value": value},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def kv_read(table: str, key: str, api_key: str = MCP_API_KEY) -> dict:
    """Read a value by key from an authorized table."""
    authorize_and_validate(api_key, table)
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{COORDINATOR_URL}/tables/{table}/items/{key}")
        if resp.status_code == 404:
            return {"found": False, "table": table, "key": key}
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def kv_exists(table: str, key: str, api_key: str = MCP_API_KEY) -> dict:
    """Check whether a key exists in an authorized table."""
    authorize_and_validate(api_key, table)
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.head(f"{COORDINATOR_URL}/tables/{table}/items/{key}")
        return {"exists": resp.status_code == 200, "table": table, "key": key}


@mcp.tool()
async def kv_delete(table: str, key: str, api_key: str = MCP_API_KEY) -> dict:
    """Delete a key from an authorized table."""
    authorize_and_validate(api_key, table)
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.delete(f"{COORDINATOR_URL}/tables/{table}/items/{key}")
        if resp.status_code == 404:
            return {"status": "not_found", "table": table, "key": key}
        resp.raise_for_status()
        return resp.json()


if __name__ == "__main__":
    mcp.run()