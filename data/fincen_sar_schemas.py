"""
FinCEN SAR (Suspicious Activity Report) data schemas.

Based on FinCEN SAR Electronic Filing Instructions (Version 1.2, October 2012).
These schemas model the complete FinCEN SAR form structure (Parts I-V)
for electronic filing compliance.
"""

from datetime import datetime, date
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, field_validator


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Enumerations
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class FilingType(str, Enum):
    """Item 1: Type of filing."""
    INITIAL = "initial"
    CORRECT_AMEND = "correct_amend"
    CONTINUING = "continuing"
    JOINT = "joint"


class TINType(str, Enum):
    """Item 14/56/81: TIN type."""
    EIN = "EIN"
    SSN_ITIN = "SSN-ITIN"
    FOREIGN = "Foreign"


class Gender(str, Enum):
    """Item 5: Gender."""
    MALE = "Male"
    FEMALE = "Female"
    UNKNOWN = "Unknown"


class IDType(str, Enum):
    """Item 15: Form of identification."""
    UNKNOWN = "Unknown"
    DRIVERS_LICENSE = "Driver's license/state ID"
    PASSPORT = "Passport"
    ALIEN_REGISTRATION = "Alien registration"
    OTHER = "Other"


class SubjectRole(str, Enum):
    """Item 25: Subject's role in suspicious activity."""
    PURCHASER_SENDER = "Purchaser/Sender"
    PAYEE_RECEIVER = "Payee/Receiver"
    BOTH = "Both"


class RelationshipStatus(str, Enum):
    """Item 22: Status of insider relationship."""
    CONTINUES = "Relationship continues"
    TERMINATED = "Terminated"
    SUSPENDED_BARRED = "Suspended/barred"
    RESIGNED = "Resigned"


class FinancialInstitutionType(str, Enum):
    """Item 47/82: Type of financial institution."""
    CASINO_CARD_CLUB = "Casino/Card club"
    DEPOSITORY = "Depository institution"
    INSURANCE = "Insurance company"
    MSB = "MSB"
    SECURITIES_FUTURES = "Securities/Futures"
    OTHER = "Other"


class PrimaryFederalRegulator(str, Enum):
    """Item 48/78: Primary federal regulator."""
    CFTC = "CFTC"
    FRB = "FRB"
    FDIC = "FDIC"
    IRS = "IRS"
    NCUA = "NCUA"
    OCC = "OCC"
    SEC = "SEC"
    NOT_APPLICABLE = "Not Applicable"


class InstitutionRole(str, Enum):
    """Item 52/64: Financial institution/branch role in transaction."""
    SELLING = "Selling location"
    PAYING = "Paying location"
    BOTH = "Both"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Suspicious Activity Categories (Items 29-38)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class StructuringActivity(str, Enum):
    """Item 29: Structuring."""
    ALTER_RECORDKEEPING = "Alters transaction to avoid BSA recordkeeping requirement"
    ALTER_CTR = "Alters transaction to avoid CTR requirement"
    CANCEL_TO_AVOID = "Customer cancels transaction to avoid BSA reporting and recordkeeping"
    MULTIPLE_BELOW_RECORDKEEPING = "Multiple transactions below BSA recordkeeping threshold"
    MULTIPLE_BELOW_CTR = "Multiple transactions below CTR threshold"
    SUSPICIOUS_INQUIRY = "Suspicious inquiry regarding BSA reporting or recordkeeping"
    OTHER = "Other"


class TerroristFinancing(str, Enum):
    """Item 30: Terrorist financing."""
    KNOWN_SUSPECTED = "Known or suspected terrorist/terrorist organization"
    OTHER = "Other"


class FraudType(str, Enum):
    """Item 31: Fraud types."""
    ACH = "ACH"
    BUSINESS_LOAN = "Business loan"
    CHECK = "Check"
    CONSUMER_LOAN = "Consumer loan"
    CREDIT_DEBIT_CARD = "Credit/Debit card"
    HEALTHCARE = "Healthcare"
    MAIL = "Mail"
    MASS_MARKETING = "Mass-marketing"
    PYRAMID_SCHEME = "Pyramid scheme"
    WIRE = "Wire"
    OTHER = "Other"


