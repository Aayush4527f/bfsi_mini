"""Geographic Anomaly Detection Agent."""

import json
from typing import Any, Dict, List, Set
from collections import Counter
from data.schemas import CaseData
from config.prompt_loader import render_prompt
from .base_typology import BaseTypologyAgent


class GeographicAnomalyAgent(BaseTypologyAgent):
    """Detects location-based inconsistencies and anomalies."""
    
    TYPOLOGY_NAME = "geographic_anomaly"
    TYPOLOGY_DESCRIPTION = """
    Geographic anomaly detection identifies location-based inconsistencies
    in transaction patterns. This includes impossible travel scenarios,
    transactions from unusual locations, or geographic patterns inconsistent
    with the customer's profile.
    """
    
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract geographic data."""
        locations = []
        location_timeline = []
        
        for txn in case_data.transactions:
            loc_info = {
                "date": txn.date.isoformat(),
                "location": txn.location,
                "country": txn.country,
                "ip_address": txn.ip_address,
                "amount": txn.amount,
            }
            if txn.location or txn.country:
                locations.append(txn.location or txn.country)
                location_timeline.append(loc_info)
        
        # Subject home locations
        subject_locations = []
        for subj in case_data.subjects:
            if subj.city or subj.state or subj.country:
                subject_locations.append({
                    "name": subj.name,
                    "city": subj.city,
                    "state": subj.state,
                    "country": subj.country,
                })
        
        location_counts = Counter(locations)
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "unique_locations": list(set(locations)),
            "location_counts": dict(location_counts),
            "location_timeline": location_timeline[:30],
            "subject_locations": subject_locations,
            "total_transactions": len(case_data.transactions),
        }
    
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        return render_prompt("geographic_anomaly", "detection_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "total_transactions": perceived_data['total_transactions'],
            "subject_locations": json.dumps(perceived_data['subject_locations'], indent=2),
            "unique_locations": perceived_data['unique_locations'],
            "location_counts": json.dumps(perceived_data['location_counts'], indent=2),
            "location_timeline": json.dumps(perceived_data['location_timeline'], indent=2),
        })
