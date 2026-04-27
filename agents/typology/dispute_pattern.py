"""Dispute Pattern Detection Agent."""

import json
from typing import Any, Dict, List
from data.schemas import CaseData, TransactionType
from config.prompt_loader import render_prompt
from .base_typology import BaseTypologyAgent


class DisputePatternAgent(BaseTypologyAgent):
    """Analyzes dispute and chargeback patterns for suspicious activity."""
    
    TYPOLOGY_NAME = "dispute_pattern"
    TYPOLOGY_DESCRIPTION = """
    Dispute pattern analysis examines chargeback and dispute activity for
    signs of fraud. This includes first-party fraud (friendly fraud),
    dispute abuse, and patterns suggesting coordinated chargeback schemes.
    """
    
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract dispute-related data."""
        disputes = []
        chargebacks = []
        refunds = []
        total_transactions = 0
        
        for txn in case_data.transactions:
            total_transactions += 1
            if txn.transaction_type == TransactionType.CHARGEBACK:
                chargebacks.append({
                    "id": txn.transaction_id,
                    "date": txn.date.isoformat(),
                    "amount": txn.amount,
                    "description": txn.description,
                    "status": txn.status,
                })
            elif txn.transaction_type == TransactionType.REFUND:
                refunds.append({
                    "id": txn.transaction_id,
                    "date": txn.date.isoformat(),
                    "amount": txn.amount,
                    "description": txn.description,
                })
            elif "dispute" in (txn.description or "").lower():
                disputes.append({
                    "id": txn.transaction_id,
                    "date": txn.date.isoformat(),
                    "amount": txn.amount,
                    "description": txn.description,
                })
        
        # Calculate rates
        dispute_count = len(disputes) + len(chargebacks)
        dispute_rate = dispute_count / total_transactions if total_transactions > 0 else 0
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "chargebacks": chargebacks,
            "refunds": refunds,
            "disputes": disputes,
            "total_transactions": total_transactions,
            "dispute_count": dispute_count,
            "dispute_rate": dispute_rate,
            "total_chargeback_amount": sum(c["amount"] for c in chargebacks),
            "total_refund_amount": sum(r["amount"] for r in refunds),
        }
    
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        return render_prompt("dispute_pattern", "detection_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "total_transactions": perceived_data['total_transactions'],
            "dispute_count": perceived_data['dispute_count'],
            "dispute_rate": f"{perceived_data['dispute_rate']:.2%}",
            "chargeback_count": len(perceived_data['chargebacks']),
            "chargebacks": json.dumps(perceived_data['chargebacks'], indent=2),
            "total_chargeback_amount": f"${perceived_data['total_chargeback_amount']:,.2f}",
            "refund_count": len(perceived_data['refunds']),
            "refunds": json.dumps(perceived_data['refunds'], indent=2),
            "total_refund_amount": f"${perceived_data['total_refund_amount']:,.2f}",
            "disputes": json.dumps(perceived_data['disputes'], indent=2),
        })
