"""
MCP Client — The interface agents use to discover and call MCP tools.

Two modes:
  • **In-process** (default) — directly calls the MCPServer in the same process.
    Zero network overhead, ideal for single-machine multi-agent workflows.
  • **Remote** — calls an HTTP MCP server (e.g. running via FastAPI/uvicorn).
    Useful when the MCP server runs as a separate micro-service.

Usage inside an agent::

    from mcp_server.client import MCPClient

    client = MCPClient()                       # in-process mode
    result = client.call_tool("web_search", {"query": "FATF grey list 2026"})
    print(result["data"]["results"])
"""

import asyncio
from typing import Any, Dict, List, Optional

from mcp_server.server import MCPServer, create_mcp_server


class MCPClient:
    """
    Unified MCP client used by all agents.

    Parameters
    ----------
    server : MCPServer, optional
        An in-process MCP server to use directly.  If *None*, one is
        created automatically with all default tools.
    remote_url : str, optional
        Base URL of a remote MCP server (e.g. ``http://localhost:8100``).
        When set, the client makes HTTP requests instead of in-process calls.
    """

    def __init__(
        self,
        server: Optional[MCPServer] = None,
        remote_url: Optional[str] = None,
    ) -> None:
        self.remote_url = remote_url
        self._server = server if not remote_url else None

        if not remote_url and not server:
            self._server = create_mcp_server()

    # ------------------------------------------------------------------
    # Tool discovery
    # ------------------------------------------------------------------
    def list_tools(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """List available tools (schema + description)."""
        if self.remote_url:
            return self._list_tools_remote(category)
        return self._server.list_tools(category)

    # ------------------------------------------------------------------
    # Tool invocation  (sync)
    # ------------------------------------------------------------------
    def call_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Invoke a tool and return its result dict.

        This is the primary method agents should call.
        """
        if self.remote_url:
            return self._call_tool_remote(tool_name, arguments or {})
        return self._server.call_tool_sync(tool_name, arguments or {})

    # ------------------------------------------------------------------
    # Async invocation (for async agents / workflows)
    # ------------------------------------------------------------------
    async def call_tool_async(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Async version of call_tool."""
        if self.remote_url:
            return await self._call_tool_remote_async(tool_name, arguments or {})
        return await self._server.call_tool(tool_name, arguments or {})

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------
    def web_search(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """Shortcut: perform a web search."""
        return self.call_tool("web_search", {"query": query, "max_results": max_results})

    def news_search(self, query: str, max_results: int = 5, time_period: str = "m") -> Dict[str, Any]:
        """Shortcut: search recent news."""
        return self.call_tool("news_search", {
            "query": query, "max_results": max_results, "time_period": time_period,
        })

    def check_jurisdiction_risk(self, countries: List[str], include_web: bool = False) -> Dict[str, Any]:
        """Shortcut: check jurisdiction risk for a list of countries."""
        return self.call_tool("jurisdiction_risk_lookup", {
            "countries": countries, "include_web_search": include_web,
        })

    def screen_sanctions(self, entities: List[str], lists: Optional[List[str]] = None) -> Dict[str, Any]:
        """Shortcut: screen entities against sanctions lists."""
        return self.call_tool("sanctions_screening", {
            "entities": entities, "lists": lists or ["all"],
        })

    # ------------------------------------------------------------------
    # Remote helpers
    # ------------------------------------------------------------------
    def _list_tools_remote(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        import httpx

        url = f"{self.remote_url}/tools/list"
        if category:
            url = f"{self.remote_url}/tools/list/{category}"
        resp = httpx.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json().get("tools", [])

    def _call_tool_remote(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        import httpx

        resp = httpx.post(
            f"{self.remote_url}/tools/call",
            json={"name": tool_name, "arguments": arguments},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    async def _call_tool_remote_async(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        import httpx

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{self.remote_url}/tools/call",
                json={"name": tool_name, "arguments": arguments},
            )
            resp.raise_for_status()
            return resp.json()
