"""
Base Tool — Abstract interface that every MCP tool must implement.

To add a new tool:
1. Create a new file in mcp_server/tools/
2. Subclass MCPTool
3. Implement name, description, parameters_schema, and execute()
4. Register it in tool_registry.py  (or use auto-discovery)
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class ToolCategory(str, Enum):
    """Categories for grouping tools."""
    WEB_SEARCH = "web_search"
    NEWS = "news"
    SANCTIONS = "sanctions"
    JURISDICTION = "jurisdiction"
    REGULATORY = "regulatory"
    ADVERSE_MEDIA = "adverse_media"
    PEP = "pep"
    CUSTOM = "custom"


@dataclass
class ToolParameter:
    """Schema for a single tool parameter."""
    name: str
    type: str  # string, integer, boolean, array, object
    description: str
    required: bool = True
    default: Any = None
    enum: Optional[List[str]] = None


@dataclass
class ToolResult:
    """Standardised result returned by every tool."""
    tool_name: str
    success: bool
    data: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    execution_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat(),
            "execution_time_ms": self.execution_time_ms,
        }


class MCPTool(ABC):
    """Abstract base class for all MCP tools."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique tool identifier (snake_case)."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description shown during tool discovery."""
        ...

    @property
    @abstractmethod
    def category(self) -> ToolCategory:
        """Category this tool belongs to."""
        ...

    @property
    @abstractmethod
    def parameters_schema(self) -> List[ToolParameter]:
        """List of parameters the tool accepts."""
        ...

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """Run the tool with the given parameters and return a ToolResult."""
        ...

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------
    def to_schema_dict(self) -> Dict[str, Any]:
        """Return an MCP-compatible JSON schema for this tool."""
        properties: Dict[str, Any] = {}
        required: List[str] = []
        for p in self.parameters_schema:
            prop: Dict[str, Any] = {"type": p.type, "description": p.description}
            if p.enum:
                prop["enum"] = p.enum
            if p.default is not None:
                prop["default"] = p.default
            properties[p.name] = prop
            if p.required:
                required.append(p.name)

        return {
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "inputSchema": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        }
