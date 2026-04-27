"""
Feedback Agent.
Integrates human feedback for narrative refinement.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, field
import json

from core.base_agent import BaseAgent
from core.llm_client import LLMResponse
from config.settings import AgentConfig
from config.prompt_loader import get_prompt, render_prompt
from data.schemas import NarrativeDraft, ComplianceResult
from utils.helpers import extract_json_from_text


@dataclass
class FeedbackEntry:
    """A single feedback entry."""
    timestamp: datetime
    feedback_type: str  # 'correction', 'addition', 'removal', 'style', 'general'
    original_text: str
    suggested_text: str
    reason: str
    applied: bool = False


@dataclass
class FeedbackSession:
    """A feedback session for a narrative."""
    case_id: str
    narrative_version: int
    entries: List[FeedbackEntry] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)


class FeedbackAgent(BaseAgent):
    """
    Agent for integrating human feedback into narrative refinement.
    
    Collects structured feedback and applies it to generate
    improved narrative versions.
    """
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(name="Feedback Agent", config=config, **kwargs)
        self.sessions: Dict[str, FeedbackSession] = {}
    
    def get_system_prompt(self) -> str:
        return get_prompt("feedback", "system_prompt")
    
    def create_session(self, case_id: str, narrative_version: int = 1) -> FeedbackSession:
        """Create a new feedback session."""
        session = FeedbackSession(
            case_id=case_id,
            narrative_version=narrative_version,
        )
        self.sessions[case_id] = session
        return session
    
    def add_feedback(
        self,
        case_id: str,
        feedback_type: str,
        original_text: str,
        suggested_text: str,
        reason: str,
    ) -> FeedbackEntry:
        """Add feedback to a session."""
        if case_id not in self.sessions:
            self.create_session(case_id)
        
        entry = FeedbackEntry(
            timestamp=datetime.now(),
            feedback_type=feedback_type,
            original_text=original_text,
            suggested_text=suggested_text,
            reason=reason,
        )
        self.sessions[case_id].entries.append(entry)
        return entry
    
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """Parse narrative and feedback."""
        if isinstance(input_data, dict):
            return input_data
        
        return {"input": str(input_data)}
    
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """Apply feedback to improve the narrative."""
        narrative = perceived_data.get("narrative", {})
        narrative_text = (
            narrative.get("full_narrative", "") 
            if isinstance(narrative, dict) 
            else str(narrative)
        )
        
        feedback_entries = perceived_data.get("feedback", [])
        compliance_result = perceived_data.get("compliance_result", {})
        
        # Format feedback
        feedback_str = ""
        for i, fb in enumerate(feedback_entries, 1):
            if isinstance(fb, dict):
                feedback_str += f"""
{i}. Type: {fb.get('feedback_type', 'general')}
   Original: {fb.get('original_text', 'N/A')}
   Suggested: {fb.get('suggested_text', 'N/A')}
   Reason: {fb.get('reason', 'No reason provided')}
"""
            elif isinstance(fb, FeedbackEntry):
                feedback_str += f"""
{i}. Type: {fb.feedback_type}
   Original: {fb.original_text}
   Suggested: {fb.suggested_text}
   Reason: {fb.reason}
"""
        
        # Format compliance issues
        compliance_issues = ""
        if isinstance(compliance_result, dict):
            issues = compliance_result.get("issues", [])
            suggestions = compliance_result.get("suggestions", [])
            compliance_issues = f"""
COMPLIANCE ISSUES:
{chr(10).join('- ' + i for i in issues)}

COMPLIANCE SUGGESTIONS:
{chr(10).join('- ' + s for s in suggestions)}
"""
        
        prompt = render_prompt("feedback", "reason_prompt", args={
            "narrative_text": narrative_text,
            "feedback_str": feedback_str if feedback_str else "No specific feedback provided.",
            "compliance_issues": compliance_issues,
        })
        
        return self._call_llm(prompt, use_cot=True)
    
    def act(self, reasoning_result: LLMResponse) -> Dict[str, Any]:
        """Parse refined narrative."""
        try:
            content = reasoning_result.content
            
            # Robustly extract JSON from LLM output
            result = extract_json_from_text(
                content,
                expected_keys={"revised_narrative", "changes_applied", "changes_summary"},
            )
            if result is None:
                result = {
                    "revised_narrative": content,
                    "changes_applied": [],
                    "changes_summary": "Could not parse structured response",
                    "version": 1,
                }
            
            return {
                "revised_narrative": result.get("revised_narrative", content),
                "changes_applied": result.get("changes_applied", []),
                "changes_summary": result.get("changes_summary", ""),
                "version": result.get("version", 1),
                "success": True,
            }
            
        except Exception as e:
            return {
                "revised_narrative": "",
                "changes_applied": [],
                "changes_summary": f"Error: {str(e)}",
                "version": 0,
                "success": False,
                "error": str(e),
            }
    
    def get_session_history(self, case_id: str) -> List[Dict[str, Any]]:
        """Get feedback history for a case."""
        session = self.sessions.get(case_id)
        if not session:
            return []
        
        return [
            {
                "timestamp": e.timestamp.isoformat(),
                "type": e.feedback_type,
                "original": e.original_text,
                "suggested": e.suggested_text,
                "reason": e.reason,
                "applied": e.applied,
            }
            for e in session.entries
        ]
