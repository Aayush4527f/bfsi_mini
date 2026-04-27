"""
Planning Agent (Central Orchestrator).

Serves as the central orchestrator within the agentic architecture.
Dynamically spawns specialized typology detection agents and external
intelligence agents based on crime detection results, real-time feedback
from operational agents, and structured axiom input.
"""

from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
import time

from core.base_agent import BaseAgent, AgentOutput
from core.llm_client import LLMClient, LLMResponse
from core.memory import MemoryManager
from config.settings import AgentConfig, LLMModel, get_settings
from config.prompt_loader import get_prompt, render_prompt
from data.schemas import CaseData, TypologyResult
from agents.llm_planner import LLMPlanningAgent


@dataclass
class WorkflowStep:
    """A single step in the workflow execution."""
    step_name: str
    agent_name: str
    status: str = "pending"  # pending, running, completed, failed
    input_data: Any = None
    output: Optional[AgentOutput] = None
    execution_time: float = 0.0
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


@dataclass  
class WorkflowState:
    """Current state of the workflow."""
    case_id: str
    current_step: int = 0
    steps: List[WorkflowStep] = field(default_factory=list)
    detected_typologies: List[str] = field(default_factory=list)
    typology_results: Dict[str, Any] = field(default_factory=dict)
    narrative_draft: Optional[str] = None
    compliance_result: Optional[Dict[str, Any]] = None
    external_intelligence: Optional[Dict[str, Any]] = None
    risk_indicators: List[Dict[str, Any]] = field(default_factory=list)
    feedback_history: List[str] = field(default_factory=list)
    iteration_count: int = 0
    max_iterations: int = 3
    quality_scores: List[float] = field(default_factory=list)
    status: str = "initialized"  # initialized, running, completed, failed, refining
    error: Optional[str] = None


@dataclass
class OrchestrationDecision:
    """Decision made by the planning agent."""
    action: str  # spawn_agents, generate_narrative, validate, refine, complete
    agents_to_activate: List[str] = field(default_factory=list)
    priority_order: List[str] = field(default_factory=list)
    reasoning: str = ""
    confidence: float = 0.0
    requires_external_intelligence: bool = False
    requires_refinement: bool = False


