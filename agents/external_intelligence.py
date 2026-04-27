"""
External Intelligence Agent with MCP Integration.

Enriches SAR narratives with external risk intelligence using the
Model Context Protocol (MCP) — an open standard for secure, tool-agnostic AI integration.

Key features:
- Standardized tool discovery & invocation via MCP servers
- Context-driven intelligence retrieval (sanctions, news, advisories)
- Dynamic source selection at runtime
- **Live web search** for high-risk jurisdictions and latest news
- **Modular tools** via mcp_server.client.MCPClient
"""

from typing import Any, Dict, List, Optional
from utils.helpers import extract_json_from_text
from datetime import datetime
from dataclasses import dataclass, field
import json
import logging

from core.base_agent import BaseAgent, AgentOutput
from core.llm_client import LLMResponse
from config.settings import AgentConfig
from config.prompt_loader import get_prompt, render_prompt
from data.schemas import CaseData, RiskLevel

logger = logging.getLogger(__name__)


@dataclass
class IntelligenceSource:
    """An external intelligence data source."""
    name: str
    source_type: str  # sanctions, news, pep, watchlist, adverse_media, regulatory
    description: str
    url: Optional[str] = None
    enabled: bool = True


@dataclass
class IntelligenceResult:
    """A single intelligence finding."""
    source: str
    finding_type: str  # hit, alert, advisory, news
    severity: str  # low, medium, high, critical
    title: str
    description: str
    entities_matched: List[str] = field(default_factory=list)
    date: Optional[datetime] = None
    url: Optional[str] = None
    confidence: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExternalIntelligenceReport:
    """Aggregated external intelligence report."""
    case_id: str
    sources_queried: List[str] = field(default_factory=list)
    total_hits: int = 0
    findings: List[IntelligenceResult] = field(default_factory=list)
    sanctions_hits: List[IntelligenceResult] = field(default_factory=list)
    adverse_media: List[IntelligenceResult] = field(default_factory=list)
    pep_hits: List[IntelligenceResult] = field(default_factory=list)
    regulatory_advisories: List[IntelligenceResult] = field(default_factory=list)
    risk_summary: str = ""
    overall_risk_level: RiskLevel = RiskLevel.LOW
    generated_at: datetime = field(default_factory=datetime.now)
    # ── Live MCP debug data ──
    mcp_tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    live_web_results: List[Dict[str, Any]] = field(default_factory=list)
    live_news_articles: List[Dict[str, Any]] = field(default_factory=list)
    live_jurisdiction_risk: Dict[str, Any] = field(default_factory=dict)
    live_sanctions_screening: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "case_id": self.case_id,
            "sources_queried": self.sources_queried,
            "total_hits": self.total_hits,
            "findings": [
                {
                    "source": f.source,
                    "type": f.finding_type,
                    "severity": f.severity,
                    "title": f.title,
                    "description": f.description,
                    "entities_matched": f.entities_matched,
                    "confidence": f.confidence,
                }
                for f in self.findings
            ],
            "risk_summary": self.risk_summary,
            "overall_risk_level": self.overall_risk_level.value,
            "mcp_tool_calls": self.mcp_tool_calls,
            "live_web_results": self.live_web_results,
            "live_news_articles": self.live_news_articles,
            "live_jurisdiction_risk": self.live_jurisdiction_risk,
            "live_sanctions_screening": self.live_sanctions_screening,
        }


