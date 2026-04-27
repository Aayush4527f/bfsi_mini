"""
Tool Registry — Dynamic registration, discovery, and invocation of MCP tools.

The registry is the central brain of the MCP server. It:
  • Auto-discovers tools from mcp_server/tools/
  • Provides tool schema listing for MCP clients
  • Routes tool calls to the correct implementation
  • Supports hot-loading of new tools at runtime
"""

import asyncio
import importlib
import inspect
import pkgutil
from typing import Any, Dict, List, Optional, Type

from mcp_server.tools.base_tool import MCPTool, ToolCategory, ToolResult


class ToolRegistry:
    """Central registry for all MCP tools."""

    def __init__(self) -> None:
        self._tools: Dict[str, MCPTool] = {}

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------
    def register(self, tool: MCPTool) -> None:
        """Register a single tool instance."""
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered")
        self._tools[tool.name] = tool

    def register_many(self, tools: List[MCPTool]) -> None:
        """Register multiple tools at once."""
        for t in tools:
            self.register(t)

    def unregister(self, tool_name: str) -> None:
        """Remove a tool from the registry."""
        self._tools.pop(tool_name, None)

    # ------------------------------------------------------------------
    # Auto-discovery
    # ------------------------------------------------------------------
    def auto_discover(self) -> int:
        """
        Scan mcp_server.tools.* and register every MCPTool subclass found.
        Returns the number of newly registered tools.
        """
        import mcp_server.tools as tools_pkg

        count = 0
        for _importer, mod_name, _is_pkg in pkgutil.iter_modules(tools_pkg.__path__):
            if mod_name.startswith("_") or mod_name == "base_tool":
                continue
            module = importlib.import_module(f"mcp_server.tools.{mod_name}")
            for _attr_name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, MCPTool) and obj is not MCPTool:
                    try:
                        instance = obj()
                        if instance.name not in self._tools:
                            self.register(instance)
                            count += 1
                    except Exception:
                        pass  # skip tools that fail to instantiate
        return count

    # ------------------------------------------------------------------
    # Discovery / listing
    # ------------------------------------------------------------------
    def list_tools(self, category: Optional[ToolCategory] = None) -> List[Dict[str, Any]]:
        """Return MCP-compatible schema list for all (or filtered) tools."""
        tools = self._tools.values()
        if category:
            tools = [t for t in tools if t.category == category]
        return [t.to_schema_dict() for t in tools]

    def get_tool(self, name: str) -> Optional[MCPTool]:
        """Retrieve a tool instance by name."""
        return self._tools.get(name)

    @property
    def tool_names(self) -> List[str]:
        return list(self._tools.keys())

    @property
    def tool_count(self) -> int:
        return len(self._tools)

    # ------------------------------------------------------------------
    # Invocation
    # ------------------------------------------------------------------
    async def invoke(self, tool_name: str, arguments: Dict[str, Any]) -> ToolResult:
        """Invoke a tool by name with the given arguments."""
        tool = self._tools.get(tool_name)
        if not tool:
            return ToolResult(
                tool_name=tool_name,
                success=False,
                error=f"Tool '{tool_name}' not found. Available: {self.tool_names}",
            )
        try:
            return await tool.execute(**arguments)
        except Exception as e:
            return ToolResult(
                tool_name=tool_name,
                success=False,
                error=f"Tool execution failed: {e}",
            )

    def invoke_sync(self, tool_name: str, arguments: Dict[str, Any]) -> ToolResult:
        """Synchronous wrapper around invoke() for non-async callers."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # We're inside an existing event loop (e.g. Jupyter) — use nest_asyncio or thread
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, self.invoke(tool_name, arguments))
                return future.result()
        else:
            return asyncio.run(self.invoke(tool_name, arguments))


# ── Global singleton ──────────────────────────────────────────────────
_global_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """Get or create the global tool registry with all default tools."""
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
        _global_registry.auto_discover()
    return _global_registry