class MoneyLaunderingType(str, Enum):
    """Item 33: Money laundering types."""
    EXCHANGE_BILLS = "Exchanges small bills for large bills or vice versa"
    PHYSICAL_CONDITION = "Suspicion concerning physical condition of funds"
    SOURCE_OF_FUNDS = "Suspicion concerning source of funds"
    SUSPICIOUS_BENEFICIARIES = "Suspicious designation of beneficiaries/assignees/joint owners"
    SUSPICIOUS_EFT_WIRE = "Suspicious EFT/Wire transfers"
    SUSPICIOUS_CURRENCY_EXCHANGE = "Suspicious exchange of currencies"
    SUSPICIOUS_GOVT_PAYMENTS = "Suspicious receipt of government payments/benefits"
    SUSPICIOUS_MULTIPLE_ACCOUNTS = "Suspicious use of multiple accounts"
    SUSPICIOUS_NONCASH = "Suspicious use of noncash monetary instruments"
    STRAW_MAN = "Suspicious use of third-party transactors (straw-man)"
    TRADE_BASED = "Trade Based Money Laundering / Black Market Peso Exchange"
    OUT_OF_PATTERN = "Transaction out of pattern for customer(s)"
    OTHER = "Other"


class IdentificationDocActivity(str, Enum):
    """Item 34: Identification/Documentation."""
    CHANGES_NAME = "Changes spelling or arrangement of name"
    MULTIPLE_SIMILAR = "Multiple individuals with same or similar identities"
    QUESTIONABLE_DOCS = "Provided questionable or false documentation"
    REFUSED_DOCS = "Refused or avoided request for documentation"
    SINGLE_MULTIPLE = "Single individual with multiple identities"
    OTHER = "Other"


class OtherSuspiciousActivity(str, Enum):
    """Item 35: Other suspicious activities."""
    ACCOUNT_TAKEOVER = "Account takeover"
    BRIBERY = "Bribery or gratuity"
    COUNTERFEIT = "Counterfeit instruments"
    ELDER_EXPLOITATION = "Elder financial exploitation"
    EMBEZZLEMENT = "Embezzlement/theft/disappearance of funds"
    FORGERIES = "Forgeries"
    IDENTITY_THEFT = "Identity theft"
    NO_CONCERN_PERFORMANCE = "Little or no concern for product performance/penalties/fees/tax"
    MISUSE_FREE_LOOK = "Misuse of free look/cooling off/right of rescission"
    MISUSE_POSITION = "Misuse of position or self-dealing"
    CORRUPTION_DOMESTIC = "Suspected public/private corruption (domestic)"
    CORRUPTION_FOREIGN = "Suspected public/private corruption (foreign)"
    INFORMAL_VALUE_TRANSFER = "Suspicious use of informal value transfer system"
    MULTIPLE_LOCATIONS = "Suspicious use of multiple transaction locations"
    NO_LAWFUL_PURPOSE = "Transaction with no apparent economic, business, or lawful purpose"
    WORKING_TOGETHER = "Two or more individuals working together"
    UNAUTHORIZED_INTRUSION = "Unauthorized electronic intrusion"
    UNLICENSED_MSB = "Unlicensed or unregistered MSB"
    OTHER = "Other"


class MortgageFraudType(str, Enum):
    """Item 38: Mortgage fraud."""
    APPRAISAL = "Appraisal fraud"
    FORECLOSURE = "Foreclosure fraud"
    LOAN_MODIFICATION = "Loan modification fraud"
    REVERSE_MORTGAGE = "Reverse mortgage fraud"
    OTHER = "Other"


class ProductType(str, Enum):
    """Item 39: Product types involved."""
    BONDS_NOTES = "Bonds/Notes"
    COMMERCIAL_MORTGAGE = "Commercial mortgage"
    COMMERCIAL_PAPER = "Commercial paper"
    CREDIT_CARD = "Credit card"
    DEBIT_CARD = "Debit card"
    FOREX = "Forex transactions"
    FUTURES_OPTIONS = "Futures/Options on futures"
    HEDGE_FUND = "Hedge fund"
    HOME_EQUITY_LOAN = "Home equity loan"
    HOME_EQUITY_LINE = "Home equity line of credit"
    INSURANCE_ANNUITY = "Insurance/Annuity products"
    MUTUAL_FUND = "Mutual fund"
    OPTIONS_SECURITIES = "Options on securities"
    PENNY_STOCKS = "Penny stocks/Microcap securities"
    PREPAID_ACCESS = "Prepaid access"
    RESIDENTIAL_MORTGAGE = "Residential mortgage"
    SECURITY_FUTURES = "Security futures products"
    STOCKS = "Stocks"
    SWAP_HYBRID = "Swap, hybrid or other derivative"
    OTHER = "Other"


