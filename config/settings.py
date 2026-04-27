"""
Configuration settings for Axiom.
Manages LLM model configurations, API tokens, and feature toggles.
"""

import os
import logging
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class LLMModel(str, Enum):
    """Available LLM models via HuggingFace Inference API."""
    # ── Mistral ──
    MISTRAL_7B = "mistralai/Mistral-7B-Instruct-v0.2"
    MISTRAL_7B_V03 = "mistralai/Mistral-7B-Instruct-v0.3"
    MIXTRAL_8X7B = "mistralai/Mixtral-8x7B-Instruct-v0.1"
    MISTRAL_NEMO = "mistralai/Mistral-Nemo-Instruct-2407"
    # ── Meta Llama ──
    LLAMA_3_2_1B = "meta-llama/Llama-3.2-1B-Instruct"
    LLAMA_8B = "meta-llama/Llama-3.2-3B-Instruct"
    LLAMA_3_1_8B = "meta-llama/Llama-3.1-8B-Instruct"
    LLAMA_70B = "meta-llama/Llama-3.3-70B-Instruct"
    LLAMA_3_1_70B = "meta-llama/Llama-3.1-70B-Instruct"
    # ── Microsoft Phi ──
    PHI_3_MINI = "microsoft/Phi-3-mini-4k-instruct"
    PHI_3_5_MINI = "microsoft/Phi-3.5-mini-instruct"
    # ── Google Gemma ──
    GEMMA_2_2B = "google/gemma-2-2b-it"
    GEMMA_2_9B = "google/gemma-2-9b-it"
    GEMMA_2_27B = "google/gemma-2-27b-it"
    # ── Qwen ──
    QWEN_2_5_3B = "Qwen/Qwen2.5-3B-Instruct"
    QWEN_2_5_7B = "Qwen/Qwen2.5-7B-Instruct"
    QWEN_2_5_7B_1M = "Qwen/Qwen2.5-7B-Instruct-1M"
    QWEN_2_5_32B = "Qwen/Qwen2.5-32B-Instruct"
    QWEN_2_5_72B = "Qwen/Qwen2.5-72B-Instruct"
    QWEN_2_5_CODER_32B = "Qwen/Qwen2.5-Coder-32B-Instruct"
    # ── DeepSeek ──
    DEEPSEEK_R1 = "deepseek-ai/DeepSeek-R1-Distill-Llama-70B"
    # ── NousResearch ──
    HERMES_3_8B = "NousResearch/Hermes-3-Llama-3.1-8B"
    # ── GPT_OSS_120B ──
    GPT_OSS_120B = "openai/gpt-oss-120b:groq"
    # ── Google Gemini ──
    GEMINI_3_0_FLASH = "gemini-3-flash-preview"
    GEMINI_2_5_PRO = "gemini-2.5-pro"
    GEMINI_2_5_FLASH = "gemini-2.5-flash"
    GEMINI_2_5_FLASH_LITE = "gemini-2.5-flash-lite"
    GEMINI_2_0_FLASH = "gemini-2.0-flash"
    GEMINI_2_0_FLASH_LITE = "gemini-2.0-flash-lite"
    # NOTE: gemini-1.5-* models were retired and return 404 as of 2025


class AgentConfig(BaseModel):
    """Configuration for a single agent."""
    model: LLMModel = LLMModel.LLAMA_70B
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1, le=32000)
    top_p: float = Field(default=0.9, ge=0.0, le=1.0)
    top_k: Optional[int] = Field(default=None, ge=1, le=500)
    token_override: Optional[str] = None  # Optional per-agent token


class PrivacyGuardConfig(BaseModel):
    """Configuration for the AI-Privacy Guard Layer."""
    enabled: bool = True
    anonymize_names: bool = True
    anonymize_accounts: bool = True
    anonymize_ssn: bool = True
    anonymize_emails: bool = True
    anonymize_phones: bool = True
    anonymize_ips: bool = True
    anonymize_dob: bool = True
    anonymize_amounts: bool = False  # Usually keep amounts for analysis


class ExternalIntelligenceConfig(BaseModel):
    """Configuration for the External Intelligence Agent."""
    enabled: bool = True
    check_ofac: bool = True
    check_un_sanctions: bool = True
    check_eu_sanctions: bool = True
    check_pep: bool = True
    check_adverse_media: bool = True
    check_fincen_advisories: bool = True
    check_fatf: bool = True
    check_interpol: bool = True
    # MCP integration
    mcp_endpoint: Optional[str] = None
    mcp_api_key: Optional[str] = None
    mcp_enable_web_search: bool = True
    mcp_enable_news_search: bool = True
    mcp_enable_jurisdiction_risk: bool = True
    mcp_enable_sanctions_screening: bool = True


class EvaluationConfig(BaseModel):
    """Configuration for the evaluation framework."""
    enabled: bool = True
    intro_weight: float = 0.3
    narrative_weight: float = 0.7
    quality_threshold: float = 0.7
    max_refinement_iterations: int = 3


