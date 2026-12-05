import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    server_params = StdioServerParameters(command="python", args=["src/mcp_server/server.py"])
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Exposed MCP Tools:", [t.name for t in tools.tools])

            print("1. CREATE:", await session.call_tool("kv_create", {"table": "agent_sandbox", "key": "demo-1", "value": "hello-mcp"}))
            print("2. EXISTS:", await session.call_tool("kv_exists", {"table": "agent_sandbox", "key": "demo-1"}))
            print("3. READ:",   await session.call_tool("kv_read",   {"table": "agent_sandbox", "key": "demo-1"}))
            print("4. UNAUTH:", await session.call_tool("kv_read",   {"table": "ycsb", "key": "user0"}))
            print("5. DELETE:", await session.call_tool("kv_delete", {"table": "agent_sandbox", "key": "demo-1"}))

asyncio.run(main())
