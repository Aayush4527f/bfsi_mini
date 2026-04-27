"""
Sanctions Screening Tool — Check entities against sanctions lists via web search.

Performs live screening by querying public sanctions databases and web sources.
"""

import time
import os
from typing import Any, Dict, List, Optional

from mcp_server.tools.base_tool import MCPTool, ToolCategory, ToolParameter, ToolResult


# Known sanctions list endpoints (public / open data)
OFAC_SEARCH_URL = "https://sanctionssearch.ofac.treas.gov/"
UN_SANCTIONS_URL = "https://www.un.org/securitycouncil/sanctions/information"
EU_SANCTIONS_URL = "https://www.sanctionsmap.eu/"


class SanctionsScreeningTool(MCPTool):
    """Screen entity names against global sanctions lists."""

    @property
    def name(self) -> str:
        return "sanctions_screening"

    @property
    def description(self) -> str:
        return (
            "Screen one or more entity names against global sanctions lists "
            "(OFAC SDN, UN Security Council, EU). Uses web search to find "
            "potential matches and relevant alerts."
        )

    @property
    def category(self) -> ToolCategory:
        return ToolCategory.SANCTIONS

    @property
    def parameters_schema(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="entities",
                type="array",
                description="List of entity names (persons or organisations) to screen.",
            ),
            ToolParameter(
                name="lists",
                type="array",
                description="Which lists to check: 'ofac', 'un', 'eu', 'all'.",
                required=False,
                default=["all"],
                enum=["ofac", "un", "eu", "all"],
            ),
        ]

    async def execute(self, **kwargs) -> ToolResult:
        entities: List[str] = kwargs.get("entities", [])
        lists: List[str] = kwargs.get("lists", ["all"])

        if not entities:
            return ToolResult(tool_name=self.name, success=False, error="entities list is required")

        start = time.time()
        screening_results: List[Dict[str, Any]] = []

        for entity in entities:
            result = await self._screen_entity(entity, lists)
            screening_results.append(result)

        total_hits = sum(r.get("total_hits", 0) for r in screening_results)

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={
                "screening_results": screening_results,
                "total_entities": len(entities),
                "total_hits": total_hits,
            },
            metadata={"lists_checked": lists},
            execution_time_ms=(time.time() - start) * 1000,
        )

    async def _screen_entity(self, entity: str, lists: List[str]) -> Dict[str, Any]:
        """Screen a single entity by web-searching sanctions databases."""
        check_all = "all" in lists
        findings: List[Dict[str, Any]] = []

        # Use web search to find sanctions mentions
        try:
            from mcp_server.tools.web_search import WebSearchTool
            search = WebSearchTool()

            queries = []
            if check_all or "ofac" in lists:
                queries.append(f'"{entity}" OFAC SDN sanctions list')
            if check_all or "un" in lists:
                queries.append(f'"{entity}" UN Security Council sanctions')
            if check_all or "eu" in lists:
                queries.append(f'"{entity}" EU sanctions list')

            for q in queries:
                result = await search.execute(query=q, max_results=3)
                if result.success and result.data:
                    for r in result.data.get("results", []):
                        findings.append({
                            "query": q,
                            "title": r.get("title", ""),
                            "url": r.get("url", ""),
                            "snippet": r.get("snippet", ""),
                        })

        except Exception as e:
            return {
                "entity": entity,
                "status": "error",
                "error": str(e),
                "findings": [],
                "total_hits": 0,
            }

        # Simple relevance filter — check if entity name appears in results
        relevant = [
            f for f in findings
            if entity.lower() in f.get("snippet", "").lower()
            or entity.lower() in f.get("title", "").lower()
        ]

        return {
            "entity": entity,
            "status": "potential_match" if relevant else "no_match",
            "findings": relevant if relevant else findings[:2],  # return top results anyway
            "total_hits": len(relevant),
        }