class InstrumentType(str, Enum):
    """Item 40: Instrument/payment mechanism types."""
    BANK_CASHIER_CHECK = "Bank/cashier's check"
    FOREIGN_CURRENCY = "Foreign currency"
    FUNDS_TRANSFER = "Funds transfer"
    GAMING_INSTRUMENTS = "Gaming instruments"
    GOVERNMENT_PAYMENT = "Government payment"
    MONEY_ORDERS = "Money orders"
    PERSONAL_BUSINESS_CHECK = "Personal/Business check"
    TRAVELERS_CHECKS = "Travelers checks"
    US_CURRENCY = "U.S. Currency"
    OTHER = "Other"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Part I: Subject Information
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SubjectIdentification(BaseModel):
    """Item 15: Form of identification for subject."""
    id_type: IDType = IDType.UNKNOWN
    id_number: Optional[str] = None
    issuing_state: Optional[str] = None
    issuing_country: Optional[str] = None
    other_description: Optional[str] = None


class SubjectRelationship(BaseModel):
    """Item 21: Relationship of subject to institution."""
    institution_tin: Optional[str] = None
    relationships: List[str] = Field(default_factory=list)  # accountant, agent, customer, etc.
    other_description: Optional[str] = None


class SubjectAccountInfo(BaseModel):
    """Item 24: Financial institution TIN and account numbers."""
    no_known_account: bool = False
    non_us_institution: bool = False
    institution_tin: Optional[str] = None
    account_number: Optional[str] = None
    account_closed: bool = False


class SARSubjectInfo(BaseModel):
    """
    FinCEN SAR Part I: Subject Information.
    Complete subject record per filing instructions.
    """
    # Item 2
    is_entity: bool = False
    all_critical_unknown: bool = False

    # Items 3-5: Name
    last_name_or_entity_name: Optional[str] = None
    last_name_unknown: bool = False
    first_name: Optional[str] = None
    first_name_unknown: bool = False
    middle_name: Optional[str] = None
    suffix: Optional[str] = None
    gender: Optional[Gender] = None

    # Item 6: Alternate name
    alternate_names: List[str] = Field(default_factory=list)

    # Item 7: Occupation / business
    occupation_or_business: Optional[str] = None
    naics_code: Optional[str] = None

    # Items 8-12: Address
    address: Optional[str] = None
    address_unknown: bool = False
    city: Optional[str] = None
    city_unknown: bool = False
    state: Optional[str] = None
    state_unknown: bool = False
    zip_postal_code: Optional[str] = None
    zip_unknown: bool = False
    country_code: Optional[str] = None
    country_unknown: bool = False

    # Item 13-14: TIN
    tin: Optional[str] = None
    tin_unknown: bool = False
    tin_type: Optional[TINType] = None

    # Item 15: Form of identification
    identifications: List[SubjectIdentification] = Field(default_factory=list)

    # Item 16: Date of birth
    date_of_birth: Optional[date] = None
    dob_unknown: bool = False

    # Items 17-18: Phone
    phone_numbers: List[Dict[str, str]] = Field(default_factory=list)

    # Item 19: Email
    email_addresses: List[str] = Field(default_factory=list)

    # Item 19a: Website
    website_urls: List[str] = Field(default_factory=list)

    # Item 20: Corroborative statement
    corroborative_statement: Optional[bool] = None

    # Item 21: Relationship to institution
    relationships: List[SubjectRelationship] = Field(default_factory=list)

    # Item 22-23: Insider status
    relationship_status: Optional[RelationshipStatus] = None
    action_date: Optional[date] = None

    # Item 24: Accounts affected
    accounts_affected: List[SubjectAccountInfo] = Field(default_factory=list)

    # Item 25: Role in suspicious activity
    role: Optional[SubjectRole] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Part II: Suspicious Activity Information
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SuspiciousActivityCategories(BaseModel):
    """Items 29-38: Suspicious activity type checkboxes."""
    structuring: List[StructuringActivity] = Field(default_factory=list)
    terrorist_financing: List[TerroristFinancing] = Field(default_factory=list)
    fraud: List[FraudType] = Field(default_factory=list)
    money_laundering: List[MoneyLaunderingType] = Field(default_factory=list)
    identification_doc: List[IdentificationDocActivity] = Field(default_factory=list)
    other_suspicious: List[OtherSuspiciousActivity] = Field(default_factory=list)
    mortgage_fraud: List[MortgageFraudType] = Field(default_factory=list)
    # Items 36-37: Insurance, Securities handled similarly
    structuring_other: Optional[str] = None
    fraud_other: Optional[str] = None
    money_laundering_other: Optional[str] = None
    other_suspicious_other: Optional[str] = None


