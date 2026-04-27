"""
Data schemas for Axiom.
Pydantic models for transactions, accounts, cases, and outputs.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    """Types of financial transactions."""
    TRANSFER = "transfer"
    WITHDRAWAL = "withdrawal"
    DEPOSIT = "deposit"
    PAYMENT = "payment"
    PURCHASE = "purchase"
    REFUND = "refund"
    CHARGEBACK = "chargeback"
    ACH = "ach"
    WIRE = "wire"
    CRYPTO = "crypto"
    CASH = "cash"
    CHECK = "check"
    INTERNATIONAL_WIRE = "international_wire"


class RiskLevel(str, Enum):
    """Risk level indicators."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IntelligenceSourceType(str, Enum):
    """Types of external intelligence sources."""
    OFAC_SDN = "ofac_sdn"
    UN_SANCTIONS = "un_sanctions"
    EU_SANCTIONS = "eu_sanctions"
    PEP_DATABASE = "pep_database"
    ADVERSE_MEDIA = "adverse_media"
    FINCEN_ADVISORY = "fincen_advisory"
    FATF_WATCHLIST = "fatf_watchlist"
    INTERPOL = "interpol"


class Transaction(BaseModel):
    """A single financial transaction."""
    transaction_id: str
    date: datetime
    amount: float
    currency: str = "USD"
    transaction_type: TransactionType
    sender_account: Optional[str] = None
    receiver_account: Optional[str] = None
    sender_name: Optional[str] = None
    receiver_name: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    ip_address: Optional[str] = None
    device_id: Optional[str] = None
    merchant_category: Optional[str] = None
    description: Optional[str] = None
    status: str = "completed"
    risk_flags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Account(BaseModel):
    """Account information."""
    account_id: str
    account_type: str  # checking, savings, business, etc.
    owner_id: str
    opened_date: Optional[datetime] = None
    status: str = "active"
    balance: Optional[float] = None
    average_monthly_balance: Optional[float] = None
    typical_transaction_amount: Optional[float] = None
    risk_score: Optional[float] = None
    risk_flags: List[str] = Field(default_factory=list)
    linked_accounts: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Customer(BaseModel):
    """Customer/Subject KYC profile."""
    customer_id: str
    name: str
    date_of_birth: Optional[datetime] = None
    ssn_last_four: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "US"
    phone: Optional[str] = None
    email: Optional[str] = None
    occupation: Optional[str] = None
    employer: Optional[str] = None
    annual_income: Optional[float] = None
    customer_since: Optional[datetime] = None
    kyc_status: str = "verified"
    risk_rating: RiskLevel = RiskLevel.LOW
    pep_status: bool = False  # Politically Exposed Person
    sanctions_hit: bool = False
    adverse_media: bool = False
    accounts: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CommunicationRecord(BaseModel):
    """Communication or note associated with the case."""
    date: datetime
    type: str  # email, call, chat, note
    content: str
    parties: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CaseData(BaseModel):
    """
    Aggregated case data for SAR generation.
    Contains all information needed for investigation.
    """
    case_id: str
    alert_date: datetime
    alert_reason: str
    alert_source: str
    subjects: List[Customer] = Field(default_factory=list)
    accounts: List[Account] = Field(default_factory=list)
    transactions: List[Transaction] = Field(default_factory=list)
    communications: List[CommunicationRecord] = Field(default_factory=list)
    total_amount: Optional[float] = None
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None
    initial_risk_score: Optional[float] = None
    assigned_axiom: Optional[str] = None
    priority: RiskLevel = RiskLevel.MEDIUM
    notes: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    def summary(self) -> str:
        """Generate a text summary of the case."""
        subjects_str = ", ".join([s.name for s in self.subjects]) if self.subjects else "Unknown"
        return f"""Case ID: {self.case_id}
Alert Date: {self.alert_date}
Alert Reason: {self.alert_reason}
Subjects: {subjects_str}
Number of Transactions: {len(self.transactions)}
Total Amount: ${self.total_amount:,.2f} if self.total_amount else "Unknown"
Date Range: {self.date_range_start} to {self.date_range_end}
Priority: {self.priority.value}"""


class TypologyResult(BaseModel):
    """Result from a typology detection agent."""
    typology: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    detected: bool
    indicators: List[str] = Field(default_factory=list)
    supporting_evidence: List[str] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.MEDIUM
    reasoning: str = ""
    execution_time: float = 0.0


