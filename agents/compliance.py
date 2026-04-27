"""
Compliance Validation Agent (Agent-as-a-Judge).
Validates SAR narratives for quality and regulatory compliance.
"""

from typing import Any, Dict, List, Optional
import json
import logging

from core.base_agent import BaseAgent

logger = logging.getLogger(__name__)
from core.llm_client import LLMResponse
from core.memory import MemoryManager
from config.settings import AgentConfig
from config.prompt_loader import get_prompt, render_prompt
from data.schemas import NarrativeDraft, ComplianceResult, ComplianceCheck
from utils.helpers import extract_json_from_text


class ComplianceValidationAgent(BaseAgent):
    """
    Agent-as-a-Judge for validating SAR narrative quality.
    
    Evaluates narratives for:
    - Semantic coherence
    - Regulatory compliance
    - Completeness
    - Factual accuracy
    """
    
    COMPLIANCE_CHECKS = [
        "subject_identification",
        "activity_description",
        "timeline_clarity",
        "amount_accuracy",
        "typology_alignment",
        "regulatory_language",
        "no_tipping_off",
        "evidence_citation",
    ]
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(name="Compliance Validation Agent", config=config, **kwargs)
        self.memory = MemoryManager()
    
    def get_system_prompt(self) -> str:
        return get_prompt("compliance", "system_prompt")
    
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """Parse narrative and context for evaluation."""
        if isinstance(input_data, dict):
            return input_data
        elif isinstance(input_data, NarrativeDraft):
            return {
                "narrative": input_data.model_dump(),
            }
        else:
            return {"narrative_text": str(input_data)}
    
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """Evaluate the narrative using LLM as judge."""
        narrative = perceived_data.get("narrative", {})
        narrative_text = narrative.get("full_narrative", "") if isinstance(narrative, dict) else str(narrative)
        
        case_data = perceived_data.get("case_data", {})
        typology_results = perceived_data.get("typology_results", [])
        
        # Extract FinCEN filing data if available
        fincen_filing = {}
        if isinstance(narrative, dict):
            fincen_filing = narrative.get("fincen_filing", {})
        fincen_filing_data = json.dumps(fincen_filing, indent=2, default=str)[:2000] if fincen_filing else "Not available"
        
        prompt = render_prompt("compliance", "reason_prompt", args={
            "narrative_text": narrative_text,
            "case_data": json.dumps(case_data, indent=2, default=str)[:2000],
            "typology_results": json.dumps(typology_results, indent=2, default=str)[:1000],
            "fincen_filing_data": fincen_filing_data,
        })
        
        return self._call_llm(prompt, use_cot=True)
    
    def act(self, reasoning_result: LLMResponse) -> ComplianceResult:
        """Parse evaluation into ComplianceResult."""
        try:
            content = reasoning_result.content

            # Robustly extract JSON from (potentially noisy) LLM output
            result = extract_json_from_text(
                content,
                expected_keys={"checks", "overall_score", "overall_passed"},
            )

            if result is None:
                # Default result
                logger.warning(
                    "Compliance agent: could not extract JSON from LLM response "
                    "(length=%d). First 500 chars: %s",
                    len(content), content[:500],
                )
                result = {
                    "checks": [],
                    "overall_score": 0.5,
                    "overall_passed": False,
                    "issues": ["Could not parse evaluation"],
                    "suggestions": [],
                    "reasoning": content,
                }
            
            checks = []
            for check in result.get("checks", []):
                checks.append(ComplianceCheck(
                    check_name=check.get("check_name", "unknown"),
                    passed=check.get("passed", False),
                    score=float(check.get("score", 0.5)),
                    details=check.get("details", ""),
                ))
            
            return ComplianceResult(
                overall_score=float(result.get("overall_score", 0.5)),
                passed=result.get("overall_passed", False),
                checks=checks,
                issues=result.get("issues", []),
                suggestions=result.get("suggestions", []),
                semantic_coherence_score=float(result.get("semantic_coherence_score", 0.5)),
                regulatory_alignment_score=float(result.get("regulatory_alignment_score", 0.5)),
                completeness_score=float(result.get("completeness_score", 0.5)),
                reasoning=result.get("reasoning", ""),
            )
            
        except Exception as e:
            return ComplianceResult(
                overall_score=0.0,
                passed=False,
                issues=[f"Error during evaluation: {str(e)}"],
                reasoning=reasoning_result.content,
            )
    
    def calculate_confidence(self, result: Any) -> float:
        """Return the overall compliance score."""
        if isinstance(result, ComplianceResult):
            return result.overall_score
        return 0.5
