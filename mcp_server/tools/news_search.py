"""
News Search Tool — Search recent news for adverse media screening & AML intelligence.
"""

import time
import os
from typing import Any, Dict, List, Optional

from mcp_server.tools.base_tool import MCPTool, ToolCategory, ToolParameter, ToolResult


class NewsSearchTool(MCPTool):
    """Search recent news articles relevant to AML investigations."""

    @property
    def name(self) -> str:
        return "news_search"

    @property
    def description(self) -> str:
        return (
            "Search recent news articles for a given entity, country, or topic. "
            "Useful for adverse media screening, monitoring regulatory changes, "
            "and tracking financial crime developments."
        )

    @property
    def category(self) -> ToolCategory:
        return ToolCategory.NEWS

    @property
    def parameters_schema(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="News search query (entity name, country, topic).",
            ),
            ToolParameter(
                name="max_results",
                type="integer",
                description="Maximum number of news articles to return.",
                required=False,
                default=5,
            ),
            ToolParameter(
                name="time_period",
                type="string",
                description="Time window: 'd' (day), 'w' (week), 'm' (month), 'y' (year).",
                required=False,
                default="m",
                enum=["d", "w", "m", "y"],
            ),
        ]

    async def execute(self, **kwargs) -> ToolResult:
        query: str = kwargs.get("query", "")
        max_results: int = kwargs.get("max_results", 5)
        time_period: str = kwargs.get("time_period", "m")

        if not query:
            return ToolResult(tool_name=self.name, success=False, error="query is required")

        start = time.time()

        # Strategy 1: DuckDuckGo News
        try:
            result = await self._search_ddg_news(query, max_results, time_period)
            result.execution_time_ms = (time.time() - start) * 1000
            return result
        except ImportError:
            pass

        # Strategy 2: SerpAPI Google News
        serpapi_key = os.getenv("SERPAPI_KEY", "")
        if serpapi_key:
            result = await self._search_serpapi_news(query, max_results, serpapi_key)
            result.execution_time_ms = (time.time() - start) * 1000
            return result

        return ToolResult(
            tool_name=self.name,
            success=False,
            error="No news search backend available. Install duckduckgo-search or set SERPAPI_KEY.",
            execution_time_ms=(time.time() - start) * 1000,
        )

    async def _search_ddg_news(self, query: str, max_results: int, time_period: str) -> ToolResult:
        from ddgs import DDGS

        timelimit_map = {"d": "d", "w": "w", "m": "m", "y": "y"}
        timelimit = timelimit_map.get(time_period, "m")

        articles = []
        ddgs = DDGS()
        for r in ddgs.news(query, max_results=max_results, timelimit=timelimit):
            articles.append({
                "title": r.get("title", ""),
                "url": r.get("url", r.get("link", "")),
                "snippet": r.get("body", r.get("excerpt", "")),
                "source": r.get("source", ""),
                "date": r.get("date", ""),
            })

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={"query": query, "articles": articles, "source": "duckduckgo_news"},
            metadata={"result_count": len(articles), "time_period": time_period},
        )

    async def _search_serpapi_news(self, query: str, max_results: int, api_key: str) -> ToolResult:
        import httpx

        params = {
            "q": query,
            "api_key": api_key,
            "engine": "google_news",
            "num": max_results,
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get("https://serpapi.com/search", params=params)
            resp.raise_for_status()
            data = resp.json()

        articles = []
        for r in data.get("news_results", [])[:max_results]:
            articles.append({
                "title": r.get("title", ""),
                "url": r.get("link", ""),
                "snippet": r.get("snippet", ""),
                "source": r.get("source", {}).get("name", ""),
                "date": r.get("date", ""),
            })

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={"query": query, "articles": articles, "source": "serpapi_news"},
            metadata={"result_count": len(articles), "time_period": "all"},
        )