class MCPClient:
    """
    Model Context Protocol (MCP) client.
    
    Provides standardized tool discovery and invocation for external
    data sources without bespoke API integrations.
    
    This is the **legacy** in-memory simulation layer.  The actual live
    MCP integration (web search, news, sanctions screening) is handled
    by ``mcp_server.client.MCPClient``.  Both are kept so that the
    agent works even when external dependencies (httpx, duckduckgo-search)
    are not installed.
    """
    
    def __init__(self):
        self.sources: Dict[str, IntelligenceSource] = {}
        self._register_default_sources()
    
    def _register_default_sources(self) -> None:
        """Register default intelligence sources."""
        self.sources = {
            "ofac_sanctions": IntelligenceSource(
                name="OFAC SDN List",
                source_type="sanctions",
                description="U.S. Treasury OFAC Specially Designated Nationals and Blocked Persons List",
                url="https://sanctionssearch.ofac.treas.gov/",
            ),
            "un_sanctions": IntelligenceSource(
                name="UN Security Council Sanctions",
                source_type="sanctions",
                description="United Nations Security Council Consolidated Sanctions List",
            ),
            "eu_sanctions": IntelligenceSource(
                name="EU Sanctions List",
                source_type="sanctions",
                description="European Union Consolidated Sanctions List",
            ),
            "pep_database": IntelligenceSource(
                name="PEP Database",
                source_type="pep",
                description="Politically Exposed Persons database",
            ),
            "adverse_media": IntelligenceSource(
                name="Adverse Media Screening",
                source_type="adverse_media",
                description="Global adverse media and negative news screening",
            ),
            "fincen_advisories": IntelligenceSource(
                name="FinCEN Advisories",
                source_type="regulatory",
                description="Financial Crimes Enforcement Network advisories and alerts",
            ),
            "fatf_watchlist": IntelligenceSource(
                name="FATF High-Risk Jurisdictions",
                source_type="watchlist",
                description="FATF list of high-risk and uncooperative jurisdictions",
            ),
            "interpol_notices": IntelligenceSource(
                name="INTERPOL Notices",
                source_type="watchlist",
                description="INTERPOL Red and Blue notices",
            ),
        }
    
    def discover_sources(self, source_type: Optional[str] = None) -> List[IntelligenceSource]:
        """Discover available intelligence sources."""
        if source_type:
            return [s for s in self.sources.values() if s.source_type == source_type and s.enabled]
        return [s for s in self.sources.values() if s.enabled]
    
    def query_source(
        self,
        source_name: str,
        entities: List[str],
        context: Optional[Dict[str, Any]] = None,
    ) -> List[IntelligenceResult]:
        """
        Query a specific intelligence source.
        
        In production, this makes actual MCP-protocol calls.
        This implementation uses rule-based simulation for demo purposes.
        """
        source = self.sources.get(source_name)
        if not source:
            return []
        
        results = []
        
        # Simulate sanctions check
        if source.source_type == "sanctions":
            results.extend(self._check_sanctions(source, entities, context))
        
        # Simulate PEP check
        elif source.source_type == "pep":
            results.extend(self._check_pep(source, entities, context))
        
        # Simulate adverse media
        elif source.source_type == "adverse_media":
            results.extend(self._check_adverse_media(source, entities, context))
        
        # Simulate regulatory advisories
        elif source.source_type == "regulatory":
            results.extend(self._check_regulatory(source, entities, context))
        
        # Simulate watchlist
        elif source.source_type == "watchlist":
            results.extend(self._check_watchlist(source, entities, context))
        
        return results
    
    def _check_sanctions(
        self, source: IntelligenceSource, entities: List[str], context: Optional[Dict]
    ) -> List[IntelligenceResult]:
        """Simulate sanctions screening."""
        results = []
        high_risk_countries = {"KY", "Cayman Islands", "PA", "Panama", "VG", "NK", "IR", "SY"}
        
        countries = context.get("countries", []) if context else []
        for country in countries:
            if country in high_risk_countries:
                results.append(IntelligenceResult(
                    source=source.name,
                    finding_type="alert",
                    severity="high",
                    title=f"High-risk jurisdiction: {country}",
                    description=f"Transactions detected involving {country}, a jurisdiction flagged for elevated AML/CFT risk.",
                    entities_matched=[country],
                    confidence=0.85,
                    metadata={"jurisdiction": country},
                ))
        
        return results
    
    def _check_pep(
        self, source: IntelligenceSource, entities: List[str], context: Optional[Dict]
    ) -> List[IntelligenceResult]:
        """Simulate PEP screening."""
        results = []
        pep_subjects = context.get("pep_subjects", []) if context else []
        
        for subject in pep_subjects:
            results.append(IntelligenceResult(
                source=source.name,
                finding_type="hit",
                severity="high",
                title=f"PEP Match: {subject}",
                description=f"{subject} identified as a Politically Exposed Person. Enhanced due diligence required.",
                entities_matched=[subject],
                confidence=0.9,
            ))
        
        return results
    
    def _check_adverse_media(
        self, source: IntelligenceSource, entities: List[str], context: Optional[Dict]
    ) -> List[IntelligenceResult]:
        """Simulate adverse media screening."""
        results = []
        adverse_subjects = context.get("adverse_subjects", []) if context else []
        
        for subject in adverse_subjects:
            results.append(IntelligenceResult(
                source=source.name,
                finding_type="news",
                severity="medium",
                title=f"Adverse media: {subject}",
                description=f"Negative news coverage found involving {subject}. Review recommended.",
                entities_matched=[subject],
                confidence=0.7,
            ))
        
        return results
    
    def _check_regulatory(
        self, source: IntelligenceSource, entities: List[str], context: Optional[Dict]
    ) -> List[IntelligenceResult]:
        """Simulate regulatory advisory check."""
        results = []
        typologies = context.get("typologies", []) if context else []
        
        advisory_map = {
            "elder_exploitation": IntelligenceResult(
                source=source.name,
                finding_type="advisory",
                severity="high",
                title="FinCEN Advisory: Elder Financial Exploitation",
                description="FinCEN Advisory FIN-2022-A001: Advisory on Elder Financial Exploitation. "
                           "Financial institutions should be alert to indicators of elder exploitation including "
                           "sudden changes in banking activity, large withdrawals, and new account signers.",
                confidence=0.95,
            ),
            "money_mule": IntelligenceResult(
                source=source.name,
                finding_type="advisory",
                severity="high",
                title="FinCEN Advisory: Money Mule Activity",
                description="FinCEN Advisory: Financial institutions should monitor for money mule indicators "
                           "including rapid fund movement, new accounts with immediate activity, and patterns "
                           "of receiving and quickly disbursing funds.",
                confidence=0.9,
            ),
            "terrorist_financing": IntelligenceResult(
                source=source.name,
                finding_type="advisory",
                severity="critical",
                title="FinCEN Advisory: Terrorist Financing Patterns",
                description="FinCEN requires immediate SAR filing and law enforcement notification for suspected "
                           "terrorist financing activity.",
                confidence=0.95,
            ),
        }
        
        for typology in typologies:
            if typology in advisory_map:
                advisory = advisory_map[typology]
                advisory.entities_matched = entities
                results.append(advisory)
        
        return results
    
    def _check_watchlist(
        self, source: IntelligenceSource, entities: List[str], context: Optional[Dict]
    ) -> List[IntelligenceResult]:
        """Simulate watchlist check."""
        results = []
        high_risk_countries = context.get("countries", []) if context else []
        
        # FATF grey/black list countries
        fatf_high_risk = {"NK", "IR", "MM", "AF", "YE"}
        fatf_increased_monitoring = {"SY", "KY", "PA", "VG", "PH", "JM", "TZ"}
        
        for country in high_risk_countries:
            if country in fatf_high_risk:
                results.append(IntelligenceResult(
                    source=source.name,
                    finding_type="hit",
                    severity="critical",
                    title=f"FATF High-Risk: {country}",
                    description=f"{country} is on the FATF list of high-risk jurisdictions subject to a call for action.",
                    entities_matched=[country],
                    confidence=0.95,
                ))
            elif country in fatf_increased_monitoring:
                results.append(IntelligenceResult(
                    source=source.name,
                    finding_type="alert",
                    severity="high",
                    title=f"FATF Increased Monitoring: {country}",
                    description=f"{country} is under increased monitoring by FATF.",
                    entities_matched=[country],
                    confidence=0.85,
                ))
        
        return results


