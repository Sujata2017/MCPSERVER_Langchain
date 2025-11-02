# client.py
import asyncio
import os
import sys
from typing import Dict, Any

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEATHER_PATH = os.path.join(BASE_DIR, "weather.py")
TRAVEL_PATH  = os.path.join(BASE_DIR, "travelagent.py")

SYSTEM_PROMPT = (
    "You are a helpful assistant. Use tools when useful. "
    "If a tool returns 'sources', include the URLs in your answer."
)

async def main() -> None:
    print(f"[INFO] OPENAI_API_KEY set? {'yes' if os.getenv('OPENAI_API_KEY') else 'no'}")
    print(f"[INFO] TAVILY_API_KEY set? {'yes' if os.getenv('TAVILY_API_KEY') else 'no'}")

    server_conns: Dict[str, Dict[str, Any]] = {
        "weather_service": {"transport": "stdio", "command": sys.executable, "args": [WEATHER_PATH]},
        "travel_service":  {"transport": "stdio", "command": sys.executable, "args": [TRAVEL_PATH]},
    }

    # 1) Create the client (NOT a context manager)
    client = MultiServerMCPClient(server_conns)

    # 2) Let the adapter start both servers and keep their sessions open
    print("[INFO] Loading MCP tools from all servers …")
    tools = await client.get_tools()   # <-- sessions stay alive under-the-hood
    print(f"[OK] Loaded {len(tools)} tool(s).")

    # 3) Build agent (modern Agents API)
    llm = ChatOpenAI(model="gpt-4o-mini")
    agent = create_agent(model=llm, tools=tools, system_prompt=SYSTEM_PROMPT)

    # 4) Example calls
    print("\n>>> Asking for weather in Kolkata")
    res1 = await agent.ainvoke({
        "messages": [{"role": "user", "content": "What's the current weather in Kolkata? Include links."}]
    })
    print(res1.get("output", res1))

    print("\n>>> Asking for historical overview of Hampi")
    res2 = await agent.ainvoke({
        "messages": [{"role": "user", "content": "Brief historical overview of Hampi with ~5 key dates and landmark names."}]
    })
    print(res2.get("output", res2))

if __name__ == "__main__":
    asyncio.run(main())
