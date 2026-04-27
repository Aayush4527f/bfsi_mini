import json
from typing import Any, Dict, List, Optional

from config.settings import AgentConfig, LLMModel
from config.prompt_loader import get_prompt, render_prompt
from core.base_agent import BaseAgent
from core.llm_client import LLMResponse


# Catalog of available models with descriptions for the LLM to reason about.
MODEL_CATALOG: Dict[str, str] = {
    m.value: m.name.replace("_", " ").title()
    for m in LLMModel
}

# Reverse lookup: model HF id → LLMModel enum
_MODEL_REVERSE: Dict[str, LLMModel] = {m.value: m for m in LLMModel}
# Also allow matching by enum name (case-insensitive)
_MODEL_NAME_REVERSE: Dict[str, LLMModel] = {m.name.lower(): m for m in LLMModel}


class LLMPlanningAgent(BaseAgent):
    """
    LLM selector agent for orchestration decisions.

    Two responsibilities:
    1. ``select_model_for_phase`` — choose the best LLM for a given
       pipeline phase (crime_detection, narrative_generation, etc.).
    2. ``select`` — full orchestration decision (original behaviour).

    Returns strict JSON so ``PlanningAgent`` can map it back to the
    existing ``OrchestrationDecision`` output shape.
    """

    VALID_PHASES = {
        "crime_detection",
        "external_intelligence",
        "typology_analysis",
        "narrative_generation",
        "compliance_validation",
        "iterative_refinement",
        "planning",
    }

    VALID_ACTIONS = {"spawn_agents", "generate_narrative", "validate", "refine", "complete"}

    def __init__(self, config: Optional[AgentConfig] = None, **kwargs):
        super().__init__(name="LLM Planner Selector Agent", config=config, **kwargs)

    # ── System prompt ────────────────────────────────────────────
    def get_system_prompt(self) -> str:
        return get_prompt("llm_planner", "system_prompt")

    # ── Perceive / Reason / Act (BaseAgent contract) ─────────────
    def perceive(self, input_data: Any) -> Dict[str, Any]:
        if isinstance(input_data, dict):
            return input_data
        return {"payload": input_data}

    def reason(self, perceived_data: Dict[str, Any]) -> LLMResponse:
        prompt = render_prompt("llm_planner", "reason_prompt", args={
            "payload": json.dumps(perceived_data, default=str),
        })
        return self._call_llm(prompt=prompt, use_cot=False)

    def act(self, reasoning_result: LLMResponse) -> Dict[str, Any]:
        return self._normalize_decision(self._safe_json_parse(reasoning_result.content))

    # ── Orchestration decision (original API) ────────────────────
    def select(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        response = self.reason(self.perceive(payload))
        return self.act(response)

    # ── NEW: Model selection for a single phase ──────────────────
    def select_model_for_phase(
        self,
        phase: str,
        context: Dict[str, Any],
    ) -> Optional[LLMModel]:
        """Ask the LLM which model is best suited for *phase*.

        Returns
        -------
        LLMModel or None
            The chosen model, or ``None`` when the LLM output cannot be
            mapped to a valid ``LLMModel`` (caller should fall back).
        """
        catalog_str = "\n".join(
            f"  - {hf_id}" for hf_id in MODEL_CATALOG
        )

        prompt = (
            "You are selecting the best LLM for a pipeline phase.\n"
            f"Phase: {phase}\n\n"
            "Available models (use the exact HuggingFace ID string):\n"
            f"{catalog_str}\n\n"
            "Context about the current case:\n"
            f"{json.dumps(context, default=str)[:1500]}\n\n"
            "Rules:\n"
            "- For complex analysis / narrative generation, prefer larger models (70B, 72B).\n"
            "- For simple detection / classification, smaller models (7B, 3B) are fine.\n"
            "- For compliance validation, prefer models good at structured reasoning.\n"
            "Return ONLY a JSON object: {\"selected_llm\": \"<exact HF model ID>\", \"reasoning\": \"<1 sentence>\"}\n"
            "No markdown, no code fences."
        )

        try:
            response = self._call_llm(prompt, use_cot=False)
            data = self._safe_json_parse(response.content)
            return self._resolve_model(data.get("selected_llm", ""))
        except Exception:
            return None

    # ── Internal helpers ─────────────────────────────────────────
    @staticmethod
    def _resolve_model(raw: str) -> Optional[LLMModel]:
        """Map a raw string to an ``LLMModel`` enum, or ``None``."""
        raw = raw.strip()
        if not raw:
            return None

        # Exact HF id match
        if raw in _MODEL_REVERSE:
            return _MODEL_REVERSE[raw]

        # Enum name match (case-insensitive)
        if raw.lower() in _MODEL_NAME_REVERSE:
            return _MODEL_NAME_REVERSE[raw.lower()]

        # Substring / fuzzy: pick the first model whose id contains raw
        raw_lower = raw.lower()
        for hf_id, model_enum in _MODEL_REVERSE.items():
            if raw_lower in hf_id.lower() or hf_id.lower() in raw_lower:
                return model_enum

        return None

    def _normalize_decision(self, data: Dict[str, Any]) -> Dict[str, Any]:
        phase_name = str(data.get("phase_name", "")).strip()
        if phase_name not in self.VALID_PHASES:
            phase_name = "planning"

        action = str(data.get("action", "complete")).strip().lower()
        if action not in self.VALID_ACTIONS:
            action = "complete"

        agents_to_activate = data.get("agents_to_activate", [])
        if not isinstance(agents_to_activate, list):
            agents_to_activate = []
        agents_to_activate = [str(a).strip() for a in agents_to_activate if str(a).strip()]

        priority_order = data.get("priority_order", [])
        if not isinstance(priority_order, list):
            priority_order = []
        priority_order = [str(a).strip() for a in priority_order if str(a).strip()]

        reasoning = str(data.get("reasoning", "")).strip()
        selected_llm = str(data.get("selected_llm", "")).strip()

        try:
            confidence = float(data.get("confidence", 0.0))
        except Exception:
            confidence = 0.0
        confidence = max(0.0, min(1.0, confidence))

        return {
            "phase_name": phase_name,
            "selected_llm": selected_llm,
            "action": action,
            "agents_to_activate": agents_to_activate,
            "priority_order": priority_order,
            "requires_external_intelligence": bool(data.get("requires_external_intelligence", False)),
            "requires_refinement": bool(data.get("requires_refinement", False)),
            "reasoning": reasoning,
            "confidence": confidence,
        }

    def _safe_json_parse(self, text: str) -> Dict[str, Any]:
        try:
            return json.loads(text)
        except Exception:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except Exception:
                    pass
        return {}
