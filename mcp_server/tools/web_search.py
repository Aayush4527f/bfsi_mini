"""
Web Search Tool — General-purpose web search via DuckDuckGo.

Falls back to a simple requests+BeautifulSoup scraper when the
duckduckgo-search library is available, making it dependency-light.
"""

import time
import os
from typing import Any, Dict, List, Optional

from mcp_server.tools.base_tool import MCPTool, ToolCategory, ToolParameter, ToolResult


class WebSearchTool(MCPTool):
    """General web search via DuckDuckGo (no API key needed) or SerpAPI."""

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return (
            "Search the web for any query. Useful for finding current information "
            "about entities, jurisdictions, regulations, and financial crime news."
        )

    @property
    def category(self) -> ToolCategory:
        return ToolCategory.WEB_SEARCH

    @property
    def parameters_schema(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="The search query string.",
            ),
            ToolParameter(
                name="max_results",
                type="integer",
                description="Maximum number of results to return.",
                required=False,
                default=5,
            ),
            ToolParameter(
                name="region",
                type="string",
                description="Region code for localised results (e.g. 'us-en', 'uk-en').",
                required=False,
                default="wt-wt",
            ),
        ]

    async def execute(self, **kwargs) -> ToolResult:
        query: str = kwargs.get("query", "")
        max_results: int = kwargs.get("max_results", 5)
        region: str = kwargs.get("region", "wt-wt")

        if not query:
            return ToolResult(tool_name=self.name, success=False, error="query is required")

        start = time.time()

        # --- Strategy 1: SerpAPI (if key available) ---
        serpapi_key = os.getenv("SERPAPI_KEY", "")
        if serpapi_key:
            result = await self._search_serpapi(query, max_results, serpapi_key)
            result.execution_time_ms = (time.time() - start) * 1000
            return result

        # --- Strategy 2: duckduckgo-search library ---
        try:
            result = await self._search_ddg(query, max_results, region)
            result.execution_time_ms = (time.time() - start) * 1000
            return result
        except ImportError:
            pass

        # --- Strategy 3: requests fallback ---
        try:
            result = await self._search_requests_fallback(query, max_results)
            result.execution_time_ms = (time.time() - start) * 1000
            return result
        except Exception as e:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"All search strategies failed: {e}",
                execution_time_ms=(time.time() - start) * 1000,
            )

    # ------------------------------------------------------------------
    # Search back-ends
    # ------------------------------------------------------------------
    async def _search_ddg(self, query: str, max_results: int, region: str) -> ToolResult:
        from ddgs import DDGS

        results = []
        ddgs = DDGS()
        for r in ddgs.text(query, region=region, max_results=max_results):
            results.append({
                "title": r.get("title", ""),
                "url": r.get("href", r.get("link", "")),
                "snippet": r.get("body", r.get("snippet", "")),
            })

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={"query": query, "results": results, "source": "duckduckgo"},
            metadata={"result_count": len(results)},
        )

    async def _search_serpapi(self, query: str, max_results: int, api_key: str) -> ToolResult:
        import httpx

        params = {
            "q": query,
            "api_key": api_key,
            "engine": "google",
            "num": max_results,
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get("https://serpapi.com/search", params=params)
            resp.raise_for_status()
            data = resp.json()

        results = []
        for r in data.get("organic_results", [])[:max_results]:
            results.append({
                "title": r.get("title", ""),
                "url": r.get("link", ""),
                "snippet": r.get("snippet", ""),
            })

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={"query": query, "results": results, "source": "serpapi"},
            metadata={"result_count": len(results)},
        )

    async def _search_requests_fallback(self, query: str, max_results: int) -> ToolResult:
        """Lightweight fallback using httpx + HTML parsing."""
        import httpx
        from urllib.parse import quote_plus

        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        headers = {"User-Agent": "Mozilla/5.0 (Axiom Research Bot)"}

        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()

        # Very simple parsing — pull out <a class="result__a">
        results = []
        body = resp.text
        idx = 0
        while len(results) < max_results:
            marker = 'class="result__a"'
            pos = body.find(marker, idx)
            if pos == -1:
                break
            href_start = body.rfind('href="', max(0, pos - 200), pos)
            if href_start == -1:
                idx = pos + len(marker)
                continue
            href_start += 6
            href_end = body.find('"', href_start)
            href = body[href_start:href_end]

            tag_end = body.find('>', pos)
            close_tag = body.find('</a>', tag_end)
            title = body[tag_end + 1:close_tag].strip() if close_tag > tag_end else ""

            # Snippet
            snippet_marker = 'class="result__snippet"'
            snip_pos = body.find(snippet_marker, close_tag)
            snippet = ""
            if snip_pos != -1:
                snip_start = body.find('>', snip_pos) + 1
                snip_end = body.find('</a>', snip_start)
                if snip_end == -1:
                    snip_end = body.find('</td>', snip_start)
                snippet = body[snip_start:snip_end].strip() if snip_end > snip_start else ""

            results.append({"title": title, "url": href, "snippet": snippet})
            idx = close_tag + 4 if close_tag > 0 else pos + len(marker)

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={"query": query, "results": results, "source": "ddg_html_fallback"},
            metadata={"result_count": len(results)},
        )
