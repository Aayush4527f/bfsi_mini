"""Pydantic request/response models for the Axiom API."""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class WorkflowRequest(BaseModel):
    """Request to run the full workflow."""
    case_json: str
    crime_model: str = "Llama 3.1 8B"
    planning_model: str = "Llama 3.1 8B"
    narrative_model: str = "Llama 3.1 70B"
    compliance_model: str = "Llama 3.1 70B"
    typology_model: str = "Llama 3.1 8B"
    enable_privacy_guard: bool = True
    enable_external_intelligence: bool = True
    enable_iterative_refinement: bool = True
    max_iterations: int = 3
    quality_threshold: float = 0.7
    temperature: float = 0.1
    top_p: float = 0.9
    top_k: int = 20


class FeedbackRequest(BaseModel):
    """Request to apply feedback and re-run the pipeline."""
    feedback_type: str = "general"
    feedback_original: str = ""
    feedback_suggested: str = ""
    feedback_reason: str = ""
    # Include workflow settings so we can recreate the workflow
    crime_model: str = "Llama 3.1 8B"
    planning_model: str = "Llama 3.1 8B"
    narrative_model: str = "Llama 3.1 70B"
    compliance_model: str = "Llama 3.1 70B"
    typology_model: str = "Llama 3.1 8B"
    enable_privacy_guard: bool = True
    enable_external_intelligence: bool = True
    enable_iterative_refinement: bool = True
    max_iterations: int = 3
    quality_threshold: float = 0.7
    temperature: float = 0.1
    top_p: float = 0.9
    top_k: int = 20


class InlineFeedbackItem(BaseModel):
    """A single inline comment on a highlighted section of the SAR narrative."""
    selected_text: str
    comment: str
    feedback_type: str = "correction"


class InlineFeedbackRequest(BaseModel):
    """Batch request of inline comments from the SAR Narrative page."""
    comments: List[InlineFeedbackItem]
    # Workflow settings
    crime_model: str = "Llama 3.1 8B"
    planning_model: str = "Llama 3.1 8B"
    narrative_model: str = "Llama 3.1 70B"
    compliance_model: str = "Llama 3.1 70B"
    typology_model: str = "Llama 3.1 8B"
    enable_privacy_guard: bool = True
    enable_external_intelligence: bool = True
    enable_iterative_refinement: bool = True
    max_iterations: int = 3
    quality_threshold: float = 0.7
    temperature: float = 0.1
    top_p: float = 0.9
    top_k: int = 20


class SARValidationRequest(BaseModel):
    """Request to validate a FinCEN SAR filing."""
    filing_data: Dict[str, Any]
    institution_type: str = "Depository institution"
    detection_date: Optional[str] = None  # YYYY-MM-DD


class SARValidationResponse(BaseModel):
    """Response from FinCEN SAR validation."""
    is_valid: bool = False
    compliance_score: float = 0.0
    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    info: List[Dict[str, Any]] = []
    summary: Dict[str, Any] = {}


class PromptLogEntry(BaseModel):
    """A single LLM call log with full system + user prompt."""
    agent: str = ""
    step_type: str = ""
    model: str = ""
    system_prompt: str = ""
    user_prompt: str = ""
    response: str = ""
    execution_time: float = 0.0
    error: Optional[str] = None


class WorkflowResponse(BaseModel):
    """Complete workflow response with all tab outputs."""
    steps_table: str = ""
    crime_debug: str = ""
    typology_debug: str = ""
    narrative_output: str = ""
    compliance_output: str = ""
    external_intel_output: str = ""
    privacy_output: str = ""
    llm_debug: str = ""
    raw_output: str = ""
    graph_data: str = ""
    fincen_filing_data: Optional[Dict[str, Any]] = None
    ingestion_info: Optional[Dict[str, Any]] = None
    prompt_logs: List[PromptLogEntry] = []
    error: Optional[str] = None
