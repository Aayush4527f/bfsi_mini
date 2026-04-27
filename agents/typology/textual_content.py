"""Textual Content Detection Agent."""

import json
from typing import Any, Dict, List
from data.schemas import CaseData
from config.prompt_loader import render_prompt
from .base_typology import BaseTypologyAgent


class TextualContentAgent(BaseTypologyAgent):
    """Identifies anomalies in textual communications and transaction notes."""
    
    TYPOLOGY_NAME = "textual_content"
    TYPOLOGY_DESCRIPTION = """
    Textual content analysis uses NLP to identify suspicious language patterns
    in communications, transaction descriptions, and notes. This includes
    keywords related to illegal activity, urgency language, or coded messages.
    """
    
    SUSPICIOUS_KEYWORDS = [
        "urgent", "wire", "cash", "bitcoin", "crypto", "untraceable",
        "offshore", "tax free", "no questions", "confidential", "secret",
        "investment", "guaranteed", "lottery", "inheritance", "prince",
        "help", "emergency", "hospital", "accident", "jail", "bail",
    ]
    
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract textual content for analysis."""
        # Transaction descriptions
        transaction_texts = []
        for txn in case_data.transactions:
            if txn.description:
                transaction_texts.append({
                    "id": txn.transaction_id,
                    "date": txn.date.isoformat(),
                    "text": txn.description,
                    "amount": txn.amount,
                })
        
        # Communication records
        communications = []
        for comm in case_data.communications:
            communications.append({
                "date": comm.date.isoformat(),
                "type": comm.type,
                "content": comm.content[:500],  # Truncate long content
                "parties": comm.parties,
            })
        
        # Subject notes
        subject_notes = []
        for subj in case_data.subjects:
            subject_notes.extend(subj.notes)
        
        # Case notes
        case_notes = case_data.notes
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "transaction_texts": transaction_texts[:20],
            "communications": communications[:10],
            "subject_notes": subject_notes[:10],
            "case_notes": case_notes[:10],
            "suspicious_keywords": self.SUSPICIOUS_KEYWORDS,
        }
    
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        return render_prompt("textual_content", "detection_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "transaction_texts": json.dumps(perceived_data['transaction_texts'], indent=2),
            "communications": json.dumps(perceived_data['communications'], indent=2),
            "subject_notes": perceived_data['subject_notes'],
            "case_notes": perceived_data['case_notes'],
            "suspicious_keywords": perceived_data['suspicious_keywords'],
        })
