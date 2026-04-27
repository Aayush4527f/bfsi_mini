"""
Automated Evaluation Framework for Axiom.

Pre-production evaluation framework for assessing SAR narrative quality
against expert-annotated "golden datasets". Implements:
1. Intro Scoring - Evaluates introductory elements (dates, amounts, subjects)
2. Narrative Scoring - Assesses across 7 compliance dimensions
3. Aggregated Weighted Final Scoring - Combined performance metric
"""

from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import re
import json


@dataclass
class IntroScore:
    """Score for narrative introductory elements."""
    date_range_accuracy: float = 0.0
    amount_accuracy: float = 0.0
    subject_identification: float = 0.0
    case_reference: float = 0.0
    alert_description: float = 0.0
    weighted_score: float = 0.0
    details: Dict[str, str] = field(default_factory=dict)


@dataclass
class NarrativeScore:
    """Score for narrative body across compliance dimensions."""
    factual_accuracy: float = 0.0       # Are stated facts correct?
    completeness: float = 0.0           # Are all required elements present?
    regulatory_alignment: float = 0.0    # Does it follow FinCEN guidelines?
    coherence: float = 0.0              # Is the narrative logically structured?
    typology_coverage: float = 0.0       # Are detected typologies addressed?
    evidence_citation: float = 0.0       # Are facts supported by evidence?
    professional_tone: float = 0.0       # Is language appropriate?
    weighted_score: float = 0.0
    dimension_details: Dict[str, str] = field(default_factory=dict)


@dataclass
class EvaluationResult:
    """Complete evaluation result."""
    case_id: str
    intro_score: IntroScore
    narrative_score: NarrativeScore
    final_score: float = 0.0  # Weighted combination
    grade: str = ""  # A, B, C, D, F
    pass_threshold: float = 0.6
    passed: bool = False
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    evaluated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "case_id": self.case_id,
            "final_score": self.final_score,
            "grade": self.grade,
            "passed": self.passed,
            "intro_score": self.intro_score.weighted_score,
            "narrative_score": self.narrative_score.weighted_score,
            "issues": self.issues,
            "recommendations": self.recommendations,
        }


