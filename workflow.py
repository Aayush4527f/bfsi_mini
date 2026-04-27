"""
Main workflow orchestration for Axiom.

Coordinates all agents for end-to-end SAR generation with:
- AI-Privacy Guard (anonymize before LLM, deanonymize after)
- External Intelligence gathering via MCP
- Dynamic typology-specific agent spawning
- Iterative compliance-feedback-refinement loop
- Analytical tools integration (risk indicators, account linking)
"""

from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import time

from config.settings import Settings, get_settings, LLMModel, AgentConfig
from core.llm_client import LLMClient
from core.memory import MemoryManager
from core.privacy_guard import PrivacyGuard, PrivacyGuardMiddleware
from data.schemas import CaseData, NarrativeDraft, ComplianceResult

from agents.crime_detection import CrimeDetectionAgent
from agents.planning import PlanningAgent, OrchestrationDecision
from agents.narrative import NarrativeGenerationAgent
from agents.compliance import ComplianceValidationAgent
from agents.feedback import FeedbackAgent
from agents.external_intelligence import ExternalIntelligenceAgent
from agents.typology import (
    TransactionFraudAgent,
    VolumeVelocityAgent,
    CountryRiskAgent,
    TextualContentAgent,
    GeographicAnomalyAgent,
    AccountHealthAgent,
    DisputePatternAgent,
)
from utils.analytical_tools import RiskIndicatorExtractor, AccountLinkingAnalyzer


@dataclass
class WorkflowStepResult:
    """Result of a single workflow step."""
    step_name: str
    agent_name: str
    status: str  # pending, running, completed, failed
    result: Any = None
    debug_info: Dict[str, Any] = field(default_factory=dict)
    execution_time: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None
    llm_calls: List[Dict[str, Any]] = field(default_factory=list)  # Track all LLM calls
    mcp_tool_calls: List[Dict[str, Any]] = field(default_factory=list)  # Track MCP tool invocations


@dataclass 
class WorkflowResult:
    """Complete result of the workflow execution."""
    case_id: str
    status: str  # completed, failed
    steps: List[WorkflowStepResult] = field(default_factory=list)
    detected_typologies: List[Dict[str, Any]] = field(default_factory=list)
    narrative_draft: Optional[NarrativeDraft] = None
    compliance_result: Optional[ComplianceResult] = None
    external_intelligence: Optional[Dict[str, Any]] = None
    risk_indicators: List[Dict[str, Any]] = field(default_factory=list)
    privacy_report: Optional[Dict[str, Any]] = None
    iteration_count: int = 0
    quality_scores: List[float] = field(default_factory=list)
    total_execution_time: float = 0.0
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "case_id": self.case_id,
            "status": self.status,
            "steps": [
                {
                    "step_name": s.step_name,
                    "agent_name": s.agent_name,
                    "status": s.status,
                    "execution_time": s.execution_time,
                    "error": s.error,
                    "debug_info": s.debug_info,
                    "llm_calls": s.llm_calls,
                    "mcp_tool_calls": s.mcp_tool_calls,
                }
                for s in self.steps
            ],
            "detected_typologies": self.detected_typologies,
            "narrative_draft": self.narrative_draft.model_dump() if self.narrative_draft else None,
            "compliance_result": self.compliance_result.model_dump() if self.compliance_result else None,
            "external_intelligence": self.external_intelligence,
            "risk_indicators": self.risk_indicators,
            "privacy_report": self.privacy_report,
            "iteration_count": self.iteration_count,
            "quality_scores": self.quality_scores,
            "total_execution_time": self.total_execution_time,
            "error": self.error,
        }