class SARSuspiciousActivityInfo(BaseModel):
    """
    FinCEN SAR Part II: Suspicious Activity Information.
    """
    # Item 26: Amount involved
    amount_involved: Optional[float] = None
    amount_unknown: bool = False
    no_amount_involved: bool = False

    # Item 27: Date range
    date_from: Optional[date] = None
    date_to: Optional[date] = None

    # Item 28: Cumulative amount (continuing reports only)
    cumulative_amount: Optional[float] = None

    # Items 29-38: Activity categories
    activity_categories: SuspiciousActivityCategories = Field(
        default_factory=SuspiciousActivityCategories
    )

    # Item 39: Product types
    product_types: List[ProductType] = Field(default_factory=list)
    product_type_other: Optional[str] = None

    # Item 40: Instrument types
    instrument_types: List[InstrumentType] = Field(default_factory=list)
    instrument_type_other: Optional[str] = None

    # Item 41: Commodity type
    commodity_types: List[str] = Field(default_factory=list)

    # Item 42: Product/instrument description
    product_descriptions: List[str] = Field(default_factory=list)

    # Item 43: Market where traded
    markets_traded: List[str] = Field(default_factory=list)

    # Item 44: IP Address
    ip_addresses: List[str] = Field(default_factory=list)

    # Item 45: CUSIP number
    cusip_numbers: List[str] = Field(default_factory=list)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Part III: Financial Institution Where Activity Occurred
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class BranchInfo(BaseModel):
    """Items 64-70: Branch information."""
    branch_role: Optional[InstitutionRole] = None
    address: Optional[str] = None
    rssd_number: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_postal_code: Optional[str] = None
    country: Optional[str] = None


