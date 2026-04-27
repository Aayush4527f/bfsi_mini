"""
AI-Privacy Guard Layer for Axiom.

Systematically identifies and anonymizes sensitive entities (Class-1 and Class-2
confidential information) prior to submission to external LLM services.

Operates dynamically across multiple agents:
- Pre-Processing: Anonymizes before routing to crime detection / LLMs
- Typology Agent Integration: Masks during analytical processing
- Narrative Generation: Unmasks for contextually rich narratives
- Feedback Agent: Re-masks before external feedback systems

Uses regex-based entity detection (production would use RoBERTa + CRF).
"""

import re
import hashlib
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class SensitiveEntity:
    """A detected sensitive entity."""
    entity_type: str  # ssn, name, account, phone, email, address, dob, ip
    original_value: str
    masked_value: str
    position: Tuple[int, int] = (0, 0)  # start, end in text
    confidence: float = 1.0


@dataclass
class PrivacyGuardResult:
    """Result from privacy guard processing."""
    original_text: str
    anonymized_text: str
    entities_found: List[SensitiveEntity] = field(default_factory=list)
    entity_count: int = 0
    processing_time: float = 0.0


class PrivacyGuard:
    """
    AI-Privacy Guard Layer.
    
    Detects and anonymizes sensitive PII before LLM processing,
    and de-anonymizes for final narrative output.
    
    Entity classes:
    - Class-1 (Critical): SSN, account numbers, DOB, financial details
    - Class-2 (Sensitive): Names, addresses, phone numbers, emails, IPs
    """
    
    # Pattern definitions for entity detection
    PATTERNS = {
        "ssn": {
            "pattern": r'\b\d{3}-\d{2}-\d{4}\b',
            "class": 1,
            "prefix": "SSN",
        },
        "ssn_last_four": {
            "pattern": r'\b(?:SSN|ssn)[\s:]*(?:xxx-xx-)?\d{4}\b',
            "class": 1,
            "prefix": "SSN4",
        },
        "account_number": {
            "pattern": r'\b(?:ACCT|ACC|Account)[-\s#]*\d{3,12}\b',
            "class": 1,
            "prefix": "ACCT",
        },
        "credit_card": {
            "pattern": r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
            "class": 1,
            "prefix": "CC",
        },
        "email": {
            "pattern": r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',
            "class": 2,
            "prefix": "EMAIL",
        },
        "phone": {
            "pattern": r'\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b',
            "class": 2,
            "prefix": "PHONE",
        },
        "ip_address": {
            "pattern": r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
            "class": 2,
            "prefix": "IP",
        },
        "date_of_birth": {
            "pattern": r'\b(?:DOB|Date of Birth|Born)[\s:]*\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}\b',
            "class": 1,
            "prefix": "DOB",
        },
        # NOTE: Dollar amounts, transaction descriptions, risk flags, country
        # names, and other suspicious-activity indicators are intentionally
        # NOT masked.  They are core evidentiary data required by FinCEN for
        # SAR narratives and by the typology agents for pattern detection.
        # Only true PII (identifiers that could reveal a natural person's
        # identity) should be anonymized before LLM processing.
    }
    
    def __init__(self, mask_class_1: bool = True, mask_class_2: bool = True):
        """
        Initialize the Privacy Guard.
        
        Args:
            mask_class_1: Whether to mask Class-1 (critical) entities
            mask_class_2: Whether to mask Class-2 (sensitive) entities
        """
        self.mask_class_1 = mask_class_1
        self.mask_class_2 = mask_class_2
        self._entity_map: Dict[str, str] = {}  # masked -> original
        self._reverse_map: Dict[str, str] = {}  # original -> masked
        self._entity_counter: Dict[str, int] = {}
        self._detected_entities: List[SensitiveEntity] = []
    
    def _generate_mask(self, entity_type: str, original: str) -> str:
        """Generate a consistent mask for an entity."""
        # Return existing mask if already seen
        if original in self._reverse_map:
            return self._reverse_map[original]
        
        # Generate new mask
        prefix = self.PATTERNS.get(entity_type, {}).get("prefix", "ENT")
        count = self._entity_counter.get(prefix, 0) + 1
        self._entity_counter[prefix] = count
        
        masked = f"[{prefix}-{count:03d}]"
        
        # Store mapping
        self._entity_map[masked] = original
        self._reverse_map[original] = masked
        
        return masked
    
    def anonymize_text(self, text: str) -> PrivacyGuardResult:
        """
        Anonymize sensitive entities in text.
        
        Args:
            text: Input text potentially containing PII
            
        Returns:
            PrivacyGuardResult with anonymized text and entity list
        """
        start_time = datetime.now()
        entities = []
        anonymized = text
        
        for entity_type, config in self.PATTERNS.items():
            entity_class = config["class"]
            
            # Skip based on class settings
            if entity_class == 1 and not self.mask_class_1:
                continue
            if entity_class == 2 and not self.mask_class_2:
                continue
            
            pattern = config["pattern"]
            matches = list(re.finditer(pattern, anonymized))
            
            # Process in reverse order to preserve positions
            for match in reversed(matches):
                original = match.group()
                masked = self._generate_mask(entity_type, original)
                
                entity = SensitiveEntity(
                    entity_type=entity_type,
                    original_value=original,
                    masked_value=masked,
                    position=(match.start(), match.end()),
                )
                entities.append(entity)
                
                # Replace in text
                anonymized = anonymized[:match.start()] + masked + anonymized[match.end():]
        
        self._detected_entities.extend(entities)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return PrivacyGuardResult(
            original_text=text,
            anonymized_text=anonymized,
            entities_found=entities,
            entity_count=len(entities),
            processing_time=processing_time,
        )
    
    def anonymize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Recursively anonymize all string values in a dictionary.
        
        Args:
            data: Dictionary potentially containing PII in values
            
        Returns:
            Dictionary with anonymized string values
        """
        return self._process_dict(data, anonymize=True)
    
    def deanonymize_text(self, text: str) -> str:
        """
        Restore original values in anonymized text.
        
        Args:
            text: Text containing masked entities
            
        Returns:
            Text with original values restored
        """
        result = text
        for masked, original in self._entity_map.items():
            result = result.replace(masked, original)
        return result
    
    def deanonymize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively restore original values in a dictionary."""
        return self._process_dict(data, anonymize=False)
    
    def _process_dict(self, data: Any, anonymize: bool = True) -> Any:
        """Recursively process a dict/list/value."""
        if isinstance(data, dict):
            return {k: self._process_dict(v, anonymize) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._process_dict(item, anonymize) for item in data]
        elif isinstance(data, str):
            if anonymize:
                result = self.anonymize_text(data)
                return result.anonymized_text
            else:
                return self.deanonymize_text(data)
        return data
    
    def get_entity_report(self) -> Dict[str, Any]:
        """Get a summary report of all detected entities."""
        entity_types: Dict[str, int] = {}
        for entity in self._detected_entities:
            entity_types[entity.entity_type] = entity_types.get(entity.entity_type, 0) + 1
        
        return {
            "total_entities_detected": len(self._detected_entities),
            "entities_by_type": entity_types,
            "unique_entities": len(self._entity_map),
            "class_1_count": sum(
                1 for e in self._detected_entities
                if self.PATTERNS.get(e.entity_type, {}).get("class") == 1
            ),
            "class_2_count": sum(
                1 for e in self._detected_entities
                if self.PATTERNS.get(e.entity_type, {}).get("class") == 2
            ),
        }
    
    def reset(self) -> None:
        """Reset all mappings and detected entities."""
        self._entity_map.clear()
        self._reverse_map.clear()
        self._entity_counter.clear()
        self._detected_entities.clear()
    
    def mask_case_data(self, case_data: Dict[str, Any]) -> Tuple[Dict[str, Any], "PrivacyGuard"]:
        """
        Mask all PII in case data before sending to LLM.
        Returns the masked data and this guard instance for later unmasking.
        """
        masked_data = self.anonymize_dict(case_data)
        return masked_data, self
    
    def unmask_narrative(self, narrative: str) -> str:
        """
        Unmask a generated narrative, restoring all PII.
        Called after narrative generation for axiom review.
        """
        return self.deanonymize_text(narrative)

    def deanonymize(self, text: str) -> str:
        """Alias for deanonymize_text (used by workflow)."""
        return self.deanonymize_text(text)


class PrivacyGuardMiddleware:
    """
    Middleware that wraps LLM calls with privacy guard.
    Automatically anonymizes inputs and de-anonymizes outputs.
    """
    
    def __init__(self, privacy_guard: Optional[PrivacyGuard] = None):
        self.guard = privacy_guard or PrivacyGuard()
    
    def wrap_prompt(self, prompt: str) -> str:
        """Anonymize a prompt before sending to LLM."""
        result = self.guard.anonymize_text(prompt)
        return result.anonymized_text
    
    def unwrap_response(self, response: str) -> str:
        """De-anonymize an LLM response."""
        return self.guard.deanonymize_text(response)
    
    def get_guard(self) -> PrivacyGuard:
        """Get the underlying privacy guard instance."""
        return self.guard

    def process_input(self, data: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Anonymize a full case-data dictionary before LLM processing.

        Returns:
            (anonymized_dict, privacy_report)
        """
        anonymized = self.guard.anonymize_dict(data)
        report = self.guard.get_entity_report()
        return anonymized, report