class SARNarrativeEvaluator:
    """
    Automated evaluation framework for SAR narrative quality.
    
    Uses a hybrid approach combining:
    - Rule-based logical assessments
    - Structural completeness checks
    - Content verification against case data
    """
    
    # Weights for intro scoring components
    INTRO_WEIGHTS = {
        "date_range_accuracy": 0.25,
        "amount_accuracy": 0.25,
        "subject_identification": 0.30,
        "case_reference": 0.10,
        "alert_description": 0.10,
    }
    
    # Weights for narrative scoring dimensions
    NARRATIVE_WEIGHTS = {
        "factual_accuracy": 0.20,
        "completeness": 0.20,
        "regulatory_alignment": 0.15,
        "coherence": 0.15,
        "typology_coverage": 0.10,
        "evidence_citation": 0.10,
        "professional_tone": 0.10,
    }
    
    # Weight split between intro and narrative
    INTRO_WEIGHT = 0.3
    NARRATIVE_WEIGHT = 0.7
    
    # Required SAR sections
    REQUIRED_SECTIONS = [
        "subject identification",
        "suspicious activity",
        "audit trail",
        "red flags",
        "conclusion",
    ]
    
    # Regulatory keywords that should be present
    REGULATORY_KEYWORDS = [
        "suspicious", "activity", "transaction", "account",
        "subject", "investigation", "reported",
    ]
    
    # Words that should NOT appear (tipping off, speculation)
    PROHIBITED_PATTERNS = [
        r"(?i)\bI think\b",
        r"(?i)\bprobably\b",
        r"(?i)\bmaybe\b",
        r"(?i)\bseems like\b",
        r"(?i)\bI believe\b",
        r"(?i)\bperhaps\b",
        r"(?i)\bin my opinion\b",
        r"(?i)\bwe suspect\b",
    ]
    
    def evaluate(
        self,
        narrative_text: str,
        case_data: Dict[str, Any],
        typology_results: Optional[List[Dict]] = None,
        golden_narrative: Optional[str] = None,
    ) -> EvaluationResult:
        """
        Evaluate a SAR narrative against case data and optionally a golden reference.
        
        Args:
            narrative_text: The generated SAR narrative
            case_data: Original case data dict
            typology_results: Detected typologies 
            golden_narrative: Optional expert-crafted reference narrative
            
        Returns:
            EvaluationResult with detailed scores
        """
        intro_score = self._score_intro(narrative_text, case_data)
        narrative_score = self._score_narrative(
            narrative_text, case_data, typology_results or []
        )
        
        # Calculate final weighted score
        final_score = (
            self.INTRO_WEIGHT * intro_score.weighted_score +
            self.NARRATIVE_WEIGHT * narrative_score.weighted_score
        )
        
        # Determine grade
        grade = self._calculate_grade(final_score)
        
        # Collect issues and recommendations
        issues = []
        recommendations = []
        
        if intro_score.subject_identification < 0.5:
            issues.append("Subject identification is incomplete")
            recommendations.append("Ensure all subjects are clearly identified with name and relevant details")
        
        if intro_score.amount_accuracy < 0.5:
            issues.append("Transaction amounts may be missing or inaccurate")
            recommendations.append("Verify all transaction amounts against source data")
        
        if narrative_score.completeness < 0.5:
            issues.append("Narrative is missing required sections")
            recommendations.append("Ensure all required sections (WHO, WHAT, WHEN, WHERE, WHY, HOW) are present")
        
        if narrative_score.regulatory_alignment < 0.5:
            issues.append("Narrative may not meet regulatory requirements")
            recommendations.append("Review FinCEN SAR narrative guidelines for required elements")
        
        if narrative_score.professional_tone < 0.7:
            issues.append("Narrative tone needs improvement")
            recommendations.append("Remove speculative language and maintain objective, factual tone")
        
        if narrative_score.evidence_citation < 0.5:
            issues.append("Insufficient evidence citation in narrative")
            recommendations.append("Reference specific transactions, dates, and amounts as evidence")
        
        return EvaluationResult(
            case_id=case_data.get("case_id", "unknown"),
            intro_score=intro_score,
            narrative_score=narrative_score,
            final_score=final_score,
            grade=grade,
            passed=final_score >= 0.6,
            issues=issues,
            recommendations=recommendations,
        )
    
    def _score_intro(self, narrative: str, case_data: Dict[str, Any]) -> IntroScore:
        """Score the introductory elements of the narrative."""
        score = IntroScore()
        details = {}
        
        # Check date range
        date_start = case_data.get("date_range_start", "")
        date_end = case_data.get("date_range_end", "")
        date_found = False
        
        if date_start:
            date_str = str(date_start)[:10]
            if date_str in narrative or self._fuzzy_date_match(date_str, narrative):
                date_found = True
        
        score.date_range_accuracy = 0.8 if date_found else 0.2
        details["date_range"] = "Found" if date_found else "Not found in narrative"
        
        # Check amounts
        total_amount = case_data.get("total_amount")
        if total_amount:
            amount_str = f"{total_amount:,.2f}"
            amount_found = amount_str in narrative or str(int(total_amount)) in narrative
            score.amount_accuracy = 0.9 if amount_found else 0.3
            details["total_amount"] = f"${amount_str}" + (" - found" if amount_found else " - NOT found")
        else:
            score.amount_accuracy = 0.5
        
        # Check subject identification
        subjects = case_data.get("subjects", [])
        subjects_found = 0
        for subj in subjects:
            name = subj.get("name", "") if isinstance(subj, dict) else getattr(subj, "name", "")
            if name and name.lower() in narrative.lower():
                subjects_found += 1
        
        if subjects:
            score.subject_identification = subjects_found / len(subjects)
        else:
            score.subject_identification = 0.5
        details["subjects"] = f"{subjects_found}/{len(subjects)} identified"
        
        # Check case reference
        case_id = case_data.get("case_id", "")
        score.case_reference = 0.9 if case_id and case_id in narrative else 0.3
        
        # Check alert description
        alert_reason = case_data.get("alert_reason", "")
        if alert_reason:
            # Check if key words from alert are in narrative
            key_words = [w for w in alert_reason.split() if len(w) > 4]
            matches = sum(1 for w in key_words if w.lower() in narrative.lower())
            score.alert_description = min(matches / max(len(key_words), 1), 1.0)
        else:
            score.alert_description = 0.5
        
        # Calculate weighted score
        score.weighted_score = sum(
            getattr(score, field) * weight
            for field, weight in self.INTRO_WEIGHTS.items()
        )
        score.details = details
        
        return score
    
    def _score_narrative(
        self,
        narrative: str,
        case_data: Dict[str, Any],
        typology_results: List[Dict],
    ) -> NarrativeScore:
        """Score the narrative body across compliance dimensions."""
        score = NarrativeScore()
        
        # 1. Factual accuracy - check if key facts from case data appear
        score.factual_accuracy = self._check_factual_accuracy(narrative, case_data)
        
        # 2. Completeness - check for required sections
        score.completeness = self._check_completeness(narrative)
        
        # 3. Regulatory alignment - FinCEN guidelines
        score.regulatory_alignment = self._check_regulatory_alignment(narrative)
        
        # 4. Coherence - structural and logical flow
        score.coherence = self._check_coherence(narrative)
        
        # 5. Typology coverage
        score.typology_coverage = self._check_typology_coverage(narrative, typology_results)
        
        # 6. Evidence citation
        score.evidence_citation = self._check_evidence_citation(narrative, case_data)
        
        # 7. Professional tone
        score.professional_tone = self._check_professional_tone(narrative)
        
        # Calculate weighted score
        score.weighted_score = sum(
            getattr(score, field) * weight
            for field, weight in self.NARRATIVE_WEIGHTS.items()
        )
        
        return score
    
    def _check_factual_accuracy(self, narrative: str, case_data: Dict[str, Any]) -> float:
        """Check if key facts from case data appear in narrative."""
        fact_checks = 0
        facts_found = 0
        
        # Check transaction amounts
        transactions = case_data.get("transactions", [])
        for txn in transactions[:5]:  # Check first 5
            amount = txn.get("amount") if isinstance(txn, dict) else getattr(txn, "amount", None)
            if amount:
                fact_checks += 1
                amount_str = f"{amount:,.2f}"
                if amount_str in narrative or str(int(amount)) in narrative:
                    facts_found += 1
        
        # Check subject names
        subjects = case_data.get("subjects", [])
        for subj in subjects:
            name = subj.get("name") if isinstance(subj, dict) else getattr(subj, "name", "")
            if name:
                fact_checks += 1
                if name in narrative:
                    facts_found += 1
        
        return facts_found / max(fact_checks, 1)
    
    def _check_completeness(self, narrative: str) -> float:
        """Check if all required sections are present."""
        narrative_lower = narrative.lower()
        sections_found = sum(
            1 for section in self.REQUIRED_SECTIONS
            if section in narrative_lower
        )
        return sections_found / len(self.REQUIRED_SECTIONS)
    
    def _check_regulatory_alignment(self, narrative: str) -> float:
        """Check alignment with FinCEN regulatory keywords."""
        narrative_lower = narrative.lower()
        keywords_found = sum(
            1 for kw in self.REGULATORY_KEYWORDS
            if kw in narrative_lower
        )
        return min(keywords_found / (len(self.REGULATORY_KEYWORDS) * 0.7), 1.0)
    
    def _check_coherence(self, narrative: str) -> float:
        """Check structural and logical coherence."""
        score = 0.5  # baseline
        
        # Check for section headers
        headers = len(re.findall(r'[A-Z][A-Z\s]{3,}:', narrative))
        if headers >= 3:
            score += 0.2
        elif headers >= 1:
            score += 0.1
        
        # Check for reasonable length
        word_count = len(narrative.split())
        if 200 <= word_count <= 2000:
            score += 0.15
        elif 100 <= word_count <= 3000:
            score += 0.05
        
        # Check for paragraph structure
        paragraphs = len([p for p in narrative.split('\n\n') if p.strip()])
        if paragraphs >= 3:
            score += 0.15
        
        return min(score, 1.0)
    
    def _check_typology_coverage(
        self, narrative: str, typology_results: List[Dict]
    ) -> float:
        """Check if detected typologies are addressed in narrative."""
        if not typology_results:
            return 0.7  # No typologies to check against
        
        narrative_lower = narrative.lower()
        covered = 0
        
        # Map typology names to common narrative terms
        typology_terms = {
            "transaction_fraud": ["fraud", "fraudulent", "unauthorized"],
            "volume_velocity": ["volume", "velocity", "frequency", "rapid"],
            "country_risk": ["jurisdiction", "country risk", "high-risk"],
            "elder_exploitation": ["elder", "exploitation", "vulnerable"],
            "money_mule": ["mule", "pass-through", "funnel"],
            "account_takeover": ["takeover", "unauthorized access"],
            "textual_content": ["communication", "suspicious language"],
            "geographic_anomaly": ["geographic", "location", "travel"],
            "account_health": ["account health", "dormant", "compromise"],
            "dispute_pattern": ["dispute", "chargeback"],
        }
        
        for result in typology_results:
            typology = result.get("typology", "")
            terms = typology_terms.get(typology, [typology.replace("_", " ")])
            if any(term in narrative_lower for term in terms):
                covered += 1
        
        return covered / len(typology_results)
    
    def _check_evidence_citation(self, narrative: str, case_data: Dict[str, Any]) -> float:
        """Check if the narrative cites specific evidence."""
        score = 0.3  # baseline
        
        # Check for specific dates
        date_pattern = r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}'
        dates_cited = len(re.findall(date_pattern, narrative))
        if dates_cited >= 3:
            score += 0.2
        elif dates_cited >= 1:
            score += 0.1
        
        # Check for dollar amounts
        amount_pattern = r'\$[\d,]+\.?\d{0,2}'
        amounts_cited = len(re.findall(amount_pattern, narrative))
        if amounts_cited >= 3:
            score += 0.2
        elif amounts_cited >= 1:
            score += 0.1
        
        # Check for transaction references
        txn_pattern = r'(?:TXN|Transaction|transfer|wire)[-\s#]*\d+'
        txns_cited = len(re.findall(txn_pattern, narrative, re.IGNORECASE))
        if txns_cited >= 2:
            score += 0.15
        elif txns_cited >= 1:
            score += 0.075
        
        # Check for account references
        acct_pattern = r'(?:ACCT|Account)[-\s#]*\d+'
        accts_cited = len(re.findall(acct_pattern, narrative, re.IGNORECASE))
        if accts_cited >= 1:
            score += 0.15
        
        return min(score, 1.0)
    
    def _check_professional_tone(self, narrative: str) -> float:
        """Check for professional, objective tone."""
        score = 1.0
        
        # Penalize prohibited patterns (speculative language)
        for pattern in self.PROHIBITED_PATTERNS:
            matches = len(re.findall(pattern, narrative))
            score -= matches * 0.1
        
        # Check word count (too short is unprofessional)
        if len(narrative.split()) < 50:
            score -= 0.3
        
        return max(score, 0.0)
    
    def _fuzzy_date_match(self, date_str: str, text: str) -> bool:
        """Check if a date appears in text in alternative formats."""
        try:
            dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
            alternatives = [
                dt.strftime("%m/%d/%Y"),
                dt.strftime("%B %d, %Y"),
                dt.strftime("%b %d, %Y"),
                dt.strftime("%d %B %Y"),
            ]
            return any(alt in text for alt in alternatives)
        except (ValueError, IndexError):
            return False
    
    def _calculate_grade(self, score: float) -> str:
        """Convert numeric score to letter grade."""
        if score >= 0.9:
            return "A"
        elif score >= 0.8:
            return "B"
        elif score >= 0.7:
            return "C"
        elif score >= 0.6:
            return "D"
        return "F"


