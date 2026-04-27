"""Country Risk Detection Agent."""

import json
from typing import Any, Dict, List, Set
from collections import Counter
from data.schemas import CaseData
from config.prompt_loader import render_prompt
from .base_typology import BaseTypologyAgent


class CountryRiskAgent(BaseTypologyAgent):
    """Evaluates transactions linked to high-risk jurisdictions."""
    
    TYPOLOGY_NAME = "country_risk"
    TYPOLOGY_DESCRIPTION = """
    Country risk analysis evaluates transactions involving high-risk or 
    sanctioned jurisdictions. This includes OFAC-sanctioned countries, 
    tax havens, and regions with weak AML controls.
    """
    
    # Known high-risk countries (simplified list)
    HIGH_RISK_COUNTRIES = {
        "NK", "North Korea", "IR", "Iran", "SY", "Syria", "CU", "Cuba",
        "RU", "Russia", "BY", "Belarus", "MM", "Myanmar", "VE", "Venezuela",
        "AF", "Afghanistan", "YE", "Yemen", "LY", "Libya", "SO", "Somalia",
    }
    
    TAX_HAVENS = {
        "KY", "Cayman Islands", "VG", "British Virgin Islands", 
        "PA", "Panama", "CH", "Switzerland", "LU", "Luxembourg",
        "BZ", "Belize", "SC", "Seychelles",
    }
    
    def _extract_relevant_data(self, case_data: CaseData) -> Dict[str, Any]:
        """Extract country-related data."""
        countries = []
        high_risk_txns = []
        
        for txn in case_data.transactions:
            if txn.country:
                countries.append(txn.country)
                if txn.country in self.HIGH_RISK_COUNTRIES or txn.country in self.TAX_HAVENS:
                    high_risk_txns.append({
                        "id": txn.transaction_id,
                        "date": txn.date.isoformat(),
                        "amount": txn.amount,
                        "country": txn.country,
                        "type": txn.transaction_type.value,
                    })
        
        country_counts = Counter(countries)
        
        # Check subject countries
        subject_countries = []
        for subj in case_data.subjects:
            if subj.country:
                subject_countries.append(subj.country)
        
        return {
            "case_id": case_data.case_id,
            "alert_reason": case_data.alert_reason,
            "countries_involved": list(set(countries)),
            "country_transaction_counts": dict(country_counts),
            "high_risk_transactions": high_risk_txns,
            "high_risk_country_count": len(high_risk_txns),
            "subject_countries": subject_countries,
            "total_amount": case_data.total_amount,
            "known_high_risk": list(self.HIGH_RISK_COUNTRIES),
            "known_tax_havens": list(self.TAX_HAVENS),
        }
    
    def get_detection_prompt(self, perceived_data: Dict[str, Any]) -> str:
        total_amt = perceived_data['total_amount']

        return render_prompt("country_risk", "detection_prompt", args={
            "case_id": perceived_data['case_id'],
            "alert_reason": perceived_data['alert_reason'],
            "total_amount": f"${total_amt:,.2f}" if total_amt else "Unknown",
            "countries_involved": perceived_data['countries_involved'],
            "country_transaction_counts": json.dumps(perceived_data['country_transaction_counts'], indent=2),
            "high_risk_country_count": perceived_data['high_risk_country_count'],
            "high_risk_transactions": json.dumps(perceived_data['high_risk_transactions'], indent=2),
            "subject_countries": perceived_data['subject_countries'],
            "known_high_risk": str(perceived_data['known_high_risk'][:10]),
            "known_tax_havens": perceived_data['known_tax_havens'],
        })
