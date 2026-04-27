"""
Data Ingestion & Structuring Layer for Axiom.

Operates independently of the central orchestration component.
Systematically ingests raw alert data—transaction records, account metadata,
customer identifiers, and risk signals—and transforms it into structured
summaries (CaseData) for the downstream pipeline.
"""

from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from dataclasses import dataclass, field
import json
import csv
import io

from data.schemas import (
    CaseData, Transaction, Account, Customer, CommunicationRecord,
    TransactionType, RiskLevel,
)


@dataclass
class IngestionResult:
    """Result of data ingestion."""
    case_data: Optional[CaseData] = None
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    raw_record_count: int = 0
    parsed_record_count: int = 0
    success: bool = False


class DataIngestionLayer:
    """
    Data Ingestion & Structuring Layer.
    
    Ingests raw alert data from various formats and transforms
    it into structured CaseData for downstream processing.
    
    Supported input formats:
    - JSON (structured and semi-structured)
    - CSV transaction records
    - Dictionary/API payloads
    - Free-text alert descriptions
    """
    
    # Transaction type mapping from various source formats
    TRANSACTION_TYPE_MAP = {
        "transfer": TransactionType.TRANSFER,
        "xfer": TransactionType.TRANSFER,
        "wire": TransactionType.WIRE,
        "wire_transfer": TransactionType.WIRE,
        "withdrawal": TransactionType.WITHDRAWAL,
        "withdraw": TransactionType.WITHDRAWAL,
        "deposit": TransactionType.DEPOSIT,
        "dep": TransactionType.DEPOSIT,
        "payment": TransactionType.PAYMENT,
        "pay": TransactionType.PAYMENT,
        "purchase": TransactionType.PURCHASE,
        "buy": TransactionType.PURCHASE,
        "refund": TransactionType.REFUND,
        "chargeback": TransactionType.CHARGEBACK,
        "cb": TransactionType.CHARGEBACK,
        "ach": TransactionType.ACH,
        "crypto": TransactionType.CRYPTO,
        "cryptocurrency": TransactionType.CRYPTO,
        "bitcoin": TransactionType.CRYPTO,
    }
    
    RISK_LEVEL_MAP = {
        "low": RiskLevel.LOW,
        "medium": RiskLevel.MEDIUM,
        "med": RiskLevel.MEDIUM,
        "high": RiskLevel.HIGH,
        "critical": RiskLevel.CRITICAL,
        "crit": RiskLevel.CRITICAL,
        "severe": RiskLevel.CRITICAL,
    }
    
    def ingest_json(self, json_str: str) -> IngestionResult:
        """
        Ingest from JSON string.
        Handles both fully structured CaseData format and semi-structured formats.
        """
        result = IngestionResult()
        
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            result.errors.append(f"Invalid JSON: {e}")
            return result
        
        return self.ingest_dict(data)
    
    def ingest_dict(self, data: Dict[str, Any]) -> IngestionResult:
        """
        Ingest from a dictionary.
        Attempts to construct CaseData from various dict formats.
        """
        result = IngestionResult()
        
        try:
            # Try direct CaseData construction first
            if self._is_case_data_format(data):
                case_data = CaseData(**data)
                result.case_data = case_data
                result.success = True
                result.parsed_record_count = len(case_data.transactions)
                result.raw_record_count = result.parsed_record_count
                return result
            
            # Otherwise, parse from semi-structured format
            case_data = self._parse_semi_structured(data, result)
            if case_data:
                result.case_data = case_data
                result.success = True
            
        except Exception as e:
            result.errors.append(f"Ingestion error: {e}")
        
        return result
    
    def ingest_csv_transactions(
        self,
        csv_content: str,
        case_id: str = "CASE-AUTO",
        alert_reason: str = "Auto-ingested from CSV",
    ) -> IngestionResult:
        """
        Ingest transactions from CSV format.
        
        Expected columns: date, amount, type, sender, receiver, description, country, etc.
        """
        result = IngestionResult()
        transactions = []
        
        try:
            reader = csv.DictReader(io.StringIO(csv_content))
            for i, row in enumerate(reader):
                result.raw_record_count += 1
                try:
                    txn = self._parse_csv_transaction(row, i)
                    if txn:
                        transactions.append(txn)
                        result.parsed_record_count += 1
                except Exception as e:
                    result.warnings.append(f"Row {i+1}: {e}")
            
            if transactions:
                total_amount = sum(t.amount for t in transactions)
                dates = [t.date for t in transactions]
                
                result.case_data = CaseData(
                    case_id=case_id,
                    alert_date=datetime.now(),
                    alert_reason=alert_reason,
                    alert_source="CSV Import",
                    transactions=transactions,
                    total_amount=total_amount,
                    date_range_start=min(dates),
                    date_range_end=max(dates),
                )
                result.success = True
            else:
                result.errors.append("No valid transactions parsed from CSV")
                
        except Exception as e:
            result.errors.append(f"CSV parsing error: {e}")
        
        return result
    
    def ingest_alert(
        self,
        alert_text: str,
        case_id: str = "CASE-AUTO",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> IngestionResult:
        """
        Ingest from a free-text alert description.
        Creates a minimal CaseData with the alert info.
        """
        result = IngestionResult()
        
        try:
            result.case_data = CaseData(
                case_id=case_id,
                alert_date=datetime.now(),
                alert_reason=alert_text,
                alert_source="Alert Text Import",
                priority=RiskLevel.MEDIUM,
                notes=[alert_text],
                metadata=metadata or {},
            )
            result.success = True
            result.raw_record_count = 1
            result.parsed_record_count = 1
            
        except Exception as e:
            result.errors.append(f"Alert ingestion error: {e}")
        
        return result
    
    def enrich_case_data(self, case_data: CaseData) -> CaseData:
        """
        Enrich case data with computed fields.
        
        Adds:
        - Total amount if not set
        - Date range if not set
        - Initial risk score if not set
        """
        # Compute total amount
        if case_data.total_amount is None and case_data.transactions:
            case_data.total_amount = sum(t.amount for t in case_data.transactions)
        
        # Compute date range
        if case_data.transactions:
            dates = [t.date for t in case_data.transactions]
            if case_data.date_range_start is None:
                case_data.date_range_start = min(dates)
            if case_data.date_range_end is None:
                case_data.date_range_end = max(dates)
        
        # Compute initial risk score if not set
        if case_data.initial_risk_score is None:
            case_data.initial_risk_score = self._compute_initial_risk(case_data)
        
        return case_data
    
    def _is_case_data_format(self, data: Dict[str, Any]) -> bool:
        """Check if data matches CaseData format."""
        required_fields = {"case_id", "alert_date", "alert_reason", "alert_source"}
        return required_fields.issubset(set(data.keys()))
    
    def _parse_semi_structured(
        self, data: Dict[str, Any], result: IngestionResult
    ) -> Optional[CaseData]:
        """Parse semi-structured data into CaseData."""
        # Extract case-level fields
        case_id = data.get("case_id") or data.get("id") or data.get("alert_id") or "CASE-AUTO"
        alert_reason = data.get("alert_reason") or data.get("reason") or data.get("description") or ""
        alert_source = data.get("alert_source") or data.get("source") or "Unknown"
        
        # Parse alert date
        alert_date_str = data.get("alert_date") or data.get("date") or data.get("created_at")
        alert_date = self._parse_date(alert_date_str) if alert_date_str else datetime.now()
        
        # Parse transactions
        transactions = []
        raw_txns = data.get("transactions") or data.get("txns") or []
        for i, txn_data in enumerate(raw_txns):
            result.raw_record_count += 1
            try:
                txn = self._parse_transaction_dict(txn_data, i)
                if txn:
                    transactions.append(txn)
                    result.parsed_record_count += 1
            except Exception as e:
                result.warnings.append(f"Transaction {i}: {e}")
        
        # Parse subjects/customers
        subjects = []
        raw_subjects = data.get("subjects") or data.get("customers") or data.get("parties") or []
        for sub_data in raw_subjects:
            try:
                subject = self._parse_customer_dict(sub_data)
                if subject:
                    subjects.append(subject)
            except Exception as e:
                result.warnings.append(f"Subject parse error: {e}")
        
        # Parse accounts
        accounts = []
        raw_accounts = data.get("accounts") or []
        for acct_data in raw_accounts:
            try:
                account = self._parse_account_dict(acct_data)
                if account:
                    accounts.append(account)
            except Exception as e:
                result.warnings.append(f"Account parse error: {e}")
        
        # Build CaseData
        total_amount = sum(t.amount for t in transactions) if transactions else None
        dates = [t.date for t in transactions] if transactions else []
        
        priority_str = data.get("priority") or data.get("risk_level") or "medium"
        priority = self.RISK_LEVEL_MAP.get(priority_str.lower(), RiskLevel.MEDIUM)
        
        return CaseData(
            case_id=case_id,
            alert_date=alert_date,
            alert_reason=alert_reason,
            alert_source=alert_source,
            subjects=subjects,
            accounts=accounts,
            transactions=transactions,
            total_amount=total_amount,
            date_range_start=min(dates) if dates else None,
            date_range_end=max(dates) if dates else None,
            priority=priority,
            notes=data.get("notes", []),
            metadata=data.get("metadata", {}),
        )
    
    def _parse_transaction_dict(self, data: Dict[str, Any], index: int) -> Optional[Transaction]:
        """Parse a single transaction from a dictionary."""
        txn_type_str = (data.get("transaction_type") or data.get("type") or "payment").lower()
        txn_type = self.TRANSACTION_TYPE_MAP.get(txn_type_str, TransactionType.PAYMENT)
        
        date_str = data.get("date") or data.get("timestamp") or data.get("created_at")
        date = self._parse_date(date_str) if date_str else datetime.now()
        
        amount = float(data.get("amount", 0))
        
        return Transaction(
            transaction_id=data.get("transaction_id") or data.get("id") or f"TXN-{index:04d}",
            date=date,
            amount=amount,
            currency=data.get("currency", "USD"),
            transaction_type=txn_type,
            sender_account=data.get("sender_account") or data.get("from_account"),
            receiver_account=data.get("receiver_account") or data.get("to_account"),
            sender_name=data.get("sender_name") or data.get("from"),
            receiver_name=data.get("receiver_name") or data.get("to"),
            location=data.get("location"),
            country=data.get("country"),
            ip_address=data.get("ip_address") or data.get("ip"),
            device_id=data.get("device_id"),
            merchant_category=data.get("merchant_category") or data.get("mcc"),
            description=data.get("description") or data.get("memo"),
            status=data.get("status", "completed"),
            risk_flags=data.get("risk_flags", []),
            metadata=data.get("metadata", {}),
        )
    
    def _parse_customer_dict(self, data: Dict[str, Any]) -> Optional[Customer]:
        """Parse a customer from a dictionary."""
        customer_since_str = data.get("customer_since")
        dob_str = data.get("date_of_birth") or data.get("dob")
        
        risk_str = (data.get("risk_rating") or "low").lower()
        risk_rating = self.RISK_LEVEL_MAP.get(risk_str, RiskLevel.LOW)
        
        return Customer(
            customer_id=data.get("customer_id") or data.get("id") or "UNKNOWN",
            name=data.get("name") or "Unknown",
            date_of_birth=self._parse_date(dob_str) if dob_str else None,
            ssn_last_four=data.get("ssn_last_four"),
            address=data.get("address"),
            city=data.get("city"),
            state=data.get("state"),
            country=data.get("country", "US"),
            phone=data.get("phone"),
            email=data.get("email"),
            occupation=data.get("occupation"),
            employer=data.get("employer"),
            annual_income=float(data["annual_income"]) if data.get("annual_income") else None,
            customer_since=self._parse_date(customer_since_str) if customer_since_str else None,
            kyc_status=data.get("kyc_status", "verified"),
            risk_rating=risk_rating,
            pep_status=data.get("pep_status", False),
            sanctions_hit=data.get("sanctions_hit", False),
            adverse_media=data.get("adverse_media", False),
            accounts=data.get("accounts", []),
            notes=data.get("notes", []),
        )
    
    def _parse_account_dict(self, data: Dict[str, Any]) -> Optional[Account]:
        """Parse an account from a dictionary."""
        opened_str = data.get("opened_date")
        
        return Account(
            account_id=data.get("account_id") or data.get("id") or "UNKNOWN",
            account_type=data.get("account_type") or data.get("type") or "checking",
            owner_id=data.get("owner_id") or data.get("customer_id") or "UNKNOWN",
            opened_date=self._parse_date(opened_str) if opened_str else None,
            status=data.get("status", "active"),
            balance=float(data["balance"]) if data.get("balance") else None,
            average_monthly_balance=float(data["average_monthly_balance"]) if data.get("average_monthly_balance") else None,
            typical_transaction_amount=float(data["typical_transaction_amount"]) if data.get("typical_transaction_amount") else None,
            risk_score=float(data["risk_score"]) if data.get("risk_score") else None,
            risk_flags=data.get("risk_flags", []),
            linked_accounts=data.get("linked_accounts", []),
        )
    
    def _parse_csv_transaction(self, row: Dict[str, str], index: int) -> Optional[Transaction]:
        """Parse a transaction from a CSV row."""
        txn_type_str = (row.get("type") or row.get("transaction_type") or "payment").lower()
        txn_type = self.TRANSACTION_TYPE_MAP.get(txn_type_str, TransactionType.PAYMENT)
        
        date_str = row.get("date") or row.get("timestamp")
        date = self._parse_date(date_str) if date_str else datetime.now()
        
        amount_str = (row.get("amount") or "0").replace("$", "").replace(",", "")
        amount = float(amount_str)
        
        risk_flags_str = row.get("risk_flags") or ""
        risk_flags = [f.strip() for f in risk_flags_str.split(",") if f.strip()]
        
        return Transaction(
            transaction_id=row.get("transaction_id") or row.get("id") or f"TXN-CSV-{index:04d}",
            date=date,
            amount=amount,
            currency=row.get("currency", "USD"),
            transaction_type=txn_type,
            sender_account=row.get("sender_account") or row.get("from_account"),
            receiver_account=row.get("receiver_account") or row.get("to_account"),
            sender_name=row.get("sender_name") or row.get("from"),
            receiver_name=row.get("receiver_name") or row.get("to"),
            location=row.get("location"),
            country=row.get("country"),
            description=row.get("description") or row.get("memo"),
            risk_flags=risk_flags,
        )
    
    def _parse_date(self, date_input: Any) -> datetime:
        """Parse date from various formats."""
        if isinstance(date_input, datetime):
            return date_input
        
        if isinstance(date_input, str):
            formats = [
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d",
                "%m/%d/%Y",
                "%m/%d/%Y %H:%M:%S",
                "%d/%m/%Y",
                "%Y%m%d",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(date_input.split("+")[0].split("Z")[0], fmt)
                except ValueError:
                    continue
            
            raise ValueError(f"Unable to parse date: {date_input}")
        
        raise ValueError(f"Invalid date type: {type(date_input)}")
    
    def _compute_initial_risk(self, case_data: CaseData) -> float:
        """Compute an initial risk score based on case characteristics."""
        score = 0.3  # baseline
        
        # Number of transactions
        txn_count = len(case_data.transactions)
        if txn_count > 20:
            score += 0.1
        if txn_count > 50:
            score += 0.1
        
        # Total amount
        if case_data.total_amount:
            if case_data.total_amount > 50000:
                score += 0.1
            if case_data.total_amount > 100000:
                score += 0.1
        
        # Risk flags on transactions 
        all_flags = set()
        for txn in case_data.transactions:
            all_flags.update(txn.risk_flags)
        if len(all_flags) > 3:
            score += 0.1
        if len(all_flags) > 6:
            score += 0.1
        
        # Subject risk ratings
        for subj in case_data.subjects:
            if subj.risk_rating == RiskLevel.HIGH:
                score += 0.05
            if subj.sanctions_hit:
                score += 0.15
            if subj.pep_status:
                score += 0.05
        
        return min(score, 1.0)
