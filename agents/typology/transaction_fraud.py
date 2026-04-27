"""Transaction Fraud Detection Agent."""

import json
from typing import Any, Dict
from data.schemas import CaseData
from config.prompt_loader import render_prompt
from .base_typology import BaseTypologyAgent


class TransactionFraudAgent(BaseTypologyAgent):
    """Detects suspicious transaction patterns indicating fraud."""
    
    TYPOLOGY_NAME = "transaction_fraud"
    TYPOLOGY_DESCRIPTION = """
    Transaction fraud involves suspicious patterns in financial transactions
    that indicate potential fraudulent activity. This includes unusual transaction
    amounts, frequencies, or destinations that deviate from normal customer behavior.
    """
    
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract transaction-related data."""
        transactions = []
        for txn in case_data.transactions[:30]:  # Limit for prompt size
            transactions.append({
                "id": txn.transaction_id,
                "date": txn.date.isoformat(),
                "amount": txn.amount,
                "type": txn.transaction_type.value,
                "sender": txn.sender_name or txn.sender_account,
                "receiver": txn.receiver_name or txn.receiver_account,
                "location": txn.location,
                "status": txn.status,
                "risk_flags": txn.risk_flags,
                "description": txn.description,
            })
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "transactions": transactions,
            "transaction_count": len(case_data.transactions),
            "total_amount": case_data.total_amount,
            "date_range": f"{case_data.date_range_start} to {case_data.date_range_end}",
            "subjects": [s.name for s in case_data.subjects],
        }
    
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        total_amt = perceived_data['total_amount']
        amount_str = f"${total_amt:,.2f}" if total_amt else "Unknown"

        return render_prompt("transaction_fraud", "detection_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "transaction_count": perceived_data['transaction_count'],
            "total_amount": amount_str,
            "date_range": perceived_data['date_range'],
            "subjects": ', '.join(perceived_data['subjects']),
            "transactions": json.dumps(perceived_data['transactions'], indent=2),
        })
