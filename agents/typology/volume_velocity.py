"""Volume Velocity Detection Agent."""

import json
from typing import Any, Dict
from collections import defaultdict
from data.schemas import CaseData
from config.prompt_loader import render_prompt
from .base_typology import BaseTypologyAgent


class VolumeVelocityAgent(BaseTypologyAgent):
    """Detects abnormal transaction frequencies and volumes."""
    
    TYPOLOGY_NAME = "volume_velocity"
    TYPOLOGY_DESCRIPTION = """
    Volume/Velocity analysis detects abnormal transaction frequencies or 
    unusually high volumes in short time periods. This includes sudden spikes
    in activity, rapid succession transactions, or volumes significantly 
    higher than historical averages.
    """
    
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract volume and velocity metrics."""
        # Calculate daily volumes
        daily_volumes = defaultdict(float)
        daily_counts = defaultdict(int)
        
        for txn in case_data.transactions:
            day = txn.date.strftime('%Y-%m-%d')
            daily_volumes[day] += txn.amount
            daily_counts[day] += 1
        
        # Calculate metrics
        amounts = [txn.amount for txn in case_data.transactions]
        avg_amount = sum(amounts) / len(amounts) if amounts else 0
        max_amount = max(amounts) if amounts else 0
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "total_transactions": len(case_data.transactions),
            "total_amount": case_data.total_amount,
            "average_transaction_amount": avg_amount,
            "max_transaction_amount": max_amount,
            "daily_volumes": dict(daily_volumes),
            "daily_counts": dict(daily_counts),
            "date_range": f"{case_data.date_range_start} to {case_data.date_range_end}",
            "subjects": [s.name for s in case_data.subjects],
            "account_typical_amount": (
                case_data.accounts[0].typical_transaction_amount 
                if case_data.accounts and case_data.accounts[0].typical_transaction_amount
                else None
            ),
        }
    
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        total_amt = perceived_data['total_amount']
        avg_amt = perceived_data['average_transaction_amount']
        max_amt = perceived_data['max_transaction_amount']
        typical = perceived_data['account_typical_amount']

        return render_prompt("volume_velocity", "detection_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "total_transactions": perceived_data['total_transactions'],
            "total_amount": f"${total_amt:,.2f}" if total_amt else "Unknown",
            "average_transaction_amount": f"${avg_amt:,.2f}" if avg_amt else "Unknown",
            "max_transaction_amount": f"${max_amt:,.2f}" if max_amt else "Unknown",
            "account_typical_amount": f"${typical:,.2f}" if typical else "Unknown",
            "date_range": perceived_data['date_range'],
            "daily_volumes": json.dumps(perceived_data['daily_volumes'], indent=2),
            "daily_counts": json.dumps(perceived_data['daily_counts'], indent=2),
        })