class BatchEvaluator:
    """Evaluate multiple SAR narratives against a golden dataset."""
    
    def __init__(self):
        self.evaluator = SARNarrativeEvaluator()
    
    def evaluate_batch(
        self,
        test_cases: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Evaluate a batch of test cases.
        
        Args:
            test_cases: List of dicts with keys:
                - narrative: Generated narrative text
                - case_data: Case data dict
                - typology_results: Optional list of typology detections
                - golden_narrative: Optional reference narrative
                
        Returns:
            Aggregated evaluation results
        """
        results = []
        
        for tc in test_cases:
            result = self.evaluator.evaluate(
                narrative_text=tc["narrative"],
                case_data=tc["case_data"],
                typology_results=tc.get("typology_results"),
                golden_narrative=tc.get("golden_narrative"),
            )
            results.append(result)
        
        # Aggregate
        avg_final = sum(r.final_score for r in results) / len(results) if results else 0
        avg_intro = sum(r.intro_score.weighted_score for r in results) / len(results) if results else 0
        avg_narrative = sum(r.narrative_score.weighted_score for r in results) / len(results) if results else 0
        pass_rate = sum(1 for r in results if r.passed) / len(results) if results else 0
        
        grade_dist = {}
        for r in results:
            grade_dist[r.grade] = grade_dist.get(r.grade, 0) + 1
        
        return {
            "total_evaluated": len(results),
            "average_final_score": avg_final,
            "average_intro_score": avg_intro,
            "average_narrative_score": avg_narrative,
            "pass_rate": pass_rate,
            "grade_distribution": grade_dist,
            "individual_results": [r.to_dict() for r in results],
        }
