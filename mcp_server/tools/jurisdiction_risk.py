"""
Jurisdiction Risk Tool — FATF high-risk & increased-monitoring jurisdiction lookup.

Combines a built-in FATF list with live web search so the agent always has
access to the most current data.
"""

import time
from typing import Any, Dict, List, Optional

from mcp_server.tools.base_tool import MCPTool, ToolCategory, ToolParameter, ToolResult


# ── Static FATF data (updated periodically) ──────────────────────────
# Source: https://www.fatf-gafi.org/en/countries/black-and-grey-lists.html

FATF_HIGH_RISK_CALL_TO_ACTION = {
    "KP": {"name": "North Korea (DPRK)", "status": "black_list"},
    "IR": {"name": "Iran", "status": "black_list"},
    "MM": {"name": "Myanmar", "status": "black_list"},
}

FATF_INCREASED_MONITORING = {
    "BF": {"name": "Burkina Faso", "added": "2021-02"},
    "CM": {"name": "Cameroon", "added": "2023-10"},
    "CD": {"name": "Congo (DRC)", "added": "2023-10"},
    "HR": {"name": "Croatia", "added": "2023-06"},
    "HT": {"name": "Haiti", "added": "2020-10"},
    "KE": {"name": "Kenya", "added": "2024-02"},
    "ML": {"name": "Mali", "added": "2021-10"},
    "MZ": {"name": "Mozambique", "added": "2023-10"},
    "NG": {"name": "Nigeria", "added": "2023-02"},
    "PH": {"name": "Philippines", "added": "2021-06"},
    "SN": {"name": "Senegal", "added": "2024-02"},
    "ZA": {"name": "South Africa", "added": "2023-02"},
    "SS": {"name": "South Sudan", "added": "2023-06"},
    "SY": {"name": "Syria", "added": "2010-02"},
    "TZ": {"name": "Tanzania", "added": "2022-10"},
    "VN": {"name": "Vietnam", "added": "2023-06"},
    "YE": {"name": "Yemen", "added": "2010-02"},
    "VE": {"name": "Venezuela", "added": "2024-10"},
    "MC": {"name": "Monaco", "added": "2024-10"},
    "AL": {"name": "Albania", "added": "2020-02"},
    "KY": {"name": "Cayman Islands", "added": "2024-02"},
    "JM": {"name": "Jamaica", "added": "2020-02"},
    "JO": {"name": "Jordan", "added": "2022-10"},
    "PA": {"name": "Panama", "added": "2019-06"},
    "TR": {"name": "Turkey", "added": "2021-10"},
    "AE": {"name": "United Arab Emirates", "added": "2022-03"},
}

# Common alternative codes / names → ISO mapping
COUNTRY_ALIASES: Dict[str, str] = {
    "NK": "KP", "NORTH KOREA": "KP", "DPRK": "KP",
    "IRAN": "IR", "MYANMAR": "MM", "BURMA": "MM",
    "SYRIA": "SY", "CAYMAN ISLANDS": "KY", "CAYMAN": "KY",
    "PANAMA": "PA", "JAMAICA": "JM", "PHILIPPINES": "PH",
    "TURKEY": "TR", "NIGERIA": "NG", "SOUTH AFRICA": "ZA",
    "YEMEN": "YE", "HAITI": "HT", "VENEZUELA": "VE",
    "UAE": "AE", "UNITED ARAB EMIRATES": "AE",
    "ALBANIA": "AL", "JORDAN": "JO", "MONACO": "MC",
    "VIETNAM": "VN", "KENYA": "KE", "MALI": "ML",
    "CROATIA": "HR", "SENEGAL": "SN",
    "VG": "VG", "BRITISH VIRGIN ISLANDS": "VG", "BVI": "VG",
    "AF": "AF", "AFGHANISTAN": "AF",
}


def _normalise_code(raw: str) -> str:
    """Resolve a country name / alias to a 2-letter ISO code."""
    upper = raw.strip().upper()
    if upper in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[upper]
    if len(upper) == 2:
        return upper
    return upper


class JurisdictionRiskTool(MCPTool):
    """Look up FATF and other high-risk jurisdiction classifications."""

    @property
    def name(self) -> str:
        return "jurisdiction_risk_lookup"

    @property
    def description(self) -> str:
        return (
            "Check whether a country/jurisdiction is on the FATF black or grey list "
            "(high-risk or increased monitoring). Returns risk level, listing date, "
            "and optionally fetches live updates from the web."
        )

    @property
    def category(self) -> ToolCategory:
        return ToolCategory.JURISDICTION

    @property
    def parameters_schema(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="countries",
                type="array",
                description="List of ISO-3166 alpha-2 country codes or country names to check.",
            ),
            ToolParameter(
                name="include_web_search",
                type="boolean",
                description="Also perform a live web search for the latest FATF updates.",
                required=False,
                default=False,
            ),
        ]

    async def execute(self, **kwargs) -> ToolResult:
        raw_countries: List[str] = kwargs.get("countries", [])
        include_web: bool = kwargs.get("include_web_search", False)

        if not raw_countries:
            return ToolResult(tool_name=self.name, success=False, error="countries list is required")

        start = time.time()
        assessments: List[Dict[str, Any]] = []

        for raw in raw_countries:
            code = _normalise_code(raw)
            assessment: Dict[str, Any] = {
                "input": raw,
                "iso_code": code,
                "risk_level": "standard",
                "fatf_status": "not_listed",
                "details": None,
            }

            if code in FATF_HIGH_RISK_CALL_TO_ACTION:
                info = FATF_HIGH_RISK_CALL_TO_ACTION[code]
                assessment.update({
                    "risk_level": "critical",
                    "fatf_status": "high_risk_call_to_action",
                    "details": info,
                })
            elif code in FATF_INCREASED_MONITORING:
                info = FATF_INCREASED_MONITORING[code]
                assessment.update({
                    "risk_level": "high",
                    "fatf_status": "increased_monitoring",
                    "details": info,
                })
            assessments.append(assessment)

        # Optionally augment with live search
        web_results = None
        if include_web:
            try:
                from mcp_server.tools.web_search import WebSearchTool
                web_tool = WebSearchTool()
                query = "FATF high-risk jurisdictions grey list latest update 2025 2026"
                web_result = await web_tool.execute(query=query, max_results=3)
                if web_result.success:
                    web_results = web_result.data
            except Exception:
                web_results = {"note": "Live web search unavailable"}

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={
                "assessments": assessments,
                "web_updates": web_results,
                "high_risk_count": sum(1 for a in assessments if a["risk_level"] in ("critical", "high")),
            },
            metadata={"countries_checked": len(assessments)},
            execution_time_ms=(time.time() - start) * 1000,
        )
