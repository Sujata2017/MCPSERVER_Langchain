# travelagent.py
from __future__ import annotations
import os, sys, traceback
from typing import Any, Dict, List, Optional
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("TravelAgent")

def _get_tavily():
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
    for r in results[:8]:
        out.append({"title": r.get("title", "") or "", "url": r.get("url", "") or ""})
    return out

@mcp.tool()
def get_historical_overview(location: str) -> Dict[str, Any]:
    """
    Historical overview for a place: overview, short timeline, landmarks, sources.
    """
    try:
        client = _get_tavily()
        resp = client.search(
            f"brief history of {location} key historical periods important events timeline top landmarks",
            search_depth="advanced",
            include_answer=True,
            max_results=10,
            include_images=False,
            auto_parameters=True,
        )
        overview = (resp.get("answer") or "").strip()
        # second pass to tease out timeline/landmarks
        second = client.search(
            f"{location} historical timeline major dates AND top landmarks list",
            search_depth="basic",
            include_answer=True,
            max_results=6,
            auto_parameters=True,
        )
        timeline, landmarks = [], []
        if second.get("answer"):
            for line in (l.strip("•- ") for l in second["answer"].splitlines() if l.strip()):
                low = line.lower()
                if any(k in low for k in ["century", "bc", "bce", "ad", "ce", "founded", "independence", "war", "treaty", "dynasty"]):
                    timeline.append(line)
                elif any(k in low for k in ["temple", "fort", "palace", "museum", "cathedral", "monument", "site", "unesco"]):
                    landmarks.append(line)

        return {
            "place": location,
            "overview": overview,
            "timeline": timeline[:8],
            "landmarks": landmarks[:8],
            "sources": _safe_sources(resp.get("results")),
        }
    except Exception as e:
        return {
            "error": str(e),
            "hint": "Ensure tavily-python is installed and TAVILY_API_KEY is set.",
            "trace": traceback.format_exc(limit=1),
        }

if __name__ == "__main__":
    print("[TravelAgent] starting (stdio)…", file=sys.stderr)
    mcp.run(transport="stdio")