class PlanningAgent(BaseAgent):
    """
    Central orchestrator for the Axiom workflow.
    
    Dynamically coordinates:
    1. Crime Detection Agent - Identify potential typologies
    2. External Intelligence Agent - Gather external risk data
    3. Specialized Typology Detection Agents - Based on detection results
    4. Narrative Generation Agent - Draft SAR narrative
    5. Compliance Validation Agent (Agent-as-a-Judge) - Validate quality
    6. Feedback Agent - Integrate human and automated feedback
    
    Supports iterative refinement loops for quality convergence.
    """
    
    # Typology agent names for dynamic spawning
    AVAILABLE_TYPOLOGY_AGENTS = [
        "transaction_fraud",
        "volume_velocity", 
        "country_risk",
        "textual_content",
        "geographic_anomaly",
        "account_health",
        "dispute_pattern",
    ]
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(name="Planning Agent", config=config, **kwargs)
        self.memory = MemoryManager()
        self.workflow_state: Optional[WorkflowState] = None
        self._agents: Dict[str, BaseAgent] = {}
        # Meta-agent for LLM model selection
        self._llm_planner = LLMPlanningAgent(config=config)
    
    def get_system_prompt(self) -> str:
        return get_prompt("planning", "system_prompt")
    
    def register_agent(self, name: str, agent: BaseAgent) -> None:
        """Register an agent for orchestration."""
        self._agents[name] = agent
    
    def get_agent(self, name: str) -> Optional[BaseAgent]:
        """Get a registered agent by name."""
        return self._agents.get(name)
    
    def initialize_workflow(self, case_data: CaseData) -> WorkflowState:
        """Initialize a new workflow for a case."""
        self.workflow_state = WorkflowState(
            case_id=case_data.case_id,
            steps=[
                WorkflowStep(step_name="Crime Detection", agent_name="crime_detection"),
                WorkflowStep(step_name="External Intelligence", agent_name="external_intelligence"),
                WorkflowStep(step_name="Dynamic Typology Analysis", agent_name="typology_agents"),
                WorkflowStep(step_name="Narrative Generation", agent_name="narrative"),
                WorkflowStep(step_name="Compliance Validation", agent_name="compliance"),
                WorkflowStep(step_name="Iterative Refinement", agent_name="feedback"),
            ],
            status="initialized",
        )
        return self.workflow_state
    
    def decide_typology_agents(
        self,
        detected_typologies: List[Dict[str, Any]],
        confidence_threshold: float = 0.3,
    ) -> OrchestrationDecision:
        """
        Dynamically decide which typology agents to spawn based on detection results.
        """
        agents_to_activate = []
        priority_order = []
        requires_external = False
        
        # Sort by confidence (highest first)
        sorted_typologies = sorted(
            detected_typologies,
            key=lambda t: t.get("confidence_score", 0),
            reverse=True,
        )
        
        for t in sorted_typologies:
            typology = t.get("typology", "")
            confidence = t.get("confidence_score", 0)
            
            if confidence >= confidence_threshold and typology in self.AVAILABLE_TYPOLOGY_AGENTS:
                agents_to_activate.append(typology)
                priority_order.append(typology)
            
            # Check if external intelligence is needed
            if typology in ["country_risk", "sanctions_evasion", "terrorist_financing"]:
                requires_external = True
        
        reasoning = (
            f"Selected {len(agents_to_activate)} typology agents from {len(detected_typologies)} "
            f"detected typologies (threshold: {confidence_threshold}). "
            f"External intelligence: {'required' if requires_external else 'not required'}."
        )
        
        return OrchestrationDecision(
            action="spawn_agents",
            agents_to_activate=agents_to_activate,
            priority_order=priority_order,
            reasoning=reasoning,
            confidence=sum(t.get("confidence_score", 0) for t in sorted_typologies) / max(len(sorted_typologies), 1),
            requires_external_intelligence=requires_external,
        )
    
    def decide_refinement(
        self,
        compliance_score: float,
        quality_threshold: float = 0.7,
    ) -> OrchestrationDecision:
        """
        Decide if narrative refinement is needed based on compliance validation.
        """
        if not self.workflow_state:
            return OrchestrationDecision(action="complete", reasoning="No active workflow")
        
        iteration = self.workflow_state.iteration_count
        max_iter = self.workflow_state.max_iterations
        
        self.workflow_state.quality_scores.append(compliance_score)
        
        # Check convergence
        if len(self.workflow_state.quality_scores) >= 2:
            improvement = compliance_score - self.workflow_state.quality_scores[-2]
            if improvement < 0.01:
                return OrchestrationDecision(
                    action="complete",
                    reasoning=f"Quality converged at {compliance_score:.2%} (improvement < 1%)",
                )
        
        if compliance_score >= quality_threshold:
            return OrchestrationDecision(
                action="complete",
                reasoning=f"Quality threshold met: {compliance_score:.2%} >= {quality_threshold:.2%}",
            )
        
        if iteration >= max_iter:
            return OrchestrationDecision(
                action="complete",
                reasoning=f"Max iterations ({max_iter}) reached. Final score: {compliance_score:.2%}",
            )
        
        self.workflow_state.iteration_count += 1
        self.workflow_state.status = "refining"
        
        return OrchestrationDecision(
            action="refine",
            agents_to_activate=["feedback", "narrative", "compliance"],
            reasoning=f"Iteration {iteration + 1}: Score {compliance_score:.2%} < {quality_threshold:.2%}. Refining.",
            requires_refinement=True,
        )
    
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """Perceive the current workflow state and inputs."""
        if isinstance(input_data, CaseData):
            return {
                "case_data": input_data.model_dump(),
                "workflow_state": self.workflow_state.__dict__ if self.workflow_state else None,
            }
        elif isinstance(input_data, dict):
            return input_data
        else:
            return {"input": str(input_data)}
    
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """Determine the next orchestration action."""
        workflow_state = perceived_data.get("workflow_state")
        
        prompt = render_prompt("planning", "reason_prompt", args={
            "workflow_state": str(workflow_state),
        })
        
        return self._call_llm(prompt, use_cot=True)
    
    def act(self, reasoning_result: LLMResponse) -> Dict[str, Any]:
        """Execute the planned orchestration action."""
        return {
            "orchestration_plan": reasoning_result.content,
            "workflow_state": self.workflow_state.__dict__ if self.workflow_state else None,
        }
    
    # ── LLM-driven model selection with fallback ──────────────

    def select_llm_for_phase(
        self,
        phase: str,
        context: Dict[str, Any],
    ) -> LLMModel:
        """Ask the LLM planner which model to use for *phase*.

        Falls back to the planning agent's own configured model when
        the planner cannot produce a valid answer.
        """
        try:
            chosen = self._llm_planner.select_model_for_phase(phase, context)
            if chosen is not None:
                return chosen
        except Exception:
            pass  # fallback below
        return self.config.model  # existing conditional default

    def apply_llm_selection(
        self,
        agent_name: str,
        context: Dict[str, Any],
    ) -> None:
        """Override a registered agent's model using the LLM planner.

        If the planner picks a different model, the target agent's
        ``config.model`` and ``llm_client.default_model`` are updated
        in-place so the next ``agent.execute()`` uses the new model.
        """
        agent = self.get_agent(agent_name)
        if agent is None:
            return

        chosen = self.select_llm_for_phase(agent_name, context)
        if chosen != agent.config.model:
            agent.config.model = chosen
            agent.llm_client.default_model = chosen

    # ── Step execution ───────────────────────────────────────────

    def execute_step(self, step_index: int, input_data: Any) -> AgentOutput:
        """Execute a specific workflow step."""
        if not self.workflow_state:
            raise ValueError("Workflow not initialized")
        
        if step_index >= len(self.workflow_state.steps):
            raise ValueError(f"Invalid step index: {step_index}")
        
        step = self.workflow_state.steps[step_index]
        step.status = "running"
        step.started_at = time.time()
        step.input_data = input_data
        
        agent = self.get_agent(step.agent_name)
        if not agent:
            step.status = "failed"
            raise ValueError(f"Agent not found: {step.agent_name}")

        # Let the LLM planner pick the model for this step (fallback-safe)
        context = {
            "workflow_state": self.workflow_state.__dict__ if self.workflow_state else {},
            "step_name": step.step_name,
        }
        self.apply_llm_selection(step.agent_name, context)
        
        try:
            output = agent.execute(input_data)
            step.output = output
            step.status = "completed"
        except Exception as e:
            step.status = "failed"
            output = AgentOutput(
                agent_name=step.agent_name,
                result=None,
                confidence_score=0.0,
                error=str(e),
            )
            step.output = output
        
        step.completed_at = time.time()
        step.execution_time = step.completed_at - step.started_at
        self.workflow_state.current_step = step_index + 1
        
        return output
    
    def get_workflow_summary(self) -> Dict[str, Any]:
        """Get a summary of the current workflow state."""
        if not self.workflow_state:
            return {"status": "not_initialized"}
        
        return {
            "case_id": self.workflow_state.case_id,
            "status": self.workflow_state.status,
            "current_step": self.workflow_state.current_step,
            "total_steps": len(self.workflow_state.steps),
            "steps": [
                {
                    "name": s.step_name,
                    "agent": s.agent_name,
                    "status": s.status,
                    "execution_time": s.execution_time,
                }
                for s in self.workflow_state.steps
            ],
            "detected_typologies": self.workflow_state.detected_typologies,
            "iteration_count": self.workflow_state.iteration_count,
            "quality_scores": self.workflow_state.quality_scores,
            "has_external_intelligence": self.workflow_state.external_intelligence is not None,
            "risk_indicators_count": len(self.workflow_state.risk_indicators),
            "error": self.workflow_state.error,
        }
