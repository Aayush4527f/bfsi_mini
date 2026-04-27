"""
MCP Server — FastAPI-based Model Context Protocol server.

Exposes tools via a JSON-RPC style HTTP API that any MCP-compatible
client can call to discover and invoke tools.

Endpoints:
    GET  /tools/list              — list available tools
    POST /tools/call              — invoke a tool
    GET  /health                  — health check
    GET  /tools/list/{category}   — list tools in a category
"""

import asyncio
from typing import Any, Dict, List, Optional

from mcp_server.tool_registry import ToolRegistry, get_tool_registry
from mcp_server.tools.base_tool import ToolCategory, ToolResult


class MCPServer:
    """
    In-process MCP server.

    Can be used directly (no HTTP) or mounted inside a FastAPI app
    for remote access.  The in-process mode is the default for
    the Axiom multi-agent workflow — agents call
    ``server.call_tool(...)`` without network overhead.
    """

    def __init__(self, registry: Optional[ToolRegistry] = None) -> None:
        self.registry = registry or get_tool_registry()

    # ------------------------------------------------------------------
    # MCP protocol methods
    # ------------------------------------------------------------------
    def list_tools(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """MCP tools/list — return schemas of all registered tools."""
        cat = ToolCategory(category) if category else None
        return self.registry.list_tools(category=cat)

    async def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """MCP tools/call — invoke a tool and return its result."""
        result: ToolResult = await self.registry.invoke(name, arguments or {})
        return result.to_dict()

    def call_tool_sync(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Synchronous version of call_tool for non-async callers."""
        result: ToolResult = self.registry.invoke_sync(name, arguments or {})
        return result.to_dict()

    # ------------------------------------------------------------------
    # FastAPI app factory (optional — only if user wants HTTP server)
    # ------------------------------------------------------------------
    def create_app(self):
        """Create a FastAPI application exposing the MCP server over HTTP."""
        try:
            from fastapi import FastAPI
            from pydantic import BaseModel as PydanticBaseModel
        except ImportError:
            raise ImportError(
                "FastAPI is required for HTTP mode. Install it: pip install fastapi uvicorn"
            )

        app = FastAPI(
            title="Axiom MCP Server",
            description="Model Context Protocol server for AML/CFT intelligence tools",
            version="1.0.0",
        )

        class ToolCallRequest(PydanticBaseModel):
            name: str
            arguments: Dict[str, Any] = {}

        @app.get("/health")
        async def health():
            return {"status": "ok", "tools": self.registry.tool_count}

        @app.get("/tools/list")
        async def list_all_tools():
            return {"tools": self.list_tools()}

        @app.get("/tools/list/{category}")
        async def list_tools_by_category(category: str):
            return {"tools": self.list_tools(category=category)}

        @app.post("/tools/call")
        async def call_tool(request: ToolCallRequest):
            result = await self.call_tool(request.name, request.arguments)
            return result

        return app


def create_mcp_server(registry: Optional[ToolRegistry] = None) -> MCPServer:
    """Factory: create an MCP server with the default (or custom) registry."""
    return MCPServer(registry=registry)
