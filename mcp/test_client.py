"""Smoke test for robox_mcp.py over real stdio MCP."""
import asyncio, sys, json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main(calls):
    params = StdioServerParameters(command=sys.executable, args=[r"C:\RoboxKit\mcp\robox_mcp.py"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            print("server:", init.server_info.name, "| instructions:", (init.instructions or "")[:80])
            tools = await s.list_tools(); print("tools:", [t.name for t in tools.tools])
            prompts = await s.list_prompts(); print("prompts:", [p.name for p in prompts.prompts])
            for name, args in calls:
                res = await s.call_tool(name, args)
                for c in res.content:
                    if c.type == "text": print(f"[{name}]", c.text[:700])
                    else:
                        import base64, os
                        n = len([f for f in os.listdir('.') if f.startswith('_img')])
                        fn = f"_img{n}.jpg"; open(fn, "wb").write(base64.b64decode(c.data)); print(f"[{name}] image -> {fn}")
asyncio.run(main(json.loads(sys.argv[1]) if len(sys.argv) > 1 else []))