class WorkflowFeatures(BaseModel):
    """Feature toggles for the workflow pipeline."""
    enable_privacy_guard: bool = True
    enable_external_intelligence: bool = True
    enable_iterative_refinement: bool = True
    enable_risk_extraction: bool = True
    enable_account_linking: bool = True
    enable_evaluation: bool = True
    max_refinement_iterations: int = 3
    quality_threshold: float = 0.7
    typology_confidence_threshold: float = 0.3


class Settings(BaseModel):
    """Global settings for Axiom."""
    
    # Default HuggingFace token (backward compat / fallback)
    hf_token: str = Field(default="")
    gemini_api_key: str = Field(default="")
    
    # ── Round-robin token pools (production) ──
    hf_token_pool: List[str] = Field(default_factory=list)
    gemini_api_key_pool: List[str] = Field(default_factory=list)
    
    # Model-specific tokens (optional, legacy)
    hf_token_mistral: Optional[str] = None
    hf_token_llama_8b: Optional[str] = None
    hf_token_llama_70b: Optional[str] = None
    
    # Agent configurations
    crime_detection_agent: AgentConfig = Field(default_factory=AgentConfig)
    planning_agent: AgentConfig = Field(default_factory=AgentConfig)
    transaction_fraud_agent: AgentConfig = Field(default_factory=AgentConfig)
    volume_velocity_agent: AgentConfig = Field(default_factory=AgentConfig)
    country_risk_agent: AgentConfig = Field(default_factory=AgentConfig)
    textual_content_agent: AgentConfig = Field(default_factory=AgentConfig)
    geographic_anomaly_agent: AgentConfig = Field(default_factory=AgentConfig)
    account_health_agent: AgentConfig = Field(default_factory=AgentConfig)
    dispute_pattern_agent: AgentConfig = Field(default_factory=AgentConfig)
    narrative_agent: AgentConfig = Field(default_factory=AgentConfig)
    compliance_agent: AgentConfig = Field(default_factory=AgentConfig)
    feedback_agent: AgentConfig = Field(default_factory=AgentConfig)
    external_intelligence_agent: AgentConfig = Field(default_factory=AgentConfig)
    
    # Feature configurations
    privacy_guard: PrivacyGuardConfig = Field(default_factory=PrivacyGuardConfig)
    external_intelligence: ExternalIntelligenceConfig = Field(
        default_factory=ExternalIntelligenceConfig
    )
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)
    workflow_features: WorkflowFeatures = Field(default_factory=WorkflowFeatures)
    
    def get_token_for_model(self, model: LLMModel) -> str:
        """Get the appropriate token for a given model.

        Priority:
        1. Round-robin pool (if populated) — via TokenRotator
        2. Model-specific env var (legacy)
        3. Default single HF_TOKEN
        """
        # ── Round-robin path (production) ──
        from core.token_rotator import get_hf_rotator

        rotator = get_hf_rotator()
        if rotator is not None:
            return rotator.next()

        # ── Legacy per-model overrides ──
        if model == LLMModel.MISTRAL_7B and self.hf_token_mistral:
            return self.hf_token_mistral
        elif model == LLMModel.LLAMA_8B and self.hf_token_llama_8b:
            return self.hf_token_llama_8b
        elif model == LLMModel.LLAMA_70B and self.hf_token_llama_70b:
            return self.hf_token_llama_70b
        return self.hf_token

    def get_gemini_api_key(self) -> str:
        """Get a Gemini API key using round-robin when pool is available."""
        from core.token_rotator import get_gemini_rotator

        rotator = get_gemini_rotator()
        if rotator is not None:
            return rotator.next()
        return self.gemini_api_key
    
    @classmethod
    def _collect_pool(cls, prefix: str, count: int) -> List[str]:
        """Read *prefix*_1 … *prefix*_N from env, ignoring blanks."""
        pool: List[str] = []
        for i in range(1, count + 1):
            val = os.getenv(f"{prefix}_{i}", "").strip()
            if val:
                pool.append(val)
        return pool

    @classmethod
    def from_env(cls) -> "Settings":
        """Load settings from environment variables."""
        hf_pool = cls._collect_pool("HF_TOKEN_POOL", 5)
        gemini_pool = cls._collect_pool("GEMINI_API_KEY_POOL", 5)

        logger.info(
            "Token pools loaded — HF: %d token(s), Gemini: %d token(s)",
            len(hf_pool),
            len(gemini_pool),
        )

        return cls(
            hf_token=os.getenv("HF_TOKEN", ""),
            hf_token_pool=hf_pool,
            gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
            gemini_api_key_pool=gemini_pool,
            hf_token_mistral=os.getenv("HF_TOKEN_MISTRAL"),
            hf_token_llama_8b=os.getenv("HF_TOKEN_LLAMA_8B"),
            hf_token_llama_70b=os.getenv("HF_TOKEN_LLAMA_70B"),
        )


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings.from_env()
    return _settings


def update_settings(new_settings: Settings) -> None:
    """Update the global settings instance."""
    global _settings
    _settings = new_settings
