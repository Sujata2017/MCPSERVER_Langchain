# weather.py
from __future__ import annotations
import os, json, sys, traceback
from typing import Any, Dict, List, Optional

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather")

def _get_tavily():
    """Lazy import to avoid crashing server at startup if package/key missing."""
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise RuntimeError("TAVILY_API_KEY is not set.")
    try:
        from tavily import TavilyClient  # type: ignore
    except Exception as e:
        raise RuntimeError("tavily-python is not installed. pip install tavily-python") from e
    return TavilyClient(api_key=api_key)

def _safe_sources(results: Optional[List[dict]]) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    if not results:
        return out
    for r in results[:5]:
        out.append({"title": r.get("title", "") or "", "url": r.get("url", "") or ""})
    return out

@mcp.tool()
def get_realtime_weather(location: str) -> Dict[str, Any]:
    """
    Real-time weather summary for a given location using Tavily Search.
    Returns: {"summary": str, "sources": [{"title","url"}, ...]}
    """
    try:
        client = _get_tavily()
        query = f"current weather in {location}"
        resp = client.search(
            query,
            search_depth="advanced",
            include_answer=True,
            include_images=False,
            max_results=8,
            auto_parameters=True,
        )
        return {
            "summary": (resp.get("answer") or "").strip(),
            "sources": _safe_sources(resp.get("results")),
        }
    except Exception as e:
        # Do NOT crash the server; return an error payload
        return {
            "error": str(e),
            "hint": "Ensure tavily-python is installed and TAVILY_API_KEY is set.",
            "trace": traceback.format_exc(limit=1),
        }

if __name__ == "__main__":
    # stdout is used for protocol; write any early diagnostics to stderr
    print("[Weather] starting (stdio)…", file=sys.stderr)
    mcp.run(transport="stdio")
