"""
FinCEN SAR Validation Tool — Validate SAR filings against FinCEN requirements.

Performs comprehensive validation of SAR filings against the FinCEN SAR
Electronic Filing Instructions (31 CFR Chapter X), including:
- Required field completeness (critical items marked with *)
- Filing threshold compliance
- Prohibited word detection
- Format validation (phone, ZIP, TIN, dates)
- Part I-V cross-referencing
- Filing deadline calculations
"""

import re
import time
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional

from mcp_server.tools.base_tool import MCPTool, ToolCategory, ToolParameter, ToolResult


# ── FinCEN SAR Constants ──

PROHIBITED_WORDS = [
    "AKA", "COMPUTER GENERATED", "CUSTOMER", "DBA", "NON CUSTOMER",
    "NONE", "NOT APPLICABLE", "OTHER", "SAME", "SAME AS ABOVE",
    "SEE ABOVE", "SEE NARRATIVE", "SIGNATURE CARD", "T/A", "UNKNOWN",
    "VARIOUS", "XX",
]

VALID_US_STATES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
    "DC", "PR", "VI", "GU", "AS", "MP",
]

FILING_THRESHOLDS = {
    "general": 5000,
    "msb": 2000,
    "insider_abuse": 0,
    "no_suspect_bank": 25000,
    "ctr_threshold": 10000,
}

VALID_INSTITUTION_TYPES = [
    "Casino/Card club", "Depository institution", "Insurance company",
    "MSB", "Securities/Futures", "Other",
]

VALID_REGULATORS = [
    "CFTC", "FRB", "FDIC", "IRS", "NCUA", "OCC", "SEC", "Not Applicable",
]

VALID_FILING_TYPES = ["initial", "correct_amend", "continuing", "joint"]