class AxiomWorkflow:
    """
    Main workflow orchestrator for Axiom.
    
    Full pipeline:
    1. Privacy Guard - Anonymize PII before LLM processing
    2. Crime Detection - Identify potential crime typologies
    3. External Intelligence - Gather sanctions, PEP, adverse media data
    4. Dynamic Typology Analysis - Run only relevant typology agents
    5. Risk Indicator Extraction - Extract structured risk signals
    6. Account Linking Analysis - Detect hidden account networks
    7. Narrative Generation - Generate SAR narrative draft
    8. Compliance Validation - Agent-as-a-Judge quality check
    9. Iterative Refinement - Feedback loop until quality threshold met
    10. Privacy Guard - Deanonymize final narrative output
    """
    
    def __init__(
        self,
        settings: Optional[Settings] = None,
        enable_privacy_guard: bool = True,
        enable_external_intelligence: bool = True,
        enable_iterative_refinement: bool = True,
        max_refinement_iterations: int = 3,
        quality_threshold: float = 0.7,
    ):
        self.settings = settings or get_settings()
        self.memory = MemoryManager()
        
        # Feature toggles
        self.enable_privacy_guard = enable_privacy_guard
        self.enable_external_intelligence = enable_external_intelligence
        self.enable_iterative_refinement = enable_iterative_refinement
        self.max_refinement_iterations = max_refinement_iterations
        self.quality_threshold = quality_threshold
        
        # Privacy guard
        self.privacy_guard = PrivacyGuard()
        self.privacy_middleware = PrivacyGuardMiddleware(self.privacy_guard)
        
        # Initialize agents with their configs
        self.crime_detection = CrimeDetectionAgent(config=self.settings.crime_detection_agent)
        self.planning = PlanningAgent(config=self.settings.planning_agent)
        self.narrative = NarrativeGenerationAgent(config=self.settings.narrative_agent)
        self.compliance = ComplianceValidationAgent(config=self.settings.compliance_agent)
        self.feedback = FeedbackAgent(config=self.settings.feedback_agent)
        
        # External intelligence agent
        ext_config = getattr(self.settings, "external_intelligence_agent", None)
        self.external_intelligence = ExternalIntelligenceAgent(config=ext_config)
        
        # Typology agents
        self.typology_agents = {
            "transaction_fraud": TransactionFraudAgent(config=self.settings.transaction_fraud_agent),
            "volume_velocity": VolumeVelocityAgent(config=self.settings.volume_velocity_agent),
            "country_risk": CountryRiskAgent(config=self.settings.country_risk_agent),
            "textual_content": TextualContentAgent(config=self.settings.textual_content_agent),
            "geographic_anomaly": GeographicAnomalyAgent(config=self.settings.geographic_anomaly_agent),
            "account_health": AccountHealthAgent(config=self.settings.account_health_agent),
            "dispute_pattern": DisputePatternAgent(config=self.settings.dispute_pattern_agent),
        }
        
        # Analytical tools
        self.risk_extractor = RiskIndicatorExtractor()
        self.account_linker = AccountLinkingAnalyzer()
        
        # Register agents with planning agent
        self.planning.register_agent("crime_detection", self.crime_detection)
        self.planning.register_agent("external_intelligence", self.external_intelligence)
        self.planning.register_agent("narrative", self.narrative)
        self.planning.register_agent("compliance", self.compliance)
        self.planning.register_agent("feedback", self.feedback)
        for name, agent in self.typology_agents.items():
            self.planning.register_agent(name, agent)
        
        # Workflow state
        self.current_steps: List[WorkflowStepResult] = []
        self._step_callbacks: List[callable] = []
        
        # Cached intermediate results from last run (reused during feedback refinement)
        self._cached_working_case: Optional[CaseData] = None
        self._cached_typology_results: List[Any] = []
        self._cached_external_intel: Optional[Any] = None
        self._cached_risk_indicators: List[Dict[str, Any]] = []
        self._cached_account_links: Optional[Dict[str, Any]] = None
        self._cached_narrative_input: Optional[Dict[str, Any]] = None
        self._cached_narrative_result: Optional[Any] = None
        self._cached_compliance_result: Optional[Any] = None
    
    def add_step_callback(self, callback: callable) -> None:
        """Add a callback to be called after each step."""
        self._step_callbacks.append(callback)
    
    def _notify_step_complete(self, step: WorkflowStepResult) -> None:
        """Notify callbacks that a step is complete."""
        for callback in self._step_callbacks:
            try:
                callback(step)
            except Exception:
                pass  # Don't let callback errors break workflow
    
    def run_step(
        self,
        step_name: str,
        agent_name: str,
        agent: Any,
        input_data: Any,
    ) -> WorkflowStepResult:
        """Run a single workflow step."""
        step = WorkflowStepResult(
            step_name=step_name,
            agent_name=agent_name,
            status="running",
        )
        
        start_time = time.time()
        
        try:
            output = agent.execute(input_data)
            step.result = output.result
            step.debug_info = {
                "steps": [s.__dict__ for s in output.steps] if hasattr(output, "steps") else [],
                "confidence_score": output.confidence_score,
            }
            step.status = "completed"
            step.error = output.error
            
            # Extract LLM calls from agent steps for debugging
            if hasattr(output, "steps"):
                for agent_step in output.steps:
                    if hasattr(agent_step, "llm_response") and agent_step.llm_response:
                        llm_resp = agent_step.llm_response
                        step.llm_calls.append({
                            "agent": agent_name,
                            "step_type": agent_step.step_type,
                            "model": llm_resp.model,
                            "prompt": llm_resp.prompt,
                            "system_prompt": getattr(llm_resp, "system_prompt", ""),
                            "response": llm_resp.content,
                            "execution_time": llm_resp.execution_time,
                            "error": llm_resp.error,
                        })
                    # Capture MCP tool call debug data
                    if hasattr(agent_step, "step_type") and agent_step.step_type == "mcp_tool_calls":
                        step.debug_info["mcp_tool_calls"] = agent_step.output_data
            
            # Extract structured MCP data from ExternalIntelligenceReport
            if hasattr(output.result, "mcp_tool_calls"):
                step.mcp_tool_calls = output.result.mcp_tool_calls
                step.debug_info["mcp_tool_calls_summary"] = output.result.mcp_tool_calls
                step.debug_info["live_web_results"] = output.result.live_web_results
                step.debug_info["live_news_articles"] = output.result.live_news_articles
                step.debug_info["live_jurisdiction_risk"] = output.result.live_jurisdiction_risk
                step.debug_info["live_sanctions_screening"] = output.result.live_sanctions_screening
        except Exception as e:
            step.status = "failed"
            step.error = str(e)
        
        step.execution_time = time.time() - start_time
        self.current_steps.append(step)
        self._notify_step_complete(step)
        
        return step
    
    def _anonymize_case(self, case_data: CaseData) -> tuple:
        """Anonymize PII in case data before LLM processing."""
        if not self.enable_privacy_guard:
            return case_data, None
        
        case_dict = case_data.model_dump()
        anonymized, guard_result = self.privacy_middleware.process_input(case_dict)
        
        # Reconstruct CaseData from anonymized dict
        try:
            anonymized_case = CaseData(**anonymized)
        except Exception:
            # If reconstruction fails, use original (privacy guard is best-effort)
            anonymized_case = case_data
        
        return anonymized_case, guard_result
    
    def _extract_risk_indicators(self, case_data: CaseData) -> List[Dict[str, Any]]:
        """Extract risk indicators using analytical tools."""
        indicators = self.risk_extractor.extract_all(case_data)
        return [
            {
                "category": ind.category,
                "indicator": ind.indicator,
                "severity": ind.severity,
                "evidence": ind.evidence,
                "confidence": ind.confidence,
            }
            for ind in indicators
        ]
    
    def _analyze_account_links(self, case_data: CaseData) -> Optional[Dict[str, Any]]:
        """Analyze account linking networks."""
        if not case_data.transactions:
            return None
        
        analysis = self.account_linker.analyze(case_data)
        return {
            "total_accounts": len(analysis.nodes),
            "clusters": len(analysis.clusters),
            "hub_accounts": analysis.hub_entities,
            "risk_score": analysis.risk_score,
            "summary": analysis.summary,
        }
    
    def run(
        self,
        case_data: CaseData,
        skip_typology: bool = False,
        selected_typologies: Optional[List[str]] = None,
    ) -> WorkflowResult:
        """
        Run the complete workflow for a case.
        
        Full pipeline with privacy guard, external intelligence,
        dynamic typology spawning, and iterative refinement.
        """
        self.current_steps = []
        start_time = time.time()
        
        result = WorkflowResult(
            case_id=case_data.case_id,
            status="running",
        )
        
        try:
            # ── Step 0: Privacy Guard - Anonymize ──
            working_case, privacy_result = self._anonymize_case(case_data)
            if privacy_result:
                result.privacy_report = {
                    "entities_found": privacy_result.get("total_entities_detected", 0),
                    "class_1_entities": privacy_result.get("class_1_count", 0),
                    "class_2_entities": privacy_result.get("class_2_count", 0),
                    "entities_by_type": privacy_result.get("entities_by_type", {}),
                }
            
            # ── Step 1: Crime Detection ──
            crime_step = self.run_step(
                step_name="Crime Type Detection",
                agent_name="crime_detection",
                agent=self.crime_detection,
                input_data=working_case,
            )
            
            if crime_step.error:
                result.status = "failed"
                result.error = f"Crime detection failed: {crime_step.error}"
                return result
            
            crime_result = crime_step.result or {}
            detected_typologies = crime_result.get("typology_results", [])
            result.detected_typologies = detected_typologies
            
            # ── Step 2: External Intelligence (if enabled) ──
            external_intel_data = None
            if self.enable_external_intelligence:
                # Let the planning agent decide if external intelligence is needed
                decision = self.planning.decide_typology_agents(detected_typologies)
                
                if decision.requires_external_intelligence or any(
                    t.get("confidence_score", 0) > 0.5 for t in detected_typologies
                ):
                    intel_step = self.run_step(
                        step_name="External Intelligence Gathering",
                        agent_name="external_intelligence",
                        agent=self.external_intelligence,
                        input_data=working_case,
                    )
                    if intel_step.result:
                        external_intel_data = intel_step.result
                        result.external_intelligence = (
                            external_intel_data if isinstance(external_intel_data, dict)
                            else {"report": str(external_intel_data)}
                        )
            
            # ── Step 3: Dynamic Typology-Specific Agents ──
            typology_results = []
            if not skip_typology:
                decision = self.planning.decide_typology_agents(detected_typologies)
                typologies_to_run = selected_typologies or decision.agents_to_activate
                
                for typology in typologies_to_run:
                    if typology in self.typology_agents:
                        agent = self.typology_agents[typology]
                        step = self.run_step(
                            step_name=f"{typology.replace('_', ' ').title()} Analysis",
                            agent_name=typology,
                            agent=agent,
                            input_data=working_case,
                        )
                        if step.result:
                            typology_results.append(step.result)
            
            # ── Step 4: Risk Indicator Extraction ──
            risk_indicators = self._extract_risk_indicators(working_case)
            result.risk_indicators = risk_indicators
            
            # ── Step 5: Account Linking Analysis ──
            account_links = self._analyze_account_links(working_case)
            
            # ── Step 6: Narrative Generation ──
            narrative_input = {
                "case_data": working_case.model_dump(),
                "typology_results": [
                    t.model_dump() if hasattr(t, "model_dump") else t
                    for t in typology_results
                ],
                "external_intelligence": external_intel_data,
                "risk_indicators": risk_indicators,
                "account_links": account_links,
            }
            
            narrative_step = self.run_step(
                step_name="Narrative Generation",
                agent_name="narrative",
                agent=self.narrative,
                input_data=narrative_input,
            )
            
            if narrative_step.result:
                result.narrative_draft = narrative_step.result
            
            # ── Step 7: Compliance Validation ──
            compliance_input = {
                "narrative": (
                    result.narrative_draft.model_dump()
                    if hasattr(result.narrative_draft, "model_dump") and result.narrative_draft
                    else result.narrative_draft if isinstance(result.narrative_draft, dict)
                    else {}
                ),
                "case_data": working_case.model_dump(),
                "typology_results": typology_results,
            }
            
            compliance_step = self.run_step(
                step_name="Compliance Validation",
                agent_name="compliance",
                agent=self.compliance,
                input_data=compliance_input,
            )
            
            if compliance_step.result:
                result.compliance_result = compliance_step.result
            
            # ── Step 8: Iterative Refinement Loop ──
            if self.enable_iterative_refinement and result.compliance_result:
                compliance_score = getattr(
                    result.compliance_result, "overall_score",
                    result.compliance_result.get("overall_score", 1.0)
                    if isinstance(result.compliance_result, dict) else 1.0
                )
                
                # Initialize planning agent workflow state for refinement tracking
                self.planning.initialize_workflow(working_case)
                
                refinement_decision = self.planning.decide_refinement(
                    compliance_score, self.quality_threshold
                )
                result.quality_scores.append(compliance_score)
                
                while refinement_decision.action == "refine":
                    result.iteration_count += 1
                    
                    # Feedback step
                    feedback_input = {
                        "narrative": (
                            result.narrative_draft.model_dump() if result.narrative_draft else {}
                        ),
                        "compliance_result": (
                            result.compliance_result.model_dump()
                            if hasattr(result.compliance_result, "model_dump")
                            else result.compliance_result
                        ),
                        "feedback": [
                            {
                                "type": "automated",
                                "content": refinement_decision.reasoning,
                            }
                        ],
                    }
                    
                    feedback_step = self.run_step(
                        step_name=f"Refinement Iteration {result.iteration_count}",
                        agent_name="feedback",
                        agent=self.feedback,
                        input_data=feedback_input,
                    )
                    
                    # Re-generate narrative with feedback
                    narrative_input["feedback"] = (
                        feedback_step.result if feedback_step.result else {}
                    )
                    
                    narrative_step = self.run_step(
                        step_name=f"Narrative Regeneration {result.iteration_count}",
                        agent_name="narrative",
                        agent=self.narrative,
                        input_data=narrative_input,
                    )
                    
                    if narrative_step.result:
                        result.narrative_draft = narrative_step.result
                    
                    # Re-validate compliance
                    compliance_input["narrative"] = (
                        result.narrative_draft.model_dump() if result.narrative_draft else {}
                    )
                    
                    compliance_step = self.run_step(
                        step_name=f"Compliance Re-validation {result.iteration_count}",
                        agent_name="compliance",
                        agent=self.compliance,
                        input_data=compliance_input,
                    )
                    
                    if compliance_step.result:
                        result.compliance_result = compliance_step.result
                        compliance_score = getattr(
                            result.compliance_result, "overall_score",
                            result.compliance_result.get("overall_score", 1.0)
                            if isinstance(result.compliance_result, dict) else 1.0
                        )
                        result.quality_scores.append(compliance_score)
                    
                    refinement_decision = self.planning.decide_refinement(
                        compliance_score, self.quality_threshold
                    )
            
            # ── Step 9: Privacy Guard - Deanonymize ──
            if self.enable_privacy_guard and result.narrative_draft:
                if hasattr(result.narrative_draft, "narrative_text"):
                    result.narrative_draft.narrative_text = (
                        self.privacy_guard.deanonymize(result.narrative_draft.narrative_text)
                    )
                elif isinstance(result.narrative_draft, dict) and "narrative_text" in result.narrative_draft:
                    result.narrative_draft["narrative_text"] = (
                        self.privacy_guard.deanonymize(result.narrative_draft["narrative_text"])
                    )
            
            result.status = "completed"
            result.steps = self.current_steps
            
        except Exception as e:
            result.status = "failed"
            result.error = str(e)
        
        result.total_execution_time = time.time() - start_time
        return result
    
    def run_step_by_step(self, case_data: CaseData, human_feedback: Optional[List[Dict[str, Any]]] = None):
        """
        Generator that yields results step by step.
        Useful for streaming UI updates.
        
        Args:
            case_data: The case data to process.
            human_feedback: Optional list of human feedback dicts to inject
                into narrative generation. Each dict should have keys like
                'feedback_type', 'original_text', 'suggested_text', 'reason'.
        """
        self.current_steps = []
        
        # ── Step 0: Privacy Guard ──
        yield "Applying privacy guard..."
        working_case, privacy_result = self._anonymize_case(case_data)
        self._cached_working_case = working_case
        if privacy_result:
            yield {
                "step": "privacy_guard",
                "entities_found": privacy_result.get("total_entities_detected", 0),
                "class_1_entities": privacy_result.get("class_1_count", 0),
                "class_2_entities": privacy_result.get("class_2_count", 0),
            }
        
        # ── Step 1: Crime Detection ──
        yield "Starting crime detection..."
        crime_step = self.run_step(
            step_name="Crime Type Detection",
            agent_name="crime_detection",
            agent=self.crime_detection,
            input_data=working_case,
        )
        yield crime_step
        
        if crime_step.error:
            yield f"Error: {crime_step.error}"
            return
        
        crime_result = crime_step.result or {}
        detected_typologies = crime_result.get("typology_results", [])
        
        # ── Step 2: External Intelligence ──
        external_intel_data = None
        if self.enable_external_intelligence:
            decision = self.planning.decide_typology_agents(detected_typologies)
            if decision.requires_external_intelligence or any(
                t.get("confidence_score", 0) > 0.5 for t in detected_typologies
            ):
                yield "Gathering external intelligence..."
                intel_step = self.run_step(
                    step_name="External Intelligence Gathering",
                    agent_name="external_intelligence",
                    agent=self.external_intelligence,
                    input_data=working_case,
                )
                yield intel_step
                if intel_step.result:
                    external_intel_data = intel_step.result
        
        # ── Step 3: Run relevant typology agents ──
        decision = self.planning.decide_typology_agents(detected_typologies)
        yield f"Orchestration: {decision.reasoning}"
        
        for typology in decision.agents_to_activate:
            if typology in self.typology_agents:
                yield f"Running {typology} analysis..."
                step = self.run_step(
                    step_name=f"{typology.replace('_', ' ').title()} Analysis",
                    agent_name=typology,
                    agent=self.typology_agents[typology],
                    input_data=working_case,
                )
                yield step
        
        typology_results = [
            s.result for s in self.current_steps
            if s.agent_name in self.typology_agents and s.result
        ]
        self._cached_typology_results = typology_results
        self._cached_external_intel = external_intel_data
        
        # ── Step 4: Analytical tools ──
        yield "Extracting risk indicators..."
        risk_indicators = self._extract_risk_indicators(working_case)
        account_links = self._analyze_account_links(working_case)
        self._cached_risk_indicators = risk_indicators
        self._cached_account_links = account_links
        yield {
            "step": "analytical_tools",
            "risk_indicators": len(risk_indicators),
            "account_clusters": account_links.get("clusters", 0) if account_links else 0,
        }
        
        # ── Step 5: Generate narrative ──
        yield "Generating narrative..."
        narrative_input = {
            "case_data": working_case.model_dump(),
            "typology_results": [
                t.model_dump() if hasattr(t, "model_dump") else t
                for t in typology_results
            ],
            "external_intelligence": external_intel_data,
            "risk_indicators": risk_indicators,
            "account_links": account_links,
        }
        
        # Inject human feedback if provided (from feedback loop re-run)
        if human_feedback:
            narrative_input["human_feedback"] = human_feedback
        self._cached_narrative_input = narrative_input
        narrative_step = self.run_step(
            step_name="Narrative Generation",
            agent_name="narrative",
            agent=self.narrative,
            input_data=narrative_input,
        )
        self._cached_narrative_result = narrative_step.result
        yield narrative_step
        
        # ── Step 6: Validate compliance ──
        yield "Validating compliance..."
        compliance_input = {
            "narrative": (
                narrative_step.result.model_dump()
                if hasattr(narrative_step.result, "model_dump") and narrative_step.result
                else narrative_step.result if isinstance(narrative_step.result, dict)
                else {}
            ),
            "case_data": working_case.model_dump(),
            "typology_results": typology_results,
        }
        compliance_step = self.run_step(
            step_name="Compliance Validation",
            agent_name="compliance",
            agent=self.compliance,
            input_data=compliance_input,
        )
        self._cached_compliance_result = compliance_step.result
        yield compliance_step
        
        # ── Step 7: Iterative refinement ──
        if self.enable_iterative_refinement and compliance_step.result:
            compliance_score = getattr(
                compliance_step.result, "overall_score",
                compliance_step.result.get("overall_score", 1.0)
                if isinstance(compliance_step.result, dict) else 1.0
            )
            
            self.planning.initialize_workflow(working_case)
            refinement_decision = self.planning.decide_refinement(
                compliance_score, self.quality_threshold
            )
            
            iteration = 0
            while refinement_decision.action == "refine":
                iteration += 1
                yield f"Refinement iteration {iteration}: {refinement_decision.reasoning}"
                
                feedback_input = {
                    "narrative": (
                        narrative_step.result.model_dump()
                        if hasattr(narrative_step.result, "model_dump") and narrative_step.result
                        else narrative_step.result if isinstance(narrative_step.result, dict)
                        else {}
                    ),
                    "compliance_result": (
                        compliance_step.result.model_dump()
                        if hasattr(compliance_step.result, "model_dump")
                        else compliance_step.result
                    ),
                    "feedback": [{"type": "automated", "content": refinement_decision.reasoning}],
                }
                
                feedback_step = self.run_step(
                    step_name=f"Refinement {iteration}",
                    agent_name="feedback",
                    agent=self.feedback,
                    input_data=feedback_input,
                )
                yield feedback_step
                
                narrative_input["feedback"] = feedback_step.result if feedback_step.result else {}
                narrative_step = self.run_step(
                    step_name=f"Narrative Regeneration {iteration}",
                    agent_name="narrative",
                    agent=self.narrative,
                    input_data=narrative_input,
                )
                yield narrative_step
                
                compliance_input["narrative"] = (
                    narrative_step.result.model_dump()
                    if hasattr(narrative_step.result, "model_dump") and narrative_step.result
                    else narrative_step.result if isinstance(narrative_step.result, dict)
                    else {}
                )
                compliance_step = self.run_step(
                    step_name=f"Compliance Re-validation {iteration}",
                    agent_name="compliance",
                    agent=self.compliance,
                    input_data=compliance_input,
                )
                yield compliance_step
                
                compliance_score = getattr(
                    compliance_step.result, "overall_score",
                    compliance_step.result.get("overall_score", 1.0)
                    if isinstance(compliance_step.result, dict) else 1.0
                )
                
                refinement_decision = self.planning.decide_refinement(
                    compliance_score, self.quality_threshold
                )
        
        # ── Step 8: Privacy deanonymization ──
        if self.enable_privacy_guard and narrative_step.result:
            yield "Deanonymizing final narrative..."
            if hasattr(narrative_step.result, "narrative_text") and narrative_step.result.narrative_text:
                narrative_step.result.narrative_text = (
                    self.privacy_guard.deanonymize(narrative_step.result.narrative_text)
                )
            elif isinstance(narrative_step.result, dict) and "narrative_text" in narrative_step.result:
                narrative_step.result["narrative_text"] = (
                    self.privacy_guard.deanonymize(narrative_step.result["narrative_text"])
                )
        
        yield "Workflow complete!"
    
    def run_feedback_refinement(
        self,
        case_data: CaseData,
        human_feedback: List[Dict[str, Any]],
    ):
        """
        Generator that only re-runs narrative generation and compliance
        validation using cached results from the previous full run.
        
        Skips: crime detection, external intelligence, typology analysis,
        risk extraction, and account linking — all reused from cache.
        """
        # Use cached working case if available, otherwise anonymize
        if self._cached_working_case is not None:
            working_case = self._cached_working_case
        else:
            working_case, _ = self._anonymize_case(case_data)
        
        # Reset step tracking for this feedback run
        self.current_steps = []
        
        # Reuse cached intermediate results
        typology_results = self._cached_typology_results
        external_intel_data = self._cached_external_intel
        risk_indicators = self._cached_risk_indicators
        account_links = self._cached_account_links
        
        yield "Reusing previous analysis results (crime detection, typologies, external intelligence)..."
        
        # ── Step 1: Feedback Agent ──
        yield "Processing human feedback..."
        feedback_input = {
            "narrative": (
                self._cached_narrative_result.model_dump()
                if hasattr(self._cached_narrative_result, "model_dump") and self._cached_narrative_result
                else self._cached_narrative_result if isinstance(self._cached_narrative_result, dict)
                else {}
            ),
            "compliance_result": (
                self._cached_compliance_result.model_dump()
                if hasattr(self._cached_compliance_result, "model_dump") and self._cached_compliance_result
                else self._cached_compliance_result if isinstance(self._cached_compliance_result, dict)
                else {}
            ),
            "feedback": [{"type": "human", "content": f} for f in human_feedback]
            if not all(isinstance(f, dict) and "type" in f for f in human_feedback)
            else human_feedback,
        }
        
        feedback_step = self.run_step(
            step_name="Feedback Integration",
            agent_name="feedback",
            agent=self.feedback,
            input_data=feedback_input,
        )
        yield feedback_step
        
        # ── Step 2: Narrative Regeneration with feedback ──
        yield "Regenerating narrative with feedback..."
        narrative_input = dict(self._cached_narrative_input) if self._cached_narrative_input else {
            "case_data": working_case.model_dump(),
            "typology_results": [
                t.model_dump() if hasattr(t, "model_dump") else t
                for t in typology_results
            ],
            "external_intelligence": external_intel_data,
            "risk_indicators": risk_indicators,
            "account_links": account_links,
        }
        narrative_input["human_feedback"] = human_feedback
        narrative_input["feedback"] = feedback_step.result if feedback_step.result else {}
        
        narrative_step = self.run_step(
            step_name="Narrative Regeneration (Feedback)",
            agent_name="narrative",
            agent=self.narrative,
            input_data=narrative_input,
        )
        self._cached_narrative_result = narrative_step.result
        yield narrative_step
        
        # ── Step 3: Compliance Re-validation ──
        yield "Re-validating compliance..."
        compliance_input = {
            "narrative": (
                narrative_step.result.model_dump()
                if hasattr(narrative_step.result, "model_dump") and narrative_step.result
                else narrative_step.result if isinstance(narrative_step.result, dict)
                else {}
            ),
            "case_data": working_case.model_dump(),
            "typology_results": typology_results,
        }
        
        compliance_step = self.run_step(
            step_name="Compliance Re-validation (Feedback)",
            agent_name="compliance",
            agent=self.compliance,
            input_data=compliance_input,
        )
        self._cached_compliance_result = compliance_step.result
        yield compliance_step
        
        # ── Step 4: Iterative refinement if needed ──
        if self.enable_iterative_refinement and compliance_step.result:
            compliance_score = getattr(
                compliance_step.result, "overall_score",
                compliance_step.result.get("overall_score", 1.0)
                if isinstance(compliance_step.result, dict) else 1.0
            )
            
            self.planning.initialize_workflow(working_case)
            refinement_decision = self.planning.decide_refinement(
                compliance_score, self.quality_threshold
            )
            
            iteration = 0
            while refinement_decision.action == "refine":
                iteration += 1
                yield f"Auto-refinement iteration {iteration}: {refinement_decision.reasoning}"
                
                auto_feedback_input = {
                    "narrative": (
                        narrative_step.result.model_dump()
                        if hasattr(narrative_step.result, "model_dump") and narrative_step.result
                        else narrative_step.result if isinstance(narrative_step.result, dict)
                        else {}
                    ),
                    "compliance_result": (
                        compliance_step.result.model_dump()
                        if hasattr(compliance_step.result, "model_dump")
                        else compliance_step.result
                    ),
                    "feedback": [{"type": "automated", "content": refinement_decision.reasoning}],
                }
                
                auto_feedback_step = self.run_step(
                    step_name=f"Auto-Refinement {iteration}",
                    agent_name="feedback",
                    agent=self.feedback,
                    input_data=auto_feedback_input,
                )
                yield auto_feedback_step
                
                narrative_input["feedback"] = auto_feedback_step.result if auto_feedback_step.result else {}
                narrative_step = self.run_step(
                    step_name=f"Narrative Regeneration {iteration}",
                    agent_name="narrative",
                    agent=self.narrative,
                    input_data=narrative_input,
                )
                self._cached_narrative_result = narrative_step.result
                yield narrative_step
                
                compliance_input["narrative"] = (
                    narrative_step.result.model_dump()
                    if hasattr(narrative_step.result, "model_dump") and narrative_step.result
                    else narrative_step.result if isinstance(narrative_step.result, dict)
                    else {}
                )
                compliance_step = self.run_step(
                    step_name=f"Compliance Re-validation {iteration}",
                    agent_name="compliance",
                    agent=self.compliance,
                    input_data=compliance_input,
                )
                self._cached_compliance_result = compliance_step.result
                yield compliance_step
                
                compliance_score = getattr(
                    compliance_step.result, "overall_score",
                    compliance_step.result.get("overall_score", 1.0)
                    if isinstance(compliance_step.result, dict) else 1.0
                )
                
                refinement_decision = self.planning.decide_refinement(
                    compliance_score, self.quality_threshold
                )
        
        # ── Step 5: Privacy deanonymization ──
        if self.enable_privacy_guard and narrative_step.result:
            yield "Deanonymizing final narrative..."
            if hasattr(narrative_step.result, "narrative_text") and narrative_step.result.narrative_text:
                narrative_step.result.narrative_text = (
                    self.privacy_guard.deanonymize(narrative_step.result.narrative_text)
                )
            elif isinstance(narrative_step.result, dict) and "narrative_text" in narrative_step.result:
                narrative_step.result["narrative_text"] = (
                    self.privacy_guard.deanonymize(narrative_step.result["narrative_text"])
                )
        
        yield "Feedback refinement complete!"
    
    def apply_feedback(
        self,
        narrative_draft: NarrativeDraft,
        feedback: List[Dict[str, Any]],
        compliance_result: Optional[ComplianceResult] = None,
    ) -> WorkflowStepResult:
        """Apply human feedback to refine the narrative."""
        feedback_input = {
            "narrative": narrative_draft.model_dump(),
            "feedback": feedback,
            "compliance_result": compliance_result.model_dump() if compliance_result else {},
        }
        
        return self.run_step(
            step_name="Feedback Integration",
            agent_name="feedback",
            agent=self.feedback,
            input_data=feedback_input,
        )
