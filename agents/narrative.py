"""
Narrative Generation Agent.
Synthesizes SAR narrative drafts using Chain-of-Thought reasoning.
Produces FinCEN-compliant SAR filings with structured Parts I-V data.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime
import json
import math

from core.base_agent import BaseAgent
from core.llm_client import LLMResponse
from utils.helpers import extract_json_from_text
from core.memory import MemoryManager
from config.settings import AgentConfig
from config.prompt_loader import get_prompt, render_prompt
from data.schemas import CaseData, TypologyResult, NarrativeDraft, RiskLevel


class NarrativeGenerationAgent(BaseAgent):
    """
    Agent responsible for generating SAR narrative drafts.
    
    Uses Chain-of-Thought prompting to synthesize insights from
    all detection agents into a coherent, regulatory-compliant narrative.
    """
    
    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(name="Narrative Generation Agent", config=config, **kwargs)
        self.memory = MemoryManager()
    
    def get_system_prompt(self) -> str:
        regulations = self.memory.regulatory.get_all()
        return render_prompt("narrative", "system_prompt", args={
            "regulations": chr(10).join(regulations),
        })
    
    
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        """Gather all inputs for narrative generation."""
        if isinstance(input_data, dict):
            return input_data
        
        # If case data only, wrap it
        if isinstance(input_data, CaseData):
            return {
                "case_data": input_data.model_dump(),
                "typology_results": [],
            }
        
        raise ValueError(f"Expected dict or CaseData, got {type(input_data)}")
    
    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        """Generate the narrative using Chain-of-Thought."""
        case_data = perceived_data.get("case_data", {})
        typology_results = perceived_data.get("typology_results", [])
        human_feedback = perceived_data.get("human_feedback", [])
        
        # Get relevant templates based on detected typologies
        detected_typologies = set()
        for res in typology_results:
            # Handle both dict and object access
            if isinstance(res, dict):
                if res.get("detected", False):
                    detected_typologies.add(res.get("typology"))
            elif hasattr(res, "detected") and res.detected:
                detected_typologies.add(res.typology)
        
        selected_templates = []
        if detected_typologies:
            for typ in detected_typologies:
                # Fetch templates for each detected typology
                entries = self.memory.historical.get_by_typology(typ)
                selected_templates.extend([e.content for e in entries])
        
        # Fallback if no specific templates found or no typologies detected
        if not selected_templates:
            # Get general/all templates (limit to 3 to avoid context overflow)
            selected_templates = [e.content for e in self.memory.historical.get_templates()][:3]
        else:
            # Limit to top 3 relevant templates to avoid huge prompt
            selected_templates = selected_templates[:3]

        template_str = "\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n".join(selected_templates) if selected_templates else "No template available"
        
        # Build human feedback override section (placed at end for maximum LLM attention)
        feedback_override = ""
        if human_feedback:
            feedback_override = "\n\n⚠️ CRITICAL — HUMAN REVIEWER CORRECTIONS (OVERRIDE CASE DATA WHERE NEEDED):\n"
            feedback_override += "A human reviewer has provided the following corrections. "
            feedback_override += "You MUST apply these changes — they take PRIORITY over the raw case data above.\n"
            for i, fb in enumerate(human_feedback, 1):
                fb_type = fb.get("feedback_type", "general")
                original = fb.get("original_text", "")
                suggested = fb.get("suggested_text", "")
                reason = fb.get("reason", "")
                if fb_type == "correction" and original and suggested:
                    feedback_override += f"\n{i}. CORRECTION: Wherever the narrative would say \"{original}\", "
                    feedback_override += f"YOU MUST REPLACE it with \"{suggested}\". "
                    feedback_override += f"Reason: {reason}\n"
                    feedback_override += f"   DO NOT use the original text \"{original}\" anywhere in the output.\n"
                elif fb_type == "addition":
                    feedback_override += f"\n{i}. ADDITION: You MUST add the following to the narrative: \"{suggested}\". "
                    feedback_override += f"Reason: {reason}\n"
                elif fb_type == "removal" and original:
                    feedback_override += f"\n{i}. REMOVAL: You MUST remove or omit: \"{original}\". "
                    feedback_override += f"Reason: {reason}\n"
                elif fb_type == "style":
                    feedback_override += f"\n{i}. STYLE CHANGE: {suggested}. "
                    feedback_override += f"Reason: {reason}\n"
                else:
                    feedback_override += f"\n{i}. FEEDBACK ({fb_type}): {suggested}. "
                    if original:
                        feedback_override += f"Regarding: \"{original}\". "
                    feedback_override += f"Reason: {reason}\n"
        
        total_amt = case_data.get('total_amount', 0)

        # Build filing institution info from case metadata if available
        filing_institution_info = self._build_filing_institution_info(case_data)

        prompt = render_prompt("narrative", "reason_prompt", args={
            "case_id": case_data.get('case_id', 'Unknown'),
            "alert_date": case_data.get('alert_date', 'Unknown'),
            "alert_reason": case_data.get('alert_reason', 'Unknown'),
            "priority": case_data.get('priority', 'medium'),
            "subjects": json.dumps(case_data.get('subjects', []), indent=2, default=str),
            "accounts": json.dumps(case_data.get('accounts', []), indent=2, default=str),
            "transaction_count": len(case_data.get('transactions', [])),
            "total_amount": f"${math.ceil(total_amt)}" if total_amt else "Unknown",
            "date_range_start": case_data.get('date_range_start'),
            "date_range_end": case_data.get('date_range_end'),
            "transactions": json.dumps(case_data.get('transactions', [])[:15], indent=2, default=str),
            "typology_results": json.dumps(typology_results, indent=2, default=str),
            "external_intel": json.dumps(perceived_data.get('external_intelligence', 'N/A'), indent=2, default=str),
            "risk_indicators": json.dumps(perceived_data.get('risk_indicators', []), indent=2, default=str),
            "account_links": json.dumps(perceived_data.get('account_links', 'N/A'), indent=2, default=str),
            "filing_institution_info": filing_institution_info,
            "template_str": template_str,
            "feedback_override": feedback_override,
        })
        
        return self._call_llm(prompt, use_cot=True)
    
    def _extract_narrative_from_raw(self, content: str) -> str:
        """
        Best-effort extraction of the SAR narrative from raw LLM output.
        Tries multiple strategies to avoid dumping JSON into the narrative.
        """
        import re

        # Strategy 1: Regex extract the "full_narrative" value from malformed JSON
        match = re.search(
            r'"full_narrative"\s*:\s*"((?:[^"\\]|\\.)*)"',
            content,
            re.DOTALL,
        )
        if match:
            raw = match.group(1)
            # Unescape JSON string escapes
            raw = raw.replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")
            if len(raw.strip()) > 50:
                return raw.strip()

        # Strategy 2: Find the first SAR section header and take everything from there
        SAR_HEADERS = [
            "SUBJECT IDENTIFICATION",
            "SUSPICIOUS ACTIVITY SUMMARY",
        ]
        for header in SAR_HEADERS:
            idx = content.upper().find(header)
            if idx >= 0:
                # Walk backwards to find a clean break (newline)
                start = content.rfind("\n", 0, idx)
                start = start + 1 if start >= 0 else idx
                return content[start:].strip()

        # Strategy 3: PART B tag
        if "PART B:" in content and "PART C:" in content:
            try:
                start = content.index("PART B:")
                end = content.index("PART C:")
                return content[start:end].replace("PART B:", "").strip()
            except ValueError:
                pass

        return ""

    def act(self, reasoning_result: LLMResponse) -> NarrativeDraft:
        """Parse LLM response into NarrativeDraft."""
        try:
            content = reasoning_result.content

            # ── Step 1: Try clean JSON parse ──
            result = extract_json_from_text(
                content,
                expected_keys={"full_narrative", "subject_identification", "suspicious_activity_summary"},
            )

            # ── Step 2: If JSON failed, try to salvage the narrative from raw text ──
            if result is None:
                extracted = self._extract_narrative_from_raw(content)
                if extracted:
                    full_narrative = self._format_narrative(extracted)
                else:
                    full_narrative = self._format_narrative(content)
                result = {
                    "full_narrative": full_narrative,
                    "subject_identification": "",
                    "suspicious_activity_summary": "",
                    "audit_trail": "",
                    "red_flags": [],
                    "conclusion": "",
                    "reasoning_steps": [],
                }

            # ── Step 3: Determine final full_narrative ──
            full_narrative = result.get("full_narrative", "")
            if not full_narrative:
                # Build from structured sections if full_narrative is empty
                full_narrative = self._build_narrative_from_sections(result)
            else:
                full_narrative = self._format_narrative(full_narrative)

            return NarrativeDraft(
                case_id=result.get("case_id", "unknown"),
                subject_identification=result.get("subject_identification", ""),
                suspicious_activity_summary=result.get("suspicious_activity_summary", ""),
                audit_trail=result.get("audit_trail", result.get("detailed_activity", "")),
                red_flags=result.get("red_flags", []),
                conclusion=result.get("conclusion", ""),
                full_narrative=full_narrative,
                reasoning_steps=result.get("reasoning_steps", []),
                word_count=len(full_narrative.split()),
                confidence_score=0.7,
                audit_annotations=result.get("audit_annotations", []),
                fincen_filing=result.get("fincen_filing", {}),
            )

        except Exception as e:
            return NarrativeDraft(
                case_id="error",
                full_narrative=f"Error generating narrative: {str(e)}\n\nRaw response:\n{reasoning_result.content}",
                confidence_score=0.0,
            )
    
    def _format_narrative(self, text: str) -> str:
        """Format narrative text with proper line breaks and structure."""
        import re

        formatted = text

        # ── Strip markdown bold markers (** ... **) ──
        formatted = formatted.replace("**", "")

        # ── Truncate after CONCLUSION section content ──
        # Remove PART C / audit annotations / trailing JSON that LLMs sometimes include
        cut_markers = [
            "PART C:",
            "AUDIT ANNOTATIONS",
            "Here is the complete JSON",
            "Here is the JSON",
            '"reasoning_steps"',
            '"audit_annotations"',
        ]
        for marker in cut_markers:
            idx = formatted.find(marker)
            if idx > 0:
                # Only cut if we've already had some real narrative content
                before = formatted[:idx].strip()
                if len(before) > 100:
                    formatted = before

        # ── Add line breaks before section headers ──
        section_headers = [
            "SUBJECT IDENTIFICATION",
            "SUSPICIOUS ACTIVITY SUMMARY",
            "AUDIT TRAIL",
            "RED FLAGS IDENTIFIED",
            "RED FLAGS",
            "CONCLUSION",
        ]

        for header in section_headers:
            # Match header ONLY in uppercase (avoid matching lowercase "red flags" in prose)
            pattern = rf'(?<!\n\n)({header}:?)\s*'
            formatted = re.sub(pattern, rf'\n\n\1\n', formatted)

        # Format numbered items - Ensure it starts at a new line
        formatted = re.sub(r'(^|\n)(\d+\.)\s+', r'\1\n\2 ', formatted)

        # Format bullet points
        formatted = re.sub(r'\s+-\s+', r'\n- ', formatted)

        # Clean up multiple newlines
        formatted = re.sub(r'\n{3,}', '\n\n', formatted)

        return formatted.strip()
    
    def _build_narrative_from_sections(self, result: Dict[str, Any]) -> str:
        """Build a formatted narrative from individual sections."""
        sections = []
        
        if result.get('subject_identification'):
            sections.append(f"SUBJECT IDENTIFICATION:\n{result['subject_identification']}")
        
        if result.get('suspicious_activity_summary'):
            sections.append(f"SUSPICIOUS ACTIVITY SUMMARY:\n{result['suspicious_activity_summary']}")
        
        if result.get('audit_trail'):
            sections.append(f"AUDIT TRAIL:\n{result['audit_trail']}")
        
        if result.get('red_flags'):
            flags = result['red_flags']
            if isinstance(flags, list):
                flags_str = '\n'.join('- ' + f for f in flags)
            else:
                flags_str = str(flags)
            sections.append(f"RED FLAGS IDENTIFIED:\n{flags_str}")
        
        if result.get('conclusion'):
            sections.append(f"CONCLUSION:\n{result['conclusion']}")
        
        return '\n\n'.join(sections) if sections else 'No narrative generated.'
    
    def calculate_confidence(self, result: Any) -> float:
        """Calculate confidence based on narrative completeness."""
        if not isinstance(result, NarrativeDraft):
            return 0.0
        
        score = 0.0
        
        # Check completeness of sections
        if result.subject_identification:
            score += 0.15
        if result.suspicious_activity_summary:
            score += 0.15
        if result.audit_trail:
            score += 0.20
        if result.red_flags:
            score += 0.15
        if result.conclusion:
            score += 0.10
        # FinCEN filing data completeness
        if result.fincen_filing:
            filing = result.fincen_filing
            if filing.get("subjects"):
                score += 0.10
            if filing.get("suspicious_activity"):
                score += 0.10
            if filing.get("financial_institution"):
                score += 0.05
        
        return min(score, 1.0)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # FinCEN SAR Helper Methods
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    def _build_filing_institution_info(self, case_data: dict) -> str:
        """Build filing institution information from case metadata."""
        metadata = case_data.get("metadata", {})
        fi = metadata.get("filing_institution", {})
        
        if not fi:
            return (
                "Filing institution details not available in case data. "
                "Use the reporting institution's standard information. "
                "The filing institution contact office should be the AML/BSA Compliance department."
            )
        
        parts = []
        if fi.get("filer_name"):
            parts.append(f"Filer Name: {fi['filer_name']}")
        if fi.get("tin"):
            parts.append(f"TIN: {fi['tin']}")
        if fi.get("institution_type"):
            parts.append(f"Type: {fi['institution_type']}")
        if fi.get("regulator"):
            parts.append(f"Primary Regulator: {fi['regulator']}")
        if fi.get("address"):
            parts.append(f"Address: {fi['address']}")
        if fi.get("contact_office"):
            parts.append(f"Contact Office: {fi['contact_office']}")
        if fi.get("contact_phone"):
            parts.append(f"Contact Phone: {fi['contact_phone']}")
        
        return "\n".join(parts) if parts else "Not provided"

    def extract_fincen_subjects(self, case_data: dict) -> List[Dict[str, Any]]:
        """
        Extract FinCEN SAR Part I subject data from case data.
        Formats phone numbers, ZIP codes, TINs per FinCEN filing instructions.
        """
        subjects = []
        for subj in case_data.get("subjects", []):
            s = {}
            name = subj.get("name", "")
            name_parts = name.split() if name else []
            
            s["is_entity"] = False
            s["last_name"] = name_parts[-1] if name_parts else None
            s["first_name"] = name_parts[0] if len(name_parts) > 0 else None
            if len(name_parts) > 2:
                s["middle_name"] = " ".join(name_parts[1:-1])
            
            # Format DOB
            dob = subj.get("date_of_birth")
            if dob:
                if isinstance(dob, str):
                    try:
                        dob_dt = datetime.fromisoformat(dob.replace("Z", "+00:00"))
                        s["dob"] = dob_dt.strftime("%m/%d/%Y")
                    except ValueError:
                        s["dob"] = dob
                elif hasattr(dob, "strftime"):
                    s["dob"] = dob.strftime("%m/%d/%Y")
            
            # Format phone (strip non-digits)
            phone = subj.get("phone", "")
            if phone:
                s["phone"] = "".join(c for c in phone if c.isdigit())
            
            # Format address
            addr_parts = []
            if subj.get("address"):
                addr_parts.append(subj["address"])
            if subj.get("city"):
                addr_parts.append(subj["city"])  # No abbreviations
            if subj.get("state"):
                addr_parts.append(subj["state"])
            s["address"] = ", ".join(addr_parts) if addr_parts else None
            
            # ZIP without hyphens
            zip_code = subj.get("zip_code", "")
            if zip_code:
                s["zip_code"] = zip_code.replace("-", "").replace(" ", "")
            
            s["country_code"] = subj.get("country", "US")
            s["email"] = subj.get("email")
            s["occupation"] = subj.get("occupation")
            
            # TIN (last 4 for privacy, full for filing)
            ssn = subj.get("ssn_last_four")
            if ssn:
                s["tin_last_four"] = ssn.replace("-", "")
            
            # Accounts
            s["accounts_affected"] = subj.get("accounts", [])
            
            subjects.append(s)
        
        return subjects

    def determine_activity_categories(self, typology_results: List[dict]) -> Dict[str, Any]:
        """
        Map detected typologies to FinCEN SAR Items 29-38 activity categories.
        Returns structured category selections per filing instructions.
        """
        categories = {
            "structuring": [],
            "terrorist_financing": [],
            "fraud": [],
            "money_laundering": [],
            "identification_doc": [],
            "other_suspicious": [],
            "mortgage_fraud": [],
        }
        
        TYPOLOGY_TO_CATEGORY = {
            "transaction_fraud": {
                "category": "fraud",
                "subtypes": ["Wire", "ACH", "Check"],
            },
            "structuring": {
                "category": "structuring",
                "subtypes": [
                    "Multiple transactions below CTR threshold",
                    "Alters transaction to avoid CTR requirement",
                ],
            },
            "volume_velocity": {
                "category": "money_laundering",
                "subtypes": ["Transaction out of pattern for customer(s)"],
            },
            "country_risk": {
                "category": "money_laundering",
                "subtypes": [
                    "Suspicious EFT/Wire transfers",
                    "Suspicious exchange of currencies",
                ],
            },
            "elder_exploitation": {
                "category": "other_suspicious",
                "subtypes": ["Elder financial exploitation"],
            },
            "money_mule": {
                "category": "money_laundering",
                "subtypes": [
                    "Suspicious use of third-party transactors (straw-man)",
                    "Suspicious use of multiple accounts",
                ],
            },
            "account_takeover": {
                "category": "other_suspicious",
                "subtypes": ["Account takeover", "Unauthorized electronic intrusion"],
            },
            "identity_theft": {
                "category": "other_suspicious",
                "subtypes": ["Identity theft"],
            },
            "terrorist_financing": {
                "category": "terrorist_financing",
                "subtypes": ["Known or suspected terrorist/terrorist organization"],
            },
            "sanctions_evasion": {
                "category": "money_laundering",
                "subtypes": ["Suspicious EFT/Wire transfers"],
            },
        }
        
        for result in typology_results:
            typology = result.get("typology", "")
            detected = result.get("detected", False)
            if not detected:
                continue
            
            mapping = TYPOLOGY_TO_CATEGORY.get(typology)
            if mapping:
                cat = mapping["category"]
                for subtype in mapping["subtypes"]:
                    if subtype not in categories[cat]:
                        categories[cat].append(subtype)
        
        return categories