class ExternalIntelligenceAgent(BaseAgent):
    """
    External Intelligence Agent with MCP Integration.
    
    Enriches SAR investigations with external risk intelligence from:
    - Sanctions lists (OFAC, UN, EU)
    - PEP databases
    - Adverse media screening
    - Regulatory advisories (FinCEN)
    - FATF watchlists
    """
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(name="External Intelligence Agent", config=config, **kwargs)
        self.mcp_client = MCPClient()  # legacy simulation

        # ---------- Live MCP integration ----------
        self._live_mcp = None
        self._mcp_available = False
        try:
            from mcp_server.client import MCPClient as LiveMCPClient
            self._live_mcp = LiveMCPClient()
            self._mcp_available = True
            logger.info("Live MCP client initialised — web search & news tools available")
        except ImportError:
             logger.info("Live MCP client unavailable (module 'mcp_server' not found). Skipping live tools.")
        except Exception as exc:
            logger.warning("Live MCP client unavailable (%s). Falling back to simulation.", exc)
    
    def get_system_prompt(self) -> str:
        return get_prompt("external_intelligence", "system_prompt")
    
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """Extract entities and context for intelligence queries."""
        if isinstance(input_data, CaseData):
            case_data = input_data
        elif isinstance(input_data, dict):
            if "case_data" in input_data:
                case_data = CaseData(**input_data["case_data"]) if isinstance(input_data["case_data"], dict) else input_data["case_data"]
            else:
                case_data = CaseData(**input_data)
        else:
            raise ValueError(f"Expected CaseData or dict, got {type(input_data)}")
        
        # Extract entities to check
        entity_names = [s.name for s in case_data.subjects]
        countries = list(set(
            t.country for t in case_data.transactions if t.country
        ))
        
        # Build context for intelligence queries
        pep_subjects = [s.name for s in case_data.subjects if s.pep_status]
        adverse_subjects = [s.name for s in case_data.subjects if s.adverse_media]
        sanctions_subjects = [s.name for s in case_data.subjects if s.sanctions_hit]
        
        # Get detected typologies if available
        typologies = input_data.get("typologies", []) if isinstance(input_data, dict) else []
        
        return {
            "case_id": case_data.case_id,
            "entity_names": entity_names,
            "countries": countries,
            "pep_subjects": pep_subjects,
            "adverse_subjects": adverse_subjects,
            "sanctions_subjects": sanctions_subjects,
            "typologies": typologies,
            "alert_reason": case_data.alert_reason,
        }
    
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """Query external sources and compile intelligence report."""
        import time
        t0 = time.time()
        logger.info(f"[ExtIntel] Starting reason() for case {perceived_data.get('case_id')}")

        # ── 1. Legacy simulation-based lookups ──
        all_findings = []
        sources_queried = []
        
        context = {
            "countries": perceived_data.get("countries", []),
            "pep_subjects": perceived_data.get("pep_subjects", []),
            "adverse_subjects": perceived_data.get("adverse_subjects", []),
            "typologies": perceived_data.get("typologies", []),
        }
        
        entities = perceived_data.get("entity_names", [])
        
        for source_name, source in self.mcp_client.sources.items():
            if source.enabled:
                findings = self.mcp_client.query_source(source_name, entities, context)
                all_findings.extend(findings)
                sources_queried.append(source.name)
        
        t1 = time.time()
        logger.info(f"[ExtIntel] Legacy simulation took {t1 - t0:.4f}s")
        
        # ── 2. Live MCP tool calls (web search, news, jurisdiction, sanctions) ──
        live_mcp_data: Dict[str, Any] = {}
        if self._mcp_available and self._live_mcp is not None:
            logger.info(f"[ExtIntel] Live MCP is available. Querying...")
            live_mcp_data = self._query_live_mcp(perceived_data, entities)
            sources_queried.extend(live_mcp_data.get("sources_queried", []))
        else:
             logger.info(f"[ExtIntel] Live MCP skipped (avail={self._mcp_available})")
        
        t2 = time.time()
        logger.info(f"[ExtIntel] Live MCP phase took {t2 - t1:.4f}s")

        # Build report for LLM synthesis
        findings_text = ""
        for f in all_findings:
            findings_text += f"- [{f.severity.upper()}] {f.title}: {f.description}\n"
        
        if not findings_text:
            findings_text = "No significant findings from external intelligence sources."
        
        # Append live MCP findings
        live_findings_text = ""
        for section, items in live_mcp_data.items():
            if section == "sources_queried":
                continue
            if isinstance(items, list):
                for item in items:
                    live_findings_text += f"- [LIVE/{section.upper()}] {item}\n"
            elif isinstance(items, dict):
                live_findings_text += f"- [LIVE/{section.upper()}] {json.dumps(items, default=str)[:500]}\n"
        
        combined_findings = findings_text
        if live_findings_text:
            combined_findings += "\nLIVE WEB INTELLIGENCE:\n" + live_findings_text
        
        prompt = render_prompt("external_intelligence", "reason_prompt", args={
            "case_id": perceived_data.get('case_id'),
            "alert_reason": perceived_data.get('alert_reason'),
            "entities": ', '.join(entities),
            "countries": ', '.join(perceived_data.get('countries', [])),
            "combined_findings": combined_findings,
            "sources_queried": ', '.join(sources_queried),
        })

        
        # Store findings for the act phase
        self._current_findings = all_findings
        self._sources_queried = sources_queried
        self._live_mcp_data = live_mcp_data
        
        # ── Log MCP tool calls as an agent step for debug visibility ──
        if live_mcp_data and any(k != "sources_queried" for k in live_mcp_data):
            self._log_step(
                step_type="mcp_tool_calls",
                description="Live MCP tool calls (web search, news, jurisdiction, sanctions)",
                input_data={
                    "entities": entities,
                    "countries": perceived_data.get("countries", []),
                },
                output_data=live_mcp_data,
                execution_time=0.0,  # individual timings are inside each tool result
            )
        
        t3 = time.time()
        logger.info(f"[ExtIntel] Prompt construction took {t3 - t2:.4f}s. Calling LLM...")
        
        response = self._call_llm(prompt, use_cot=True)
        
        t4 = time.time()
        logger.info(f"[ExtIntel] LLM call took {t4 - t3:.4f}s")
        return response
    
    # ── Live MCP helpers ──────────────────────────────────────────────
    def _query_live_mcp(self, perceived_data: Dict[str, Any], entities: List[str]) -> Dict[str, Any]:
        """Call live MCP tools (web search, news, jurisdiction, sanctions) in parallel."""
        import concurrent.futures

        data: Dict[str, Any] = {"sources_queried": []}
        countries = perceived_data.get("countries", [])
        
        # Helper wrapper to catch exceptions per task
        def safe_tool_call(tool_func, *args, **kwargs):
            try:
                return tool_func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Tool call failed: {e}")
                return {"success": False, "error": str(e)}

        # Execute tools in parallel with a global timeout
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=10)
        try:
            future_to_type = {}

            # 1. Jurisdiction Risk (static data + optional web enrichment)
            if countries:
                f = executor.submit(safe_tool_call, self._live_mcp.check_jurisdiction_risk, countries, include_web=True)
                future_to_type[f] = "jurisdiction"

            # 2. Sanctions Screening
            if entities:
                f = executor.submit(safe_tool_call, self._live_mcp.screen_sanctions, entities)
                future_to_type[f] = "sanctions"

            # 3. News Search — each query in its own thread
            for e in entities[:3]:
                q = f"{e} financial crime money laundering sanctions"
                f = executor.submit(safe_tool_call, self._live_mcp.news_search, q, max_results=3, time_period="m")
                future_to_type[f] = "news"
            
            for c in countries[:2]:
                q = f"{c} AML sanctions FATF"
                f = executor.submit(safe_tool_call, self._live_mcp.news_search, q, max_results=3, time_period="m")
                future_to_type[f] = "news"

            # 4. General Web Context
            alert = perceived_data.get("alert_reason", "")
            if alert:
                q = f"{alert} financial crime regulatory update"
                f = executor.submit(safe_tool_call, self._live_mcp.web_search, q, max_results=3)
                future_to_type[f] = "web"
            
            # Wait for results with a hard timeout (45s total cap)
            done, not_done = concurrent.futures.wait(
                future_to_type.keys(), 
                timeout=45,
                return_when=concurrent.futures.ALL_COMPLETED
            )
            
            if not_done:
                logger.warning(f"Live MCP tool execution timed out (45s cap). Dropped {len(not_done)} tasks.")
                # Best effort cancel (though threads may persist)
                for f in not_done:
                    f.cancel()

            # Process completed tasks
            for future in done:
                tool_type = future_to_type.get(future, "unknown")
                try:
                    result = future.result()
                    if not result.get("success"):
                        continue
                    
                    # Process results
                    if tool_type == "jurisdiction":
                        data["jurisdiction_risk"] = result.get("data", {})
                        data["sources_queried"].append("MCP:jurisdiction_risk_lookup")
                    
                    elif tool_type == "sanctions":
                        data["sanctions_screening"] = result.get("data", {})
                        data["sources_queried"].append("MCP:sanctions_screening")
                    
                    elif tool_type == "news":
                        articles = result.get("data", {}).get("articles", [])
                        if articles:
                            if "news" not in data:
                                data["news"] = []
                            for a in articles:
                                # Deduplicate simple
                                entry = f"{a.get('title', '')} — {a.get('snippet', '')}"
                                if entry not in data["news"]:
                                    data["news"].append(entry)
                            if "MCP:news_search" not in data["sources_queried"]:
                                data["sources_queried"].append("MCP:news_search")
                    
                    elif tool_type == "web":
                        snippets = [
                            r.get("snippet", "") for r in result.get("data", {}).get("results", [])
                        ]
                        if snippets:
                            data["web_context"] = snippets
                            data["sources_queried"].append("MCP:web_search")
                            
                except Exception as exc:
                    logger.warning(f"Error processing {tool_type} result: {exc}")

        finally:
            # shutdown(wait=False) allows us to return immediately even if threads are stuck
            executor.shutdown(wait=False, cancel_futures=True)

        return data
    
    def act(self, reasoning_result: LLMResponse) -> ExternalIntelligenceReport:
        """Compile the final intelligence report."""
        findings = getattr(self, '_current_findings', [])
        sources_queried = getattr(self, '_sources_queried', [])
        live_mcp_data = getattr(self, '_live_mcp_data', {})
        
        # Parse LLM synthesis
        try:
            content = reasoning_result.content
            synthesis = extract_json_from_text(
                content,
                expected_keys={"risk_summary", "overall_risk_level"},
            )
            if synthesis is None:
                synthesis = {
                    "risk_summary": content,
                    "overall_risk_level": "medium",
                }
        except Exception:
            synthesis = {
                "risk_summary": reasoning_result.content,
                "overall_risk_level": "medium",
            }
        
        # Build categorized report
        risk_level_str = synthesis.get("overall_risk_level", "medium")
        risk_map = {"low": RiskLevel.LOW, "medium": RiskLevel.MEDIUM, "high": RiskLevel.HIGH, "critical": RiskLevel.CRITICAL}
        
        # ── Build structured MCP debug data ──
        mcp_tool_calls = []
        live_web_results = []
        live_news_articles = []
        live_jurisdiction = {}
        live_sanctions = {}

        if live_mcp_data:
            # Jurisdiction risk
            if "jurisdiction_risk" in live_mcp_data:
                live_jurisdiction = live_mcp_data["jurisdiction_risk"]
                mcp_tool_calls.append({
                    "tool": "jurisdiction_risk_lookup",
                    "success": True,
                    "data": live_jurisdiction,
                })

            # Sanctions screening
            if "sanctions_screening" in live_mcp_data:
                live_sanctions = live_mcp_data["sanctions_screening"]
                mcp_tool_calls.append({
                    "tool": "sanctions_screening",
                    "success": True,
                    "data": live_sanctions,
                })

            # News articles
            if "news" in live_mcp_data:
                for article_text in live_mcp_data["news"]:
                    live_news_articles.append({"summary": article_text})
                mcp_tool_calls.append({
                    "tool": "news_search",
                    "success": True,
                    "article_count": len(live_news_articles),
                })

            # Web context
            if "web_context" in live_mcp_data:
                for snippet in live_mcp_data["web_context"]:
                    live_web_results.append({"snippet": snippet})
                mcp_tool_calls.append({
                    "tool": "web_search",
                    "success": True,
                    "result_count": len(live_web_results),
                })

        report = ExternalIntelligenceReport(
            case_id=getattr(self, '_case_id', 'unknown'),
            sources_queried=sources_queried,
            total_hits=len(findings),
            findings=findings,
            sanctions_hits=[f for f in findings if "sanction" in f.source.lower() or "OFAC" in f.source],
            adverse_media=[f for f in findings if f.finding_type == "news"],
            pep_hits=[f for f in findings if f.finding_type == "hit" and "PEP" in f.title],
            regulatory_advisories=[f for f in findings if f.finding_type == "advisory"],
            risk_summary=synthesis.get("risk_summary", ""),
            overall_risk_level=risk_map.get(risk_level_str, RiskLevel.MEDIUM),
            mcp_tool_calls=mcp_tool_calls,
            live_web_results=live_web_results,
            live_news_articles=live_news_articles,
            live_jurisdiction_risk=live_jurisdiction,
            live_sanctions_screening=live_sanctions,
        )
        
        return report
    
    def calculate_confidence(self, result: Any) -> float:
        """Calculate confidence based on number and quality of findings."""
        if not isinstance(result, ExternalIntelligenceReport):
            return 0.5
        
        if result.total_hits == 0:
            return 0.8  # High confidence in a clean result
        
        # More findings = higher confidence in the assessment
        confidence = min(0.5 + (result.total_hits * 0.1), 0.95)
        return confidence
