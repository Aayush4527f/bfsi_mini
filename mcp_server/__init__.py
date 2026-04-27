"""
# MCP (Model Context Protocol) Server for Axiom.

Provides a modular, extensible tool server that agents can query for:
- Web search (high-risk jurisdictions, latest news, regulatory updates)
- Sanctions & watchlist lookups
- News & adverse media screening
- Regulatory intelligence

Architecture:
    mcp_server/
    ├── server.py          — FastAPI-based MCP server
    ├── tool_registry.py   — Dynamic tool registration & discovery
    ├── tools/             — Pluggable tool implementations
    │   ├── base_tool.py   — Abstract base for all MCP tools
    │   ├── web_search.py  — Web search via DuckDuckGo / SerpAPI
    │   ├── news_search.py — News & adverse media search
    │   ├── jurisdiction_risk.py — FATF / high-risk jurisdiction lookup
    │   └── sanctions_screening.py — Sanctions list screening
    └── client.py          — MCP client used by agents
"""
