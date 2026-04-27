"""
LLM Client for HuggingFace Inference API.
"""

import logging
import time
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from huggingface_hub import InferenceClient
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

from config.settings import LLMModel, get_settings
from config.prompt_loader import get_prompt
from core.token_rotator import get_hf_rotator, get_gemini_rotator

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Response from LLM with metadata for debugging."""
    content: str
    model: str
    prompt: str
    raw_response: Any
    execution_time: float
    system_prompt: str = ""
    token_count: Optional[int] = None
    error: Optional[str] = None


@dataclass
class DebugInfo:
    """Debug information for a single LLM call."""
    prompt: str
    response: str
    model: str
    execution_time: float
    system_prompt: str = ""
    timestamp: float = field(default_factory=time.time)


class LLMClient:
    """
    Unified client for HuggingFace Inference API.
    Supports multiple models with round-robin token rotation.
    """
    
    def __init__(self, default_model: LLMModel = LLMModel.MISTRAL_7B):
        self.default_model = default_model
        self.settings = get_settings()
        self.debug_history: List[DebugInfo] = []
    
    def _is_gemini_model(self, model: LLMModel) -> bool:
        """Check if the model is a Gemini model."""
        return model.value.startswith("gemini-")

    # Gemini timeout / retry configuration
    GEMINI_CONNECT_TIMEOUT = 10    # seconds – TCP handshake
    GEMINI_READ_TIMEOUT    = 120   # seconds – wait for LLM response
    GEMINI_MAX_RETRIES     = 3
    GEMINI_RETRY_BACKOFF   = 2     # exponential multiplier

    def _get_gemini_client(self):
        """Create a Gemini client using the next token from the rotator."""
        if not GEMINI_AVAILABLE:
            raise ImportError("google-genai package is not installed.")

        api_key = self.settings.get_gemini_api_key()
        if not api_key:
            raise ValueError("No Gemini API key configured.")
        http_opts = types.HttpOptions(
            timeout=self.GEMINI_READ_TIMEOUT * 1000,   # milliseconds
        )
        return genai.Client(api_key=api_key, http_options=http_opts), api_key

    def _get_hf_client(self, model: LLMModel):
        """Create an InferenceClient using the next token from the rotator."""
        token = self.settings.get_token_for_model(model)
        if not token:
            raise ValueError(f"No HuggingFace token configured for model {model.value}")

        _PROVIDERS = {
            LLMModel.QWEN_2_5_7B_1M: "featherless-ai",
            LLMModel.QWEN_2_5_32B: "featherless-ai",
            LLMModel.GPT_OSS_120B: "groq",
        }
        model_id = model.value.split(":")[0]
        kwargs = dict(model=model_id, token=token)
        provider = _PROVIDERS.get(model)
        if provider:
            kwargs["provider"] = provider
        kwargs["timeout"] = 180
        return InferenceClient(**kwargs), token
    
    def generate(
        self,
        prompt: str,
        model: Optional[LLMModel] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        top_p: float = 0.9,
        top_k: Optional[int] = None,
    ) -> LLMResponse:
        """
        Generate a response from the LLM.
        
        Args:
            prompt: The user prompt
            model: LLM model to use (defaults to instance default)
            system_prompt: Optional system prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            LLMResponse with content and metadata
        """
        model = model or self.default_model
        start_time = time.time()
        error = None
        content = ""
        raw_response = None

        if self._is_gemini_model(model):
            used_token = None
            last_error = None
            for attempt in range(1, self.GEMINI_MAX_RETRIES + 1):
                try:
                    client, used_token = self._get_gemini_client()
                    config = types.GenerateContentConfig(
                        system_instruction=system_prompt if system_prompt else None,
                        temperature=temperature,
                        max_output_tokens=max_tokens,
                        top_p=top_p,
                        top_k=top_k,
                    )
                    response = client.models.generate_content(
                        model=model.value,
                        contents=prompt,
                        config=config,
                    )
                    raw_response = response
                    content = response.text
                    # Report success to rotator
                    rotator = get_gemini_rotator()
                    if rotator and used_token:
                        rotator.report_success(used_token)
                    last_error = None
                    break  # success
                except (TimeoutError, ConnectionError, OSError) as e:
                    last_error = e
                    wait = self.GEMINI_RETRY_BACKOFF ** attempt
                    logger.warning(
                        "Gemini timeout (attempt %d/%d) for %s – retrying in %ds: %s",
                        attempt, self.GEMINI_MAX_RETRIES, model.value, wait, e,
                    )
                    time.sleep(wait)
                except Exception as e:
                    last_error = e
                    # Report failure to rotator
                    rotator = get_gemini_rotator()
                    if rotator and used_token:
                        rotator.report_failure(used_token)
                    break  # non-retryable error

            if last_error is not None:
                error = str(last_error)
                content = f"Gemini Error: {error}"
                rotator = get_gemini_rotator()
                if rotator and used_token:
                    rotator.report_failure(used_token)
        else:
            # Build messages
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            # Retry loop: auto-rotate to next token on 401 / auth errors
            HF_MAX_AUTH_RETRIES = 3
            used_token = None
            for _hf_attempt in range(1, HF_MAX_AUTH_RETRIES + 1):
                try:
                    client, used_token = self._get_hf_client(model)
                except ValueError:
                    raise

                try:
                    # Try chat completion first
                    chat_args = dict(
                        messages=messages,
                        temperature=temperature,
                        max_tokens=max_tokens,
                        top_p=top_p,
                    )
                    response = client.chat_completion(**chat_args)
                    raw_response = response
                    content = response.choices[0].message.content
                    # Report success to rotator
                    rotator = get_hf_rotator()
                    if rotator and used_token:
                        rotator.report_success(used_token)
                    break  # success — exit retry loop
                except Exception as e:
                    err_str = str(e)
                    # ── Auth error → mark token bad & retry with next token ──
                    if "401" in err_str or "Unauthorized" in err_str or "Invalid username or password" in err_str:
                        logger.warning(
                            "HF token auth failure (attempt %d/%d) for %s – rotating token: %s",
                            _hf_attempt, HF_MAX_AUTH_RETRIES, model.value, err_str[:120],
                        )
                        rotator = get_hf_rotator()
                        if rotator and used_token:
                            # Mark 5 consecutive failures so it enters cooldown immediately
                            for _ in range(5):
                                rotator.report_failure(used_token)
                        if _hf_attempt < HF_MAX_AUTH_RETRIES:
                            continue  # try next token
                        # All retries exhausted
                        error = err_str
                        content = f"HF Error: {error}"
                        break

                    # Fallback to text generation if chat is not supported
                    # Skip fallback for third-party providers (they only support chat)
                    _PROVIDER_MODELS = {LLMModel.QWEN_2_5_7B_1M, LLMModel.QWEN_2_5_32B}
                    if ("not a chat model" in err_str or "model_not_supported" in err_str) and model not in _PROVIDER_MODELS:
                        try:
                            # Format prompt for text generation
                            formatted_prompt = ""
                            if system_prompt:
                                formatted_prompt = f"<s>[INST] {system_prompt}\n\n{prompt} [/INST]"
                            else:
                                formatted_prompt = f"<s>[INST] {prompt} [/INST]"

                            response = client.text_generation(
                                formatted_prompt,
                                temperature=temperature,
                                max_new_tokens=max_tokens,
                                return_full_text=False,
                            )
                            raw_response = response
                            content = response
                            rotator = get_hf_rotator()
                            if rotator and used_token:
                                rotator.report_success(used_token)
                        except Exception as e2:
                            error = str(e2)
                            content = f"HF Error: {error}"
                            rotator = get_hf_rotator()
                            if rotator and used_token:
                                rotator.report_failure(used_token)
                    else:
                        error = err_str
                        content = f"HF Error: {error}"
                        rotator = get_hf_rotator()
                        if rotator and used_token:
                            rotator.report_failure(used_token)
                    break  # non-auth errors don't retry
        
        execution_time = time.time() - start_time
        
        # Store debug info
        self.debug_history.append(DebugInfo(
            prompt=prompt,
            response=content,
            model=model.value,
            execution_time=execution_time,
            system_prompt=system_prompt or "",
        ))
        
        return LLMResponse(
            content=content,
            model=model.value,
            prompt=prompt,
            raw_response=raw_response,
            execution_time=execution_time,
            system_prompt=system_prompt or "",
            error=error,
        )
    
    def generate_with_cot(
        self,
        prompt: str,
        model: Optional[LLMModel] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        top_p: float = 0.9,
        top_k: Optional[int] = None,
    ) -> LLMResponse:
        """
        Generate a response using Chain-of-Thought prompting.
        Appends CoT instruction to the prompt.
        """
        cot_suffix = get_prompt("llm_client", "cot_suffix")
        enhanced_prompt = prompt + cot_suffix
        
        return self.generate(
            prompt=enhanced_prompt,
            model=model,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            top_k=top_k,
        )
    
    def test_connection(self, model: Optional[LLMModel] = None) -> Dict[str, Any]:
        """Test the connection to the HuggingFace API."""
        model = model or self.default_model
        try:
            response = self.generate(
                prompt=get_prompt("llm_client", "test_connection_prompt"),
                model=model,
                max_tokens=50,
            )
            return {
                "status": "success" if not response.error else "error",
                "model": model.value,
                "response": response.content,
                "execution_time": response.execution_time,
                "error": response.error,
            }
        except Exception as e:
            return {
                "status": "error",
                "model": model.value,
                "error": str(e),
            }
    
    def clear_debug_history(self) -> None:
        """Clear the debug history."""
        self.debug_history.clear()
    
    def get_debug_history(self) -> List[DebugInfo]:
        """Get the debug history."""
        return self.debug_history.copy()