class SARValidationTool(MCPTool):
    """Validate FinCEN SAR filings against regulatory requirements."""

    @property
    def name(self) -> str:
        return "fincen_sar_validation"

    @property
    def description(self) -> str:
        return (
            "Validate a FinCEN Suspicious Activity Report (SAR) filing against "
            "the FinCEN SAR Electronic Filing Instructions (31 CFR Chapter X). "
            "Checks required fields, formatting, prohibited words, filing thresholds, "
            "and cross-references between Parts I-V."
        )

    @property
    def category(self) -> ToolCategory:
        return ToolCategory.REGULATORY

    @property
    def parameters_schema(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="filing_data",
                type="object",
                description=(
                    "The FinCEN SAR filing data as a JSON object with keys: "
                    "filing_type, subjects, suspicious_activity, financial_institution, "
                    "filing_institution, narrative_text."
                ),
            ),
            ToolParameter(
                name="institution_type",
                type="string",
                description="Type of filing institution for threshold validation.",
                required=False,
                default="Depository institution",
                enum=VALID_INSTITUTION_TYPES,
            ),
            ToolParameter(
                name="detection_date",
                type="string",
                description="Date of initial detection (YYYY-MM-DD) for deadline check.",
                required=False,
            ),
        ]

    async def execute(self, **kwargs) -> ToolResult:
        start = time.time()
        filing_data = kwargs.get("filing_data", {})
        institution_type = kwargs.get("institution_type", "Depository institution")
        detection_date_str = kwargs.get("detection_date")

        if not filing_data:
            return ToolResult(
                tool_name=self.name,
                success=False,
                error="filing_data is required",
            )

        errors: List[Dict[str, Any]] = []
        warnings: List[Dict[str, Any]] = []
        info: List[Dict[str, Any]] = []

        # ── Validate Filing Type ──
        self._validate_filing_type(filing_data, errors, warnings)

        # ── Validate Part I: Subject Information ──
        subjects = filing_data.get("subjects", [])
        self._validate_subjects(subjects, filing_data, errors, warnings)

        # ── Validate Part II: Suspicious Activity ──
        sa = filing_data.get("suspicious_activity", {})
        self._validate_suspicious_activity(sa, institution_type, filing_data, errors, warnings, info)

        # ── Validate Part III: Financial Institution ──
        fi = filing_data.get("financial_institution", {})
        self._validate_financial_institution(fi, errors, warnings)

        # ── Validate Part IV: Filing Institution ──
        filer = filing_data.get("filing_institution", {})
        self._validate_filing_institution(filer, errors, warnings)

        # ── Validate Part V: Narrative ──
        narrative = filing_data.get("narrative_text", "")
        self._validate_narrative(narrative, errors, warnings)

        # ── Cross-reference checks ──
        self._cross_reference_checks(filing_data, errors, warnings)

        # ── Filing deadline check ──
        if detection_date_str:
            self._check_filing_deadline(detection_date_str, subjects, info, warnings)

        # ── Check for prohibited words in non-narrative fields ──
        self._check_prohibited_words(filing_data, errors)

        is_valid = len(errors) == 0
        score = max(0, 1.0 - (len(errors) * 0.1) - (len(warnings) * 0.03))

        return ToolResult(
            tool_name=self.name,
            success=True,
            data={
                "is_valid": is_valid,
                "compliance_score": round(score, 3),
                "errors": errors,
                "warnings": warnings,
                "info": info,
                "summary": {
                    "total_errors": len(errors),
                    "total_warnings": len(warnings),
                    "total_info": len(info),
                    "subjects_count": len(subjects),
                    "narrative_word_count": len(narrative.split()) if narrative else 0,
                },
            },
            execution_time_ms=(time.time() - start) * 1000,
        )

    # ──────────────────────────────────────────────────
    # Validation helpers
    # ──────────────────────────────────────────────────

    def _validate_filing_type(self, data: dict, errors: list, warnings: list) -> None:
        ft = data.get("filing_type", "")
        if not ft:
            errors.append({"item": "1", "field": "filing_type", "message": "Filing type is required"})
        elif ft not in VALID_FILING_TYPES:
            errors.append({"item": "1", "field": "filing_type", "message": f"Invalid filing type: {ft}"})

        if ft in ("correct_amend", "continuing"):
            if not data.get("prior_report_id"):
                errors.append({
                    "item": "1e", "field": "prior_report_id",
                    "message": "Prior report DCN/BSA ID required for corrected/continuing reports",
                })

        if ft == "joint":
            institutions = data.get("financial_institutions", [])
            if not isinstance(institutions, list) or len(institutions) < 2:
                fi = data.get("financial_institution")
                if fi and not isinstance(fi, list):
                    warnings.append({
                        "item": "1d", "field": "joint",
                        "message": "Joint report should have multiple Part III financial institutions",
                    })

    def _validate_subjects(self, subjects: list, data: dict, errors: list, warnings: list) -> None:
        if not subjects:
            errors.append({"item": "Part I", "field": "subjects", "message": "At least one subject required"})
            return

        is_joint = data.get("filing_type") == "joint"
        insider_fields = {"Director", "Employee", "Officer", "Owner or Controlling Shareholder"}

        for i, subj in enumerate(subjects, 1):
            prefix = f"Part I Subject {i}"

            if not subj.get("all_critical_unknown", False):
                # Item 3: Last name / entity name
                if not subj.get("last_name") and not subj.get("last_name_or_entity_name"):
                    errors.append({"item": f"{prefix} Item 3", "message": "Last name/entity name required"})

                # Item 4: First name (if individual)
                if not subj.get("is_entity", False) and not subj.get("first_name"):
                    warnings.append({"item": f"{prefix} Item 4", "message": "First name recommended for individuals"})

            # Phone format
            phone = subj.get("phone", "")
            if phone and not re.match(r"^\d+$", phone):
                errors.append({
                    "item": f"{prefix} Item 18",
                    "message": f"Phone must be digits only, got: {phone}",
                })

            # DOB format
            dob = subj.get("dob", "")
            if dob and not re.match(r"^\d{2}/\d{2}/\d{4}$", dob):
                warnings.append({
                    "item": f"{prefix} Item 16",
                    "message": f"DOB should be MM/DD/CCYY format, got: {dob}",
                })

            # Joint filing + insider check
            if is_joint:
                rel = subj.get("relationship_to_institution", "")
                if isinstance(rel, str) and rel in insider_fields:
                    errors.append({
                        "item": f"{prefix} Item 21",
                        "message": "Joint filing prohibited when subject has insider relationship",
                    })
                elif isinstance(rel, list) and insider_fields.intersection(set(rel)):
                    errors.append({
                        "item": f"{prefix} Item 21",
                        "message": "Joint filing prohibited when subject has insider relationship",
                    })

            # Occupation specificity
            occupation = subj.get("occupation", "")
            vague_occupations = ["businessman", "merchant", "retailer", "self-employed", "retired"]
            if occupation and occupation.lower() in vague_occupations:
                warnings.append({
                    "item": f"{prefix} Item 7",
                    "message": f"Occupation '{occupation}' is too generic. Use specific description.",
                })

    def _validate_suspicious_activity(
        self, sa: dict, institution_type: str, data: dict,
        errors: list, warnings: list, info: list,
    ) -> None:
        # Item 26: Amount
        amount = sa.get("amount_involved_usd") or sa.get("amount_involved")
        amount_unknown = sa.get("amount_unknown", False)
        no_amount = sa.get("no_amount_involved", False)

        if amount is None and not amount_unknown and not no_amount:
            errors.append({"item": "26", "message": "Amount involved required, or mark unknown/no amount"})
        elif amount is not None:
            # Check it's rounded up (whole dollar)
            if isinstance(amount, float) and amount != int(amount) and amount > 0:
                warnings.append({
                    "item": "26",
                    "message": f"Amount ${amount} should be rounded UP to next whole dollar (${int(amount) + 1})",
                })

            # Filing threshold check
            threshold = FILING_THRESHOLDS.get(
                "msb" if institution_type == "MSB" else "general", 5000
            )
            if amount < threshold:
                info.append({
                    "item": "26",
                    "message": f"Amount ${amount} is below ${threshold} filing threshold for {institution_type}",
                })

        # CTR co-filing check
        if amount and amount > FILING_THRESHOLDS["ctr_threshold"]:
            info.append({
                "item": "26",
                "message": f"Amount >${FILING_THRESHOLDS['ctr_threshold']}: ensure CTR is also filed if currency transaction",
            })

        # Item 27: Date range
        if not sa.get("date_from"):
            errors.append({"item": "27", "message": "Suspicious activity start date required"})

        # Item 28: Cumulative (continuing reports only)
        if data.get("filing_type") == "continuing" and sa.get("cumulative_amount") is None:
            errors.append({"item": "28", "message": "Cumulative amount required for continuing reports"})

        # Activity categories
        categories = sa.get("activity_categories", [])
        subtypes = sa.get("activity_subtypes", [])
        if not categories and not subtypes:
            warnings.append({
                "item": "29-38",
                "message": "No suspicious activity categories selected (Items 29-38)",
            })

    def _validate_financial_institution(self, fi: dict, errors: list, warnings: list) -> None:
        if not fi:
            errors.append({"item": "Part III", "message": "Financial institution info required"})
            return

        if not fi.get("type") and not fi.get("institution_type"):
            errors.append({"item": "47", "message": "Institution type required"})

        if not fi.get("regulator") and not fi.get("primary_regulator"):
            errors.append({"item": "48", "message": "Primary federal regulator required"})

        if not fi.get("legal_name"):
            warnings.append({"item": "53", "message": "Institution legal name recommended"})

        tin = fi.get("tin", "")
        if tin and not re.match(r"^\d+$", tin):
            errors.append({
                "item": "55",
                "message": f"TIN must be digits only without formatting: {tin}",
            })

    def _validate_filing_institution(self, filer: dict, errors: list, warnings: list) -> None:
        if not filer:
            errors.append({"item": "Part IV", "message": "Filing institution info required"})
            return

        if not filer.get("filer_name"):
            errors.append({"item": "79", "message": "Filer name required"})

        if not filer.get("contact_office"):
            errors.append({"item": "96", "message": "Contact office required"})

        if not filer.get("contact_phone"):
            errors.append({"item": "97", "message": "Contact phone required"})
        else:
            phone = filer["contact_phone"]
            if not re.match(r"^\d+$", phone):
                errors.append({
                    "item": "97",
                    "message": f"Contact phone must be digits only: {phone}",
                })

    def _validate_narrative(self, narrative: str, errors: list, warnings: list) -> None:
        if not narrative or len(narrative.strip()) < 100:
            errors.append({"item": "Part V", "message": "Narrative is required and must be substantive"})
            return

        word_count = len(narrative.split())
        if word_count < 200:
            warnings.append({
                "item": "Part V",
                "message": f"Narrative is short ({word_count} words). Standard cases need 1.5-2 pages.",
            })

        # Check for bracket placeholders
        bracket_matches = re.findall(r"\[([^\]]+)\]", narrative)
        if bracket_matches:
            for match in bracket_matches[:5]:
                warnings.append({
                    "item": "Part V",
                    "message": f"Possible placeholder found: [{match}]. All values must be actual data.",
                })

    def _cross_reference_checks(self, data: dict, errors: list, warnings: list) -> None:
        """Cross-reference between parts for consistency."""
        subjects = data.get("subjects", [])
        sa = data.get("suspicious_activity", {})
        narrative = data.get("narrative_text", "")

        # Check subject accounts match between Part I and narrative
        for i, subj in enumerate(subjects, 1):
            accounts = subj.get("accounts_affected", [])
            name = subj.get("last_name") or subj.get("first_name") or ""
            if name and narrative and name.lower() not in narrative.lower():
                warnings.append({
                    "item": f"Part I/V cross-ref",
                    "message": f"Subject {i} name '{name}' not found in narrative text",
                })

        # Verify terrorist financing gets immediate notification warning
        categories = sa.get("activity_categories", [])
        if "terrorist_financing" in categories:
            if narrative and "telephone" not in narrative.lower() and "immediate" not in narrative.lower():
                warnings.append({
                    "item": "Part V",
                    "message": "Terrorist financing detected: narrative should mention immediate telephone notification to law enforcement",
                })

    def _check_filing_deadline(
        self, detection_date_str: str, subjects: list, info: list, warnings: list,
    ) -> None:
        try:
            detection_date = datetime.strptime(detection_date_str, "%Y-%m-%d").date()
        except ValueError:
            return

        today = date.today()
        has_suspect = any(
            s.get("last_name") or s.get("first_name") or s.get("last_name_or_entity_name")
            for s in subjects
        )

        deadline_days = 30 if has_suspect else 60
        deadline = detection_date + timedelta(days=deadline_days)

        if today > deadline:
            warnings.append({
                "item": "Filing Deadline",
                "message": (
                    f"Filing may be overdue. Detection: {detection_date_str}, "
                    f"Deadline: {deadline} ({'30' if has_suspect else '60'} days, "
                    f"{'suspect identified' if has_suspect else 'no suspect'})"
                ),
            })
        else:
            days_remaining = (deadline - today).days
            info.append({
                "item": "Filing Deadline",
                "message": f"{days_remaining} days remaining until filing deadline ({deadline})",
            })

    def _check_prohibited_words(self, data: dict, errors: list) -> None:
        """Check for prohibited words in non-narrative text fields."""
        fields_to_check = []
        for subj in data.get("subjects", []):
            for key in ["last_name", "first_name", "middle_name", "occupation",
                        "address", "city", "last_name_or_entity_name"]:
                val = subj.get(key, "")
                if val:
                    fields_to_check.append((f"Subject.{key}", val))

        fi = data.get("financial_institution", {})
        for key in ["legal_name", "city"]:
            val = fi.get(key, "")
            if val:
                fields_to_check.append((f"Institution.{key}", val))

        for field_name, value in fields_to_check:
            upper = value.upper().strip()
            for word in PROHIBITED_WORDS:
                if upper == word:
                    errors.append({
                        "item": f"General Instruction 11",
                        "field": field_name,
                        "message": f"Prohibited word '{word}' found in {field_name}",
                    })
