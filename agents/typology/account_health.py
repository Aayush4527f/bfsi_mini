"""Account Health Assessment Agent."""

import json
from typing import Any, Dict, List
from data.schemas import CaseData
from config.prompt_loader import render_prompt
from .base_typology import BaseTypologyAgent


class AccountHealthAgent(BaseTypologyAgent):
    """Assesses account history for potential compromise or misuse."""
    
    TYPOLOGY_NAME = "account_health"
    TYPOLOGY_DESCRIPTION = """
    Account health assessment evaluates the overall integrity of accounts
    involved in the case. This includes detecting account takeover indicators,
    dormant account reactivation, unusual profile changes, or accounts
    being used inconsistently with their stated purpose.
    """
    
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract account health data."""
        account_data = []
        for acct in case_data.accounts:
            account_data.append({
                "id": acct.account_id,
                "type": acct.account_type,
                "status": acct.status,
                "opened_date": acct.opened_date.isoformat() if acct.opened_date else None,
                "balance": acct.balance,
                "avg_monthly_balance": acct.average_monthly_balance,
                "typical_amount": acct.typical_transaction_amount,
                "risk_score": acct.risk_score,
                "risk_flags": acct.risk_flags,
                "linked_accounts": acct.linked_accounts,
            })
        
        # Subject KYC status
        subject_data = []
        for subj in case_data.subjects:
            subject_data.append({
                "name": subj.name,
                "customer_since": subj.customer_since.isoformat() if subj.customer_since else None,
                "kyc_status": subj.kyc_status,
                "risk_rating": subj.risk_rating.value,
                "accounts": subj.accounts,
            })
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "accounts": account_data,
            "subjects": subject_data,
            "transaction_count": len(case_data.transactions),
            "total_amount": case_data.total_amount,
        }
    
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        total_amt = perceived_data['total_amount']

        return render_prompt("account_health", "detection_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "transaction_count": perceived_data['transaction_count'],
            "total_amount": f"${total_amt:,.2f}" if total_amt else "Unknown",
            "accounts": json.dumps(perceived_data['accounts'], indent=2),
            "subjects": json.dumps(perceived_data['subjects'], indent=2),
        })