class NarrativeDraft(BaseModel):
    """Generated SAR narrative draft with FinCEN filing data."""
    case_id: str
    version: int = 1
    
    # Narrative sections (Part V)
    subject_identification: str = ""
    suspicious_activity_summary: str = ""
    audit_trail: str = ""
    red_flags: List[str] = Field(default_factory=list)
    conclusion: str = ""
    
    # Full narrative
    full_narrative: str = ""
    narrative_text: str = ""  # Alias for full_narrative used by privacy guard
    
    # FinCEN SAR structured filing data (Parts I-IV)
    fincen_filing: Dict[str, Any] = Field(default_factory=dict)
    
    # Metadata
    typologies_addressed: List[str] = Field(default_factory=list)
    confidence_score: float = 0.0
    word_count: int = 0
    generated_at: datetime = Field(default_factory=datetime.now)
    
    # Chain of thought reasoning
    reasoning_steps: List[str] = Field(default_factory=list)
    
    # Audit trail — explains WHY each section was written
    audit_annotations: List[Dict[str, Any]] = Field(default_factory=list)


class ComplianceCheck(BaseModel):
    """A single compliance check result."""
    check_name: str
    passed: bool
    score: float = Field(ge=0.0, le=1.0)
    details: str = ""


class ComplianceResult(BaseModel):
    """Result from compliance validation agent."""
    overall_score: float = Field(ge=0.0, le=1.0)
    passed: bool
    checks: List[ComplianceCheck] = Field(default_factory=list)
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    semantic_coherence_score: float = 0.0
    regulatory_alignment_score: float = 0.0
    completeness_score: float = 0.0
    reasoning: str = ""


# ── New schemas for extended architecture ──


class ExternalIntelligenceHit(BaseModel):
    """A single hit from an external intelligence source."""
    source: IntelligenceSourceType
    entity_name: str
    match_score: float = Field(ge=0.0, le=1.0)
    details: str = ""
    list_name: Optional[str] = None
    last_updated: Optional[datetime] = None
    risk_level: RiskLevel = RiskLevel.MEDIUM


class ExternalIntelligenceReport(BaseModel):
    """Full external intelligence report for a case."""
    case_id: str
    hits: List[ExternalIntelligenceHit] = Field(default_factory=list)
    sanctions_clear: bool = True
    pep_matches: List[str] = Field(default_factory=list)
    adverse_media_mentions: List[str] = Field(default_factory=list)
    overall_risk: RiskLevel = RiskLevel.LOW
    sources_checked: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)


class RiskIndicatorSchema(BaseModel):
    """Structured risk indicator extracted from case data."""
    category: str  # transactional, behavioral, geographic, temporal, textual
    indicator: str
    severity: str  # low, medium, high, critical
    evidence: str = ""
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)


class AccountNetworkSchema(BaseModel):
    """Account network analysis results."""
    total_accounts: int = 0
    clusters: int = 0
    hub_accounts: List[str] = Field(default_factory=list)
    risk_score: float = Field(ge=0.0, le=1.0, default=0.0)
    links: List[Dict[str, Any]] = Field(default_factory=list)


class PrivacyGuardReport(BaseModel):
    """Report from the privacy guard layer."""
    entities_found: int = 0
    class_1_entities: int = 0  # Critical PII (SSN, account numbers)
    class_2_entities: int = 0  # Sensitive PII (names, emails)
    anonymized: bool = False
    deanonymized: bool = False
    entity_types: List[str] = Field(default_factory=list)


class EvaluationScore(BaseModel):
    """Evaluation score for a SAR narrative."""
    intro_score: float = Field(ge=0.0, le=1.0, default=0.0)
    narrative_score: float = Field(ge=0.0, le=1.0, default=0.0)
    final_score: float = Field(ge=0.0, le=1.0, default=0.0)
    grade: str = "F"
    component_scores: Dict[str, float] = Field(default_factory=dict)
    reasoning: str = ""


class WorkflowConfig(BaseModel):
    """Configuration for a workflow run."""
    enable_privacy_guard: bool = True
    enable_external_intelligence: bool = True
    enable_iterative_refinement: bool = True
    max_refinement_iterations: int = 3
    quality_threshold: float = 0.7
    typology_confidence_threshold: float = 0.3
    selected_typologies: Optional[List[str]] = None
    skip_typology: bool = False
