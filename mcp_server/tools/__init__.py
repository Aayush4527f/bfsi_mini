"""MCP Tools package — all pluggable tools live here."""

from mcp_server.tools.base_tool import MCPTool, ToolCategory, ToolParameter, ToolResult
from mcp_server.tools.web_search import WebSearchTool
from mcp_server.tools.news_search import NewsSearchTool
from mcp_server.tools.jurisdiction_risk import JurisdictionRiskTool
from mcp_server.tools.sanctions_screening import SanctionsScreeningTool
from mcp_server.tools.sar_validation import SARValidationTool

__all__ = [
    "MCPTool",
    "ToolCategory",
    "ToolParameter",
    "ToolResult",
    "WebSearchTool",
    "NewsSearchTool",
    "JurisdictionRiskTool",
    "SanctionsScreeningTool",
    "SARValidationTool",
]
