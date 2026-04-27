"""
Crime Type Detection Agent.
Identifies potential financial crime typologies from case data.
"""

from typing import Any, Dict, List, Optional
import json

from core.base_agent import BaseAgent, AgentOutput
from core.llm_client import LLMResponse
from core.memory import TypologyMemory
from config.settings import AgentConfig
from config.prompt_loader import get_prompt, render_prompt
from data.schemas import CaseData, TypologyResult, RiskLevel
from utils.helpers import extract_json_from_text


class CrimeDetectionAgent(BaseAgent):
    """
    Agent responsible for detecting potential crime typologies.
    
    Analyzes case data to identify which financial crime types
    may be present, returning ranked typologies with confidence scores.
    """
    
    TYPOLOGIES = [
        "transaction_fraud",
        "volume_velocity",
        "country_risk",
        "elder_exploitation",
        "money_mule",
        "account_takeover",
        "romance_scam",
        "identity_theft",
        "terrorist_financing",
        "sanctions_evasion",
    ]
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(name="Crime Detection Agent", config=config, **kwargs)
        self.typology_memory = TypologyMemory()
    
    def get_system_prompt(self) -> str:
        return get_prompt("crime_detection", "system_prompt")
    
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """Parse and structure the input case data."""
        if isinstance(input_data, CaseData):
            case_data = input_data
        elif isinstance(input_data, dict):
            case_data = CaseData(**input_data)
        else:
            raise ValueError(f"Expected CaseData or dict, got {type(input_data)}")
        
        # Extract key features for analysis
        transaction_summary = self._summarize_transactions(case_data)
        risk_indicators = self._extract_risk_indicators(case_data)
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "subjects": [s.model_dump() for s in case_data.subjects],
            "transaction_count": len(case_data.transactions),
            "total_amount": case_data.total_amount,
            "transaction_summary": transaction_summary,
            "risk_indicators": risk_indicators,
            "date_range": f"{case_data.date_range_start} to {case_data.date_range_end}",
            "typology_patterns": {
                t: self.typology_memory.get_patterns(t) 
                for t in self.TYPOLOGIES[:6]  # Get patterns for main typologies
            },
        }
    
    def _summarize_transactions(self, case_data: CaseData) -> str:
        """Create a summary of transactions for LLM analysis."""
        if not case_data.transactions:
            return "No transactions available."
        
        txns = case_data.transactions[:20]  # Limit for prompt size
        summary_lines = []
        for txn in txns:
            summary_lines.append(
                f"- {txn.date.strftime('%Y-%m-%d')}: {txn.transaction_type.value} "
                f"${txn.amount:,.2f} {txn.description or ''} "
                f"[{txn.country or 'N/A'}] {' '.join(txn.risk_flags)}"
            )
        return "\n".join(summary_lines)
    
    def _extract_risk_indicators(self, case_data: CaseData) -> List[str]:
        """Extract risk indicators from case data."""
        indicators = []
        
        # From transactions
        for txn in case_data.transactions:
            indicators.extend(txn.risk_flags)
        
        # From accounts
        for acct in case_data.accounts:
            indicators.extend(acct.risk_flags)
        
        # From subjects
        for subj in case_data.subjects:
            if subj.pep_status:
                indicators.append("PEP (Politically Exposed Person)")
            if subj.sanctions_hit:
                indicators.append("Sanctions list match")
            if subj.adverse_media:
                indicators.append("Adverse media found")
        
        return list(set(indicators))
    
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """Use LLM to analyze the case and detect typologies."""
        total_amt = perceived_data['total_amount']
        amount_str = f"${total_amt:,.2f}" if total_amt else "Unknown"

        prompt = render_prompt("crime_detection", "reason_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "transaction_count": perceived_data['transaction_count'],
            "total_amount": amount_str,
            "date_range": perceived_data['date_range'],
            "subjects": json.dumps(perceived_data['subjects'], indent=2, default=str),
            "transaction_summary": perceived_data['transaction_summary'],
            "risk_indicators": json.dumps(perceived_data['risk_indicators'], indent=2),
            "typology_patterns": json.dumps(perceived_data['typology_patterns'], indent=2),
        })
        
        return self._call_llm(prompt, use_cot=True)
    
    def act(self, reasoning_result: LLMResponse) -> Dict[str, Any]:
        """Parse LLM response and return structured typology results."""
        try:
            # Try to extract JSON from response
            content = reasoning_result.content
            
            # Robustly extract JSON from LLM output
            result = extract_json_from_text(
                content,
                expected_keys={"detected_typologies", "primary_typology", "overall_risk"},
            )
            if result is None:
                # Fallback if no JSON found
                result = {
                    "detected_typologies": [],
                    "primary_typology": "unknown",
                    "overall_risk": "medium",
                    "summary": content,
                }
            
            # Convert to TypologyResult objects
            typology_results = []
            for t in result.get("detected_typologies", []):
                typology_results.append(TypologyResult(
                    typology=t.get("typology", "unknown"),
                    confidence_score=float(t.get("confidence", 0.5)),
                    detected=True,
                    indicators=t.get("indicators", []),
                    supporting_evidence=t.get("evidence", []),
                    risk_level=RiskLevel(t.get("risk_level", "medium")),
                    reasoning=t.get("reasoning", ""),
                ))
            
            return {
                "typology_results": [t.model_dump() for t in typology_results],
                "primary_typology": result.get("primary_typology", "unknown"),
                "overall_risk": result.get("overall_risk", "medium"),
                "summary": result.get("summary", ""),
                "raw_response": content,
            }
            
        except Exception as e:
            return {
                "typology_results": [],
                "primary_typology": "unknown",
                "overall_risk": "medium",
                "summary": f"Error parsing response: {str(e)}",
                "raw_response": reasoning_result.content,
                "error": str(e),
            }
    
    def calculate_confidence(self, result: Any) -> float:
        """Calculate overall confidence score."""
        if not result or "typology_results" not in result:
            return 0.0
        
        typologies = result["typology_results"]
        if not typologies:
            return 0.3
        
        # Average confidence of detected typologies
        scores = [t["confidence_score"] for t in typologies]
        return sum(scores) / len(scores)