class SARFinancialInstitution(BaseModel):
    """
    FinCEN SAR Part III: Information about Financial Institution
    Where Activity Occurred.
    """
    # Item 47: Type
    institution_type: Optional[FinancialInstitutionType] = None
    institution_type_other: Optional[str] = None

    # Item 48: Primary federal regulator
    primary_regulator: Optional[PrimaryFederalRegulator] = None

    # Item 49: Casino type (if applicable)
    gaming_type: Optional[str] = None

    # Item 50: Securities/Futures type
    securities_futures_types: List[str] = Field(default_factory=list)

    # Item 51: Identification number
    identification_type: Optional[str] = None  # CRD, IARD, NFA, RSSD, SEC
    identification_number: Optional[str] = None

    # Item 52: Role in transaction
    role_in_transaction: Optional[InstitutionRole] = None

    # Item 53: Legal name
    legal_name: Optional[str] = None
    legal_name_unknown: bool = False

    # Item 54: Alternate name
    alternate_name: Optional[str] = None

    # Item 55-56: TIN
    tin: Optional[str] = None
    tin_unknown: bool = False
    tin_type: Optional[TINType] = None

    # Items 57-61: Address
    address: Optional[str] = None
    address_unknown: bool = False
    city: Optional[str] = None
    city_unknown: bool = False
    state: Optional[str] = None
    zip_postal_code: Optional[str] = None
    zip_unknown: bool = False
    country: Optional[str] = None

    # Item 62: Internal control number
    internal_control_number: Optional[str] = None

    # Item 63: Loss to institution
    loss_amount: Optional[float] = None

    # Items 64-70: Branch information
    branches: List[BranchInfo] = Field(default_factory=list)
    no_branch_activity: bool = False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Part IV: Filing Institution Contact Information
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class SARFilingInstitution(BaseModel):
    """
    FinCEN SAR Part IV: Filing Institution Contact Information.
    """
    # Item 78: Primary federal regulator
    primary_regulator: Optional[PrimaryFederalRegulator] = None

    # Item 79: Filer name
    filer_name: Optional[str] = None

    # Items 80-81: TIN
    tin: Optional[str] = None
    tin_type: Optional[TINType] = None

    # Item 82: Type of institution
    institution_type: Optional[FinancialInstitutionType] = None
    institution_type_other: Optional[str] = None

    # Item 83: Securities/Futures type
    securities_futures_types: List[str] = Field(default_factory=list)

    # Item 84: Identification number
    identification_type: Optional[str] = None
    identification_number: Optional[str] = None

    # Items 85-89: Address
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_postal_code: Optional[str] = None
    country: Optional[str] = None

    # Item 90: Alternate name
    alternate_name: Optional[str] = None

    # Item 91: Internal control number
    internal_control_number: Optional[str] = None

    # Items 92-95: Law enforcement contact
    le_contact_agency: Optional[str] = None
    le_contact_name: Optional[str] = None
    le_contact_phone: Optional[str] = None
    le_contact_phone_ext: Optional[str] = None
    le_contact_date: Optional[date] = None

    # Item 96: Contact office
    contact_office: Optional[str] = None

    # Item 97: Contact phone
    contact_phone: Optional[str] = None
    contact_phone_ext: Optional[str] = None

    # Item 98: Date filed
    date_filed: Optional[date] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Complete FinCEN SAR Filing
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class FinCENSARFiling(BaseModel):
    """
    Complete FinCEN SAR filing record combining all parts.
    This is the master schema used for generating and validating
    FinCEN-compliant SAR filings.
    """
    # Item 1: Filing type
    filing_types: List[FilingType] = Field(default_factory=lambda: [FilingType.INITIAL])
    prior_report_dcn_bsa_id: Optional[str] = None

    # Part I: Subject information (one or more subjects)
    subjects: List[SARSubjectInfo] = Field(default_factory=list)

    # Part II: Suspicious activity information
    suspicious_activity: SARSuspiciousActivityInfo = Field(
        default_factory=SARSuspiciousActivityInfo
    )

    # Part III: Financial institutions where activity occurred
    financial_institutions: List[SARFinancialInstitution] = Field(default_factory=list)

    # Part IV: Filing institution
    filing_institution: SARFilingInstitution = Field(
        default_factory=SARFilingInstitution
    )

    # Part V: Narrative
    narrative_text: str = ""

    # Validation metadata
    validation_errors: List[str] = Field(default_factory=list)
    validation_warnings: List[str] = Field(default_factory=list)
    is_valid: bool = False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Validation helpers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Prohibited words (General Instruction 11)
PROHIBITED_WORDS = [
    "AKA", "COMPUTER GENERATED", "CUSTOMER", "DBA", "NON CUSTOMER",
    "NONE", "NOT APPLICABLE", "OTHER", "SAME", "SAME AS ABOVE",
    "SEE ABOVE", "SEE NARRATIVE", "SIGNATURE CARD", "T/A", "UNKNOWN",
    "VARIOUS", "XX",
]

# Filing institutions required to file SARs
REQUIRED_FILERS = [
    "Banks (31 CFR §1020.320)",
    "Bank/Financial Holding Companies (12 CFR § 225.4)",
    "Casinos and Card Clubs (31 CFR § 1021.320)",
    "Money Services Businesses (31 CFR § 1022.320)",
    "Brokers or Dealers in Securities (31 CFR § 1023.320)",
    "Mutual Funds (31 CFR § 1024.320)",
    "Insurance Companies (31 CFR § 1025.320)",
    "Futures Commission Merchants/Introducing Brokers (31 CFR § 1026.320)",
    "Residential Mortgage Lenders and Originators (31 CFR § 1029.320)",
]

# Filing thresholds
FILING_THRESHOLDS = {
    "general": 5000,       # $5,000 for most institutions
    "msb": 2000,           # $2,000 for MSBs
    "insider_abuse": 0,    # Any amount for insider abuse (banks)
    "no_suspect": 25000,   # $25,000 when no suspect identified (banks)
    "ctr_threshold": 10000, # $10,000 CTR threshold
}

# Filing deadlines
FILING_DEADLINES = {
    "initial_detection": 30,      # 30 days from initial detection
    "no_suspect_extension": 60,   # 60 days max if no suspect
    "continuing_review": 90,      # 90-day review for continuing activity
    "continuing_deadline": 120,   # 120 days from prior SAR for continuing
}


