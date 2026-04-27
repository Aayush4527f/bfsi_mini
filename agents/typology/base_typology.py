"""
Base Typology Agent.
Abstract base class for all specialized typology detection agents.
"""

from abc import abstractmethod
from typing import Any, Dict, List, Optional
import json

from core.base_agent import BaseAgent
from core.llm_client import LLMResponse
from core.memory import TypologyMemory
from config.settings import AgentConfig
from config.prompt_loader import get_prompt, render_prompt
from data.schemas import CaseData, TypologyResult, RiskLevel
from utils.helpers import extract_json_from_text


class BaseTypologyAgent(BaseAgent):
    """
    Base class for specialized typology detection agents.
    
    Each typology agent focuses on detecting a specific type of
    financial crime pattern in the case data.
    """
    
    # Override in subclasses
    TYPOLOGY_NAME: str = "unknown"
    TYPOLOGY_DESCRIPTION: str = ""
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(
            name=f"{self.TYPOLOGY_NAME.replace('_', ' ').title()} Detection Agent",
            config=config,
            **kwargs
        )
        self.typology_memory = TypologyMemory()
    
    @abstractmethod
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        """Return the specific detection prompt for this typology."""
        pass
    
    def get_system_prompt(self) -> str:
        patterns = self.typology_memory.get_patterns(self.TYPOLOGY_NAME)
        patterns_str = "\n".join(f"- {p}" for p in patterns)
        
        return render_prompt("base_typology", "system_prompt", args={
            "typology_name": self.TYPOLOGY_NAME.replace('_', ' '),
            "typology_description": self.TYPOLOGY_DESCRIPTION,
            "patterns_str": patterns_str,
        })
    
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """Parse case data for typology-specific analysis."""
        if isinstance(input_data, CaseData):
            case_data = input_data
        elif isinstance(input_data, dict):
            if "case_data" in input_data:
                case_data = CaseData(**input_data["case_data"])
            else:
                case_data = CaseData(**input_data)
        else:
            raise ValueError(f"Expected CaseData or dict, got {type(input_data)}")
        
        return self._extract_relevant_data(case_data)
    
    @abstractmethod
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract data relevant to this typology from the case."""
        pass
    
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """Analyze data for typology patterns."""
        prompt = self.get_detection_prompt(perceived_data)
        return self._call_llm(prompt, use_cot=True)
    
    def act(self, reasoning_result: LLMResponse) -> TypologyResult:
        """Parse LLM response into TypologyResult."""
        try:
            content = reasoning_result.content
            
            # Robustly extract JSON from LLM output
            result = extract_json_from_text(
                content,
                expected_keys={"confidence", "detected", "indicators", "risk_level"},
            )
            if result is None:
                # Fallback parsing
                result = self._parse_text_response(content)
            
            return TypologyResult(
                typology=self.TYPOLOGY_NAME,
                confidence_score=float(result.get("confidence", 0.5)),
                detected=result.get("detected", False),
                indicators=result.get("indicators", []),
                supporting_evidence=result.get("evidence", []),
                risk_level=RiskLevel(result.get("risk_level", "medium")),
                reasoning=result.get("reasoning", content),
            )
            
        except Exception as e:
            return TypologyResult(
                typology=self.TYPOLOGY_NAME,
                confidence_score=0.0,
                detected=False,
                indicators=[],
                supporting_evidence=[],
                risk_level=RiskLevel.LOW,
                reasoning=f"Error parsing response: {str(e)}\n\nRaw: {reasoning_result.content}",
            )
    
    def _parse_text_response(self, content: str) -> Dict[str, Any]:
        """Fallback parser for non-JSON responses."""
        content_lower = content.lower()
        
        # Simple heuristics
        detected = any(word in content_lower for word in ["detected", "found", "identified", "yes", "present"])
        
        # Estimate confidence
        if "high confidence" in content_lower or "strongly" in content_lower:
            confidence = 0.85
        elif "moderate" in content_lower or "likely" in content_lower:
            confidence = 0.65
        elif "low confidence" in content_lower or "possibly" in content_lower:
            confidence = 0.35
        else:
            confidence = 0.5
        
        # Estimate risk
        if "critical" in content_lower or "severe" in content_lower:
            risk_level = "critical"
        elif "high risk" in content_lower or "significant" in content_lower:
            risk_level = "high"
        elif "low risk" in content_lower or "minimal" in content_lower:
            risk_level = "low"
        else:
            risk_level = "medium"
        
        return {
            "detected": detected,
            "confidence": confidence,
            "risk_level": risk_level,
            "indicators": [],
            "evidence": [],
            "reasoning": content,
        }
    
    def calculate_confidence(self, result: Any) -> float:
        """Return the confidence score from the result."""
        if isinstance(result, TypologyResult):
            return result.confidence_score
        return 0.5