def validate_fincen_sar(filing: FinCENSARFiling) -> List[str]:
    """
    Validate a FinCEN SAR filing against regulatory requirements.
    Returns a list of validation errors.
    """
    errors = []

    # Filing type validation
    if not filing.filing_types:
        errors.append("Item 1: At least one filing type must be selected")

    if FilingType.CORRECT_AMEND in filing.filing_types or FilingType.CONTINUING in filing.filing_types:
        if not filing.prior_report_dcn_bsa_id:
            errors.append("Item 1e: Prior report DCN/BSA ID required for corrected/amended/continuing reports")

    if FilingType.JOINT in filing.filing_types:
        if len(filing.financial_institutions) < 2:
            errors.append("Joint report requires at least two financial institutions in Part III")

    # Part I: Subject validation
    if not filing.subjects:
        errors.append("Part I: At least one subject record is required")

    for i, subj in enumerate(filing.subjects, 1):
        prefix = f"Part I Subject {i}"
        if not subj.all_critical_unknown:
            if not subj.last_name_or_entity_name and not subj.last_name_unknown:
                errors.append(f"{prefix} Item 3: Last name/entity name required or mark unknown")
            if not subj.is_entity and not subj.first_name and not subj.first_name_unknown:
                errors.append(f"{prefix} Item 4: First name required or mark unknown")

        # Joint filing restriction: no insider subjects
        if FilingType.JOINT in filing.filing_types:
            insider_roles = {"Director", "Employee", "Officer", "Owner or Controlling Shareholder"}
            for rel in subj.relationships:
                if insider_roles.intersection(set(rel.relationships)):
                    errors.append(
                        f"{prefix}: Joint filing prohibited when subject has insider relationship"
                    )

    # Part II: Suspicious activity validation
    sa = filing.suspicious_activity
    if sa.amount_involved is None and not sa.amount_unknown and not sa.no_amount_involved:
        errors.append("Part II Item 26: Amount involved required, or mark unknown/no amount")

    if not sa.date_from:
        errors.append("Part II Item 27: Suspicious activity start date is required")

    if FilingType.CONTINUING in filing.filing_types and sa.cumulative_amount is None:
        errors.append("Part II Item 28: Cumulative amount required for continuing reports")

    # Part III: Financial institution validation
    if not filing.financial_institutions:
        errors.append("Part III: At least one financial institution record is required")

    for i, fi in enumerate(filing.financial_institutions, 1):
        prefix = f"Part III Institution {i}"
        if not fi.institution_type:
            errors.append(f"{prefix} Item 47: Institution type is required")
        if not fi.primary_regulator:
            errors.append(f"{prefix} Item 48: Primary federal regulator is required")
        if not fi.legal_name and not fi.legal_name_unknown:
            errors.append(f"{prefix} Item 53: Legal name required or mark unknown")
        if not fi.tin and not fi.tin_unknown:
            errors.append(f"{prefix} Item 55: TIN required or mark unknown")

    # Part IV: Filing institution validation
    fi = filing.filing_institution
    if not fi.primary_regulator:
        errors.append("Part IV Item 78: Primary federal regulator is required")
    if not fi.filer_name:
        errors.append("Part IV Item 79: Filer name is required")
    if not fi.tin:
        errors.append("Part IV Item 80: Filer TIN is required")
    if not fi.contact_office:
        errors.append("Part IV Item 96: Contact office is required")
    if not fi.contact_phone:
        errors.append("Part IV Item 97: Contact phone is required")

    # Part V: Narrative validation
    if not filing.narrative_text or len(filing.narrative_text.strip()) < 100:
        errors.append("Part V: Narrative is required and must be substantive")

    # Check for prohibited words in non-narrative fields
    _check_prohibited_words(filing, errors)

    return errors


def _check_prohibited_words(filing: FinCENSARFiling, errors: List[str]) -> None:
    """Check for prohibited words in text fields (per General Instruction 11)."""
    for i, subj in enumerate(filing.subjects, 1):
        for field_name in ["last_name_or_entity_name", "first_name", "middle_name",
                           "occupation_or_business", "address", "city"]:
            value = getattr(subj, field_name, None)
            if value:
                upper = value.upper().strip()
                for word in PROHIBITED_WORDS:
                    if upper == word or upper == word.replace(" ", ""):
                        errors.append(
                            f"Part I Subject {i}: Prohibited word '{word}' in {field_name}"
                        )
