"""
Axiom - Gradio Frontend
Multi-agent SAR Narrative Generation with Full Debug Visualization
"""

import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning, module="pandas")
warnings.filterwarnings("ignore", message=".*Pandas4Warning.*")
warnings.filterwarnings("ignore", message=".*future.no_silent_downcasting.*")
warnings.filterwarnings("ignore", message=".*copy keyword is deprecated.*")

import gradio as gr
import json
import time
from datetime import datetime
from typing import Optional, List, Dict, Any

from config.settings import Settings, LLMModel, AgentConfig, update_settings
from workflow import AxiomWorkflow, WorkflowStepResult
from data.sample_cases import get_sample_case, SAMPLE_CASES
from data.schemas import CaseData


# Global state
current_workflow: Optional[AxiomWorkflow] = None
workflow_steps: List[Dict[str, Any]] = []
last_case_data: Optional[CaseData] = None
last_settings_args: Optional[Dict[str, Any]] = None


MODEL_CHOICES = [
    # Mistral
    "Mistral 7B v0.2",
    "Mistral 7B v0.3",
    "Mixtral 8x7B",
    "Mistral Nemo",
    # Meta Llama
    "Llama 3.2 1B",
    "Llama 3.2 3B",
    "Llama 3.1 8B",
    "Llama 3.3 70B",
    "Llama 3.1 70B",
    # Microsoft
    "Phi-3 Mini",
    "Phi-3.5 Mini",
    # Google
    "Gemma 2 2B",
    "Gemma 2 9B",
    "Gemma 2 27B",
    # Qwen
    "Qwen 2.5 3B",
    "Qwen 2.5 7B",
    "Qwen 2.5 72B",
    "Qwen 2.5 Coder 32B",
    # DeepSeek
    "DeepSeek R1",
    # NousResearch
    "Hermes 3 8B",
    # Google Gemini
    "Gemini 3.0 Flash",
    "Gemini 2.5 Flash",
    "Gemini 2.0 Flash",
]

MODEL_MAP = {
    "Mistral 7B v0.2": LLMModel.MISTRAL_7B,
    "Mistral 7B v0.3": LLMModel.MISTRAL_7B_V03,
    "Mixtral 8x7B": LLMModel.MIXTRAL_8X7B,
    "Mistral Nemo": LLMModel.MISTRAL_NEMO,
    "Llama 3.2 1B": LLMModel.LLAMA_3_2_1B,
    "Llama 3.2 3B": LLMModel.LLAMA_8B,
    "Llama 3.1 8B": LLMModel.LLAMA_3_1_8B,
    "Llama 3.3 70B": LLMModel.LLAMA_70B,
    "Llama 3.1 70B": LLMModel.LLAMA_3_1_70B,
    "Phi-3 Mini": LLMModel.PHI_3_MINI,
    "Phi-3.5 Mini": LLMModel.PHI_3_5_MINI,
    "Gemma 2 2B": LLMModel.GEMMA_2_2B,
    "Gemma 2 9B": LLMModel.GEMMA_2_9B,
    "Gemma 2 27B": LLMModel.GEMMA_2_27B,
    "Qwen 2.5 3B": LLMModel.QWEN_2_5_3B,
    "Qwen 2.5 7B": LLMModel.QWEN_2_5_7B,
    "Qwen 2.5 72B": LLMModel.QWEN_2_5_72B,
    "Qwen 2.5 Coder 32B": LLMModel.QWEN_2_5_CODER_32B,
    "DeepSeek R1": LLMModel.DEEPSEEK_R1,
    "Hermes 3 8B": LLMModel.HERMES_3_8B,
    "Gemini 3.0 Flash": LLMModel.GEMINI_3_0_FLASH,
    "Gemini 2.5 Flash": LLMModel.GEMINI_2_5_FLASH,
    "Gemini 2.5 Flash Lite": LLMModel.GEMINI_2_5_FLASH_LITE,
    "Gemini 2.5 Pro": LLMModel.GEMINI_2_5_PRO,
    "Gemini 2.0 Flash": LLMModel.GEMINI_2_0_FLASH,
    "Gemini 2.0 Flash Lite": LLMModel.GEMINI_2_0_FLASH_LITE,
}


def create_settings_from_ui(
    hf_token: str,
    gemini_api_key: str,
    hf_token_mistral: str,
    hf_token_llama_8b: str,
    hf_token_llama_70b: str,
    crime_model: str,
    planning_model: str,
    narrative_model: str,
    compliance_model: str,
    typology_model: str,
) -> Settings:
    """Create Settings from UI inputs."""
    settings = Settings(
        hf_token=hf_token or "",
        gemini_api_key=gemini_api_key or "",
        hf_token_mistral=hf_token_mistral or None,
        hf_token_llama_8b=hf_token_llama_8b or None,
        hf_token_llama_70b=hf_token_llama_70b or None,
        crime_detection_agent=AgentConfig(model=MODEL_MAP.get(crime_model, LLMModel.LLAMA_3_1_8B)),
        planning_agent=AgentConfig(model=MODEL_MAP.get(planning_model, LLMModel.LLAMA_3_1_8B)),
        narrative_agent=AgentConfig(model=MODEL_MAP.get(narrative_model, LLMModel.LLAMA_3_1_8B)),
        compliance_agent=AgentConfig(model=MODEL_MAP.get(compliance_model, LLMModel.LLAMA_3_1_8B)),
        transaction_fraud_agent=AgentConfig(model=MODEL_MAP.get(typology_model, LLMModel.LLAMA_3_1_8B)),
        volume_velocity_agent=AgentConfig(model=MODEL_MAP.get(typology_model, LLMModel.LLAMA_3_1_8B)),
        country_risk_agent=AgentConfig(model=MODEL_MAP.get(typology_model, LLMModel.LLAMA_3_1_8B)),
        textual_content_agent=AgentConfig(model=MODEL_MAP.get(typology_model, LLMModel.LLAMA_3_1_8B)),
        geographic_anomaly_agent=AgentConfig(model=MODEL_MAP.get(typology_model, LLMModel.LLAMA_3_1_8B)),
        account_health_agent=AgentConfig(model=MODEL_MAP.get(typology_model, LLMModel.LLAMA_3_1_8B)),
        dispute_pattern_agent=AgentConfig(model=MODEL_MAP.get(typology_model, LLMModel.LLAMA_3_1_8B)),
        feedback_agent=AgentConfig(model=MODEL_MAP.get(narrative_model, LLMModel.LLAMA_3_1_8B)),
        external_intelligence_agent=AgentConfig(model=MODEL_MAP.get(planning_model, LLMModel.LLAMA_3_1_8B)),
    )
    return settings


def load_sample_case(case_type: str) -> str:
    """Load a sample case and return as JSON."""
    if not case_type:
        return ""
    try:
        case = get_sample_case(case_type)
        return json.dumps(case.model_dump(), indent=2, default=str)
    except Exception as e:
        return f"Error loading case: {e}"


def format_step_result(step: WorkflowStepResult) -> Dict[str, Any]:
    """Format a step result for display."""
    return {
        "Step": step.step_name,
        "Agent": step.agent_name,
        "Status": step.status,
        "Time": f"{step.execution_time:.2f}s",
        "Error": step.error or "None",
    }


def run_workflow(
    case_json: str,
    hf_token: str,
    gemini_api_key: str,
    hf_token_mistral: str,
    hf_token_llama_8b: str,
    hf_token_llama_70b: str,
    crime_model: str,
    planning_model: str,
    narrative_model: str,
    compliance_model: str,
    typology_model: str,
    enable_privacy_guard: bool,
    enable_external_intelligence: bool,
    enable_iterative_refinement: bool,
    max_iterations: int,
    quality_threshold: float,
    progress=gr.Progress(),
):
    """Run the complete workflow with all feature toggles."""
    global current_workflow, workflow_steps, last_case_data, last_settings_args
    workflow_steps = []
    
    if not hf_token:
        yield ("❌ Error: Please provide a HuggingFace token", "", "", "", "", "", "", "", "")
        return
    
    try:
        case_dict = json.loads(case_json)
        case_data = CaseData(**case_dict)
    except Exception as e:
        yield (f"❌ Error parsing case data: {e}", "", "", "", "", "", "", "", "")
        return
    
    settings = create_settings_from_ui(
        hf_token, gemini_api_key, hf_token_mistral, hf_token_llama_8b, hf_token_llama_70b,
        crime_model, planning_model, narrative_model, compliance_model, typology_model,
    )
    update_settings(settings)
    
    # Persist for feedback re-runs
    last_case_data = case_data
    last_settings_args = {
        "hf_token": hf_token, "gemini_api_key": gemini_api_key, 
        "hf_token_mistral": hf_token_mistral,
        "hf_token_llama_8b": hf_token_llama_8b, "hf_token_llama_70b": hf_token_llama_70b,
        "crime_model": crime_model, "planning_model": planning_model,
        "narrative_model": narrative_model, "compliance_model": compliance_model,
        "typology_model": typology_model,
        "enable_privacy_guard": enable_privacy_guard,
        "enable_external_intelligence": enable_external_intelligence,
        "enable_iterative_refinement": enable_iterative_refinement,
        "max_iterations": max_iterations, "quality_threshold": quality_threshold,
    }
    
    current_workflow = AxiomWorkflow(
        settings=settings,
        enable_privacy_guard=enable_privacy_guard,
        enable_external_intelligence=enable_external_intelligence,
        enable_iterative_refinement=enable_iterative_refinement,
        max_refinement_iterations=int(max_iterations),
        quality_threshold=quality_threshold,
    )
    
    steps_output = []
    crime_debug = ""
    typology_debug = ""
    narrative_output = ""
    compliance_output = ""
    external_intel_output = ""
    privacy_output = ""
    llm_debug = ""  # Track all LLM calls
    
    try:
        progress(0, desc="Starting workflow...")
        
        for i, step_result in enumerate(current_workflow.run_step_by_step(case_data)):
            if isinstance(step_result, str):
                progress((i + 1) / 15, desc=step_result)
                continue
            
            if isinstance(step_result, dict):
                # Analytical tools or privacy guard intermediate output
                step_key = step_result.get("step", "")
                if step_key == "privacy_guard":
                    privacy_output = f"""### Privacy Guard Report
**Entities found:** {step_result.get('entities_found', 0)}
PII was {'detected and anonymized' if step_result.get('entities_found', 0) > 0 else 'not detected'} before LLM processing.
"""
                elif step_key == "analytical_tools":
                    external_intel_output += f"""
---
### Analytical Tools
- **Risk Indicators Extracted:** {step_result.get('risk_indicators', 0)}
- **Account Clusters Detected:** {step_result.get('account_clusters', 0)}
"""
                continue
            
            if isinstance(step_result, WorkflowStepResult):
                workflow_steps.append(step_result)
                steps_output.append(format_step_result(step_result))
                
                if step_result.agent_name == "crime_detection":
                    crime_debug = f"""### Crime Detection Results
**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s

```json
{json.dumps(step_result.result, indent=2, default=str) if step_result.result else 'No result'}
```
"""
                
                elif step_result.agent_name == "external_intelligence":
                    external_intel_output = f"""### External Intelligence Report
**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s

```json
{json.dumps(
    step_result.result if isinstance(step_result.result, dict)
    else step_result.result.model_dump() if hasattr(step_result.result, 'model_dump')
    else str(step_result.result),
    indent=2, default=str
) if step_result.result else 'No results'}
```
""" + external_intel_output
                
                elif step_result.agent_name in [
                    "transaction_fraud", "volume_velocity", "country_risk",
                    "textual_content", "geographic_anomaly", "account_health", "dispute_pattern"
                ]:
                    typology_debug += f"""### {step_result.step_name}
**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s

```json
{json.dumps(
    step_result.result.model_dump() if hasattr(step_result.result, 'model_dump')
    else step_result.result, indent=2, default=str
) if step_result.result else 'No result'}
```
---
"""
                
                elif step_result.agent_name == "narrative":
                    if step_result.result:
                        narrative_output = (
                            step_result.result.full_narrative
                            if hasattr(step_result.result, "full_narrative")
                            else str(step_result.result)
                        )
                    else:
                        narrative_output = f"Error: {step_result.error}"
                
                elif step_result.agent_name == "compliance":
                    if step_result.result:
                        result = step_result.result
                        compliance_output = f"""### Compliance Validation Results

**Overall Score:** {result.overall_score:.2%}
**Passed:** {'✅ Yes' if result.passed else '❌ No'}

#### Scores:
- Semantic Coherence: {result.semantic_coherence_score:.2%}
- Regulatory Alignment: {result.regulatory_alignment_score:.2%}
- Completeness: {result.completeness_score:.2%}

#### Issues:
{chr(10).join('- ' + issue for issue in result.issues) if result.issues else 'None'}

#### Suggestions:
{chr(10).join('- ' + s for s in result.suggestions) if result.suggestions else 'None'}

#### Detailed Checks:
"""
                        for check in result.checks:
                            compliance_output += f"- **{check.check_name}**: {'✅' if check.passed else '❌'} ({check.score:.2%}) - {check.details}\n"
                    else:
                        compliance_output = f"Error: {step_result.error}"
                
                elif step_result.agent_name == "feedback":
                    compliance_output += f"\n---\n### Refinement: {step_result.step_name}\n**Status:** {step_result.status}\n"
                
                # Accumulate LLM calls for debugging
                if hasattr(step_result, 'llm_calls') and step_result.llm_calls:
                    for llm_call in step_result.llm_calls:
                        llm_debug += f"""
---
### {step_result.step_name} - {llm_call.get('step_type', 'unknown').title()}
**Agent:** {llm_call.get('agent', 'unknown')} | **Model:** {llm_call.get('model', 'unknown')} | **Time:** {llm_call.get('execution_time', 0):.2f}s

<details>
<summary><b>📝 Prompt</b> (click to expand)</summary>

```
{llm_call.get('prompt', 'No prompt')[:2000]}{'...' if len(llm_call.get('prompt', '')) > 2000 else ''}
```
</details>

<details>
<summary><b>🤖 Response</b> (click to expand)</summary>

```
{llm_call.get('response', 'No response')[:2000]}{'...' if len(llm_call.get('response', '')) > 2000 else ''}
```
</details>
"""
                
                # Build steps table
                steps_table = "| Step | Agent | Status | Time |\n|------|-------|--------|------|\n"
                for s in steps_output:
                    emoji = "✅" if s["Status"] == "completed" else "❌" if s["Status"] == "failed" else "⏳"
                    steps_table += f"| {s['Step']} | {s['Agent']} | {emoji} {s['Status']} | {s['Time']} |\n"
                
                yield (
                    steps_table,
                    crime_debug,
                    typology_debug or "No typology analysis yet...",
                    narrative_output or "Generating narrative...",
                    compliance_output or "Pending...",
                    external_intel_output or "Not enabled or pending...",
                    privacy_output or "Not enabled...",
                    llm_debug or "No LLM calls yet...",
                    json.dumps({"steps": steps_output}, indent=2),
                )
        
        progress(1.0, desc="Workflow complete!")
        
    except Exception as e:
        yield (
            f"❌ Workflow error: {e}",
            crime_debug,
            typology_debug,
            narrative_output,
            f"Error: {e}",
            external_intel_output,
            privacy_output,
            llm_debug,
            json.dumps({"error": str(e)}, indent=2),
        )


def apply_feedback_and_rerun(
    feedback_type: str,
    feedback_original: str,
    feedback_suggested: str,
    feedback_reason: str,
    hf_token: str,
    gemini_api_key: str,
    hf_token_mistral: str,
    hf_token_llama_8b: str,
    hf_token_llama_70b: str,
    crime_model: str,
    planning_model: str,
    narrative_model: str,
    compliance_model: str,
    typology_model: str,
    enable_privacy_guard: bool,
    enable_external_intelligence: bool,
    enable_iterative_refinement: bool,
    max_iterations: int,
    quality_threshold: float,
    progress=gr.Progress(),
):
    """Apply human feedback by re-running only the narrative and compliance stages."""
    global current_workflow, workflow_steps, last_case_data
    
    if last_case_data is None:
        yield (
            "❌ Error: No previous workflow run found. Please run the full workflow first.",
            "", "", "", "", "", "", "", "",
        )
        return
    
    if current_workflow is None:
        yield (
            "Error: No previous workflow instance found. Please run the full workflow first.",
            "", "", "", "", "", "", "", "",
        )
        return
    
    if not feedback_suggested and not feedback_original:
        yield (
            "Error: Please provide feedback text (original text or suggested change).",
            "", "", "", "", "", "", "", "",
        )
        return
    
    workflow_steps = []
    
    # Build feedback list
    human_feedback = [{
        "feedback_type": feedback_type or "general",
        "original_text": feedback_original or "",
        "suggested_text": feedback_suggested or "",
        "reason": feedback_reason or "",
    }]
    
    # Reuse existing workflow instance — no need to recreate from scratch
    # The workflow already has cached intermediate results from the first run
    
    steps_output = []
    crime_debug = ""
    typology_debug = ""
    narrative_output = ""
    compliance_output = ""
    external_intel_output = ""
    privacy_output = ""
    llm_debug = ""
    
    try:
        progress(0, desc="Re-running narrative & compliance with feedback...")
        
        for i, step_result in enumerate(
            current_workflow.run_feedback_refinement(last_case_data, human_feedback=human_feedback)
        ):
            if isinstance(step_result, str):
                progress((i + 1) / 15, desc=step_result)
                continue
            
            if isinstance(step_result, dict):
                step_key = step_result.get("step", "")
                if step_key == "privacy_guard":
                    privacy_output = f"""### Privacy Guard Report
**Entities found:** {step_result.get('entities_found', 0)}
PII was {'detected and anonymized' if step_result.get('entities_found', 0) > 0 else 'not detected'} before LLM processing.
"""
                elif step_key == "analytical_tools":
                    external_intel_output += f"""
---
### Analytical Tools
- **Risk Indicators Extracted:** {step_result.get('risk_indicators', 0)}
- **Account Clusters Detected:** {step_result.get('account_clusters', 0)}
"""
                continue
            
            if isinstance(step_result, WorkflowStepResult):
                workflow_steps.append(step_result)
                steps_output.append(format_step_result(step_result))
                
                if step_result.agent_name == "crime_detection":
                    crime_debug = f"""### Crime Detection Results
**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s

```json
{json.dumps(step_result.result, indent=2, default=str) if step_result.result else 'No result'}
```
"""
                
                elif step_result.agent_name == "external_intelligence":
                    external_intel_output = f"""### External Intelligence Report
**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s

```json
{json.dumps(
    step_result.result if isinstance(step_result.result, dict)
    else step_result.result.model_dump() if hasattr(step_result.result, 'model_dump')
    else str(step_result.result),
    indent=2, default=str
) if step_result.result else 'No results'}
```
""" + external_intel_output
                
                elif step_result.agent_name in [
                    "transaction_fraud", "volume_velocity", "country_risk",
                    "textual_content", "geographic_anomaly", "account_health", "dispute_pattern"
                ]:
                    typology_debug += f"""### {step_result.step_name}
**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s

```json
{json.dumps(
    step_result.result.model_dump() if hasattr(step_result.result, 'model_dump')
    else step_result.result, indent=2, default=str
) if step_result.result else 'No result'}
```
---
"""
                
                elif step_result.agent_name == "narrative":
                    if step_result.result:
                        narrative_output = (
                            step_result.result.full_narrative
                            if hasattr(step_result.result, "full_narrative")
                            else str(step_result.result)
                        )
                    else:
                        narrative_output = f"Error: {step_result.error}"
                
                elif step_result.agent_name == "compliance":
                    if step_result.result:
                        result = step_result.result
                        compliance_output = f"""### Compliance Validation Results

**Overall Score:** {result.overall_score:.2%}
**Passed:** {'✅ Yes' if result.passed else '❌ No'}

#### Scores:
- Semantic Coherence: {result.semantic_coherence_score:.2%}
- Regulatory Alignment: {result.regulatory_alignment_score:.2%}
- Completeness: {result.completeness_score:.2%}

#### Issues:
{chr(10).join('- ' + issue for issue in result.issues) if result.issues else 'None'}

#### Suggestions:
{chr(10).join('- ' + s for s in result.suggestions) if result.suggestions else 'None'}

#### Detailed Checks:
"""
                        for check in result.checks:
                            compliance_output += f"- **{check.check_name}**: {'✅' if check.passed else '❌'} ({check.score:.2%}) - {check.details}\n"
                    else:
                        compliance_output = f"Error: {step_result.error}"
                
                elif step_result.agent_name == "feedback":
                    compliance_output += f"\n---\n### Refinement: {step_result.step_name}\n**Status:** {step_result.status}\n"
                
                # Accumulate LLM calls for debugging
                if hasattr(step_result, 'llm_calls') and step_result.llm_calls:
                    for llm_call in step_result.llm_calls:
                        llm_debug += f"""
---
### {step_result.step_name} - {llm_call.get('step_type', 'unknown').title()}
**Agent:** {llm_call.get('agent', 'unknown')} | **Model:** {llm_call.get('model', 'unknown')} | **Time:** {llm_call.get('execution_time', 0):.2f}s

<details>
<summary><b> Prompt</b> (click to expand)</summary>

```
{llm_call.get('prompt', 'No prompt')[:2000]}{'...' if len(llm_call.get('prompt', '')) > 2000 else ''}
```
</details>

<details>
<summary><b> Response</b> (click to expand)</summary>

```
{llm_call.get('response', 'No response')[:2000]}{'...' if len(llm_call.get('response', '')) > 2000 else ''}
```
</details>
"""
                
                # Build steps table
                steps_table = "### 🔄 Feedback Refinement in Progress\n\n"
                steps_table += "| Step | Agent | Status | Time |\n|------|-------|--------|------|\n"
                for s in steps_output:
                    emoji = "✅" if s["Status"] == "completed" else "❌" if s["Status"] == "failed" else "⏳"
                    steps_table += f"| {s['Step']} | {s['Agent']} | {emoji} {s['Status']} | {s['Time']} |\n"
                
                yield (
                    steps_table,
                    crime_debug,
                    typology_debug or "No typology analysis yet...",
                    narrative_output or "Regenerating narrative with feedback...",
                    compliance_output or "Pending...",
                    external_intel_output or "Not enabled or pending...",
                    privacy_output or "Not enabled...",
                    llm_debug or "No LLM calls yet...",
                    json.dumps({"feedback_applied": human_feedback, "steps": steps_output}, indent=2),
                )
        
        progress(1.0, desc="Feedback re-run complete!")
        
    except Exception as e:
        yield (
            f"❌ Workflow error during feedback re-run: {e}",
            crime_debug,
            typology_debug,
            narrative_output,
            f"Error: {e}",
            external_intel_output,
            privacy_output,
            llm_debug,
            json.dumps({"error": str(e)}, indent=2),
        )


def create_app():
    """Create the Gradio interface."""
    
    with gr.Blocks(
        title="Axiom",
        theme=gr.themes.Soft(primary_hue="blue", secondary_hue="cyan"),
        css="""
        .container { max-width: 1400px; margin: auto; }
        .header { text-align: center; margin-bottom: 20px; }
        .debug-panel { max-height: 400px; overflow-y: auto; }
        """,
    ) as app:
        
        gr.Markdown("""
        # 🔍 Axiom
        ### Multi-Agent SAR Narrative Generation System
        
        *An agentic framework for generating FinCEN-compliant Suspicious Activity Report narratives
        using Perceive-Reason-Act agents, Chain-of-Thought prompting, and Agent-as-a-Judge validation.*
        """)
        
        with gr.Tabs():
            
            # ──────────── Tab 1: Configuration ────────────
            with gr.Tab("⚙️ Configuration"):
                gr.Markdown("### HuggingFace API Tokens")
                
                with gr.Row():
                    hf_token = gr.Textbox(label="Default HF Token", placeholder="hf_...", type="password", scale=1)
                    gemini_api_key = gr.Textbox(label="Gemini API Key", placeholder="AIza...", type="password", scale=1)
                
                with gr.Row():
                    hf_token_mistral = gr.Textbox(label="Mistral Token (opt.)", type="password")
                    hf_token_llama_8b = gr.Textbox(label="Llama 3B Token (opt.)", type="password")
                    hf_token_llama_70b = gr.Textbox(label="Llama 70B Token (opt.)", type="password")
                
                gr.Markdown("### Agent Model Selection")
                with gr.Row():
                    crime_model = gr.Dropdown(choices=MODEL_CHOICES, value="Llama 3.1 8B", label="Crime Detection")
                    planning_model = gr.Dropdown(choices=MODEL_CHOICES, value="Llama 3.1 8B", label="Planning")
                with gr.Row():
                    narrative_model = gr.Dropdown(choices=MODEL_CHOICES, value="Llama 3.1 70B", label="Narrative")
                    compliance_model = gr.Dropdown(choices=MODEL_CHOICES, value="Llama 3.1 70B", label="Compliance")
                with gr.Row():
                    typology_model = gr.Dropdown(choices=MODEL_CHOICES, value="Llama 3.1 8B", label="All Typology Agents")
                
                gr.Markdown("### Workflow Feature Toggles")
                with gr.Row():
                    enable_privacy_guard = gr.Checkbox(label="Enable Privacy Guard (PII anonymization)", value=True)
                    enable_external_intelligence = gr.Checkbox(label="Enable External Intelligence (MCP)", value=True)
                    enable_iterative_refinement = gr.Checkbox(label="Enable Iterative Refinement", value=True)
                with gr.Row():
                    max_iterations = gr.Slider(minimum=1, maximum=5, value=3, step=1, label="Max Refinement Iterations")
                    quality_threshold = gr.Slider(minimum=0.5, maximum=1.0, value=0.7, step=0.05, label="Quality Threshold")
            
            # ──────────── Tab 2: Case Input ────────────
            with gr.Tab("📋 Case Input"):
                gr.Markdown("### Load Sample Case or Input Custom Data")
                
                with gr.Row():
                    sample_case_dropdown = gr.Dropdown(
                        choices=list(SAMPLE_CASES.keys()),
                        label="Sample Cases",
                        info="Select a pre-built sample case",
                    )
                    load_sample_btn = gr.Button("Load Sample", variant="secondary")
                
                case_json = gr.Code(label="Case Data (JSON)", language="json", lines=25, interactive=True)
                
                load_sample_btn.click(fn=load_sample_case, inputs=[sample_case_dropdown], outputs=[case_json])
            
            # ──────────── Tab 3: Run Workflow ────────────
            with gr.Tab("▶️ Run Workflow"):
                gr.Markdown("### Execute the Axiom Pipeline")
                run_btn = gr.Button("🚀 Run Full Workflow", variant="primary", size="lg")
                
                gr.Markdown("### Workflow Progress")
                steps_output = gr.Markdown(value="Click 'Run Full Workflow' to start...", label="Steps")
            
            # ──────────── Tab 4: Debug Output ────────────
            with gr.Tab("🔧 Debug Output"):
                gr.Markdown("### Detailed Agent Outputs")
                
                with gr.Accordion("LLM Call History (All Prompts & Responses)", open=True):
                    llm_debug_output = gr.Markdown(value="Waiting for workflow...", elem_classes=["debug-panel"])
                
                with gr.Accordion("Crime Detection Agent", open=False):
                    crime_debug = gr.Markdown(value="Waiting for workflow...", elem_classes=["debug-panel"])
                
                with gr.Accordion("Typology Detection Agents", open=False):
                    typology_debug = gr.Markdown(value="Waiting for workflow...", elem_classes=["debug-panel"])
                
                with gr.Accordion("Raw JSON Output", open=False):
                    raw_output = gr.Code(language="json", label="Full Workflow Output", lines=20)
            
            # ──────────── Tab 5: External Intelligence ────────────
            with gr.Tab("🌐 Intelligence & Analytics"):
                gr.Markdown("### External Intelligence & Analytical Tools")
                gr.Markdown(
                    "Results from sanctions screening, PEP checks, adverse media searches, "
                    "risk indicator extraction, and account linking analysis."
                )
                external_intel_output = gr.Markdown(value="Waiting for workflow...")
                
                gr.Markdown("### Privacy Guard Report")
                privacy_output = gr.Markdown(value="Waiting for workflow...")
            
            # ──────────── Tab 6: SAR Narrative ────────────
            with gr.Tab("📄 SAR Narrative"):
                gr.Markdown("### Generated SAR Narrative")
                narrative_output = gr.Textbox(
                    label="SAR Narrative Draft",
                    lines=20,
                    interactive=True,
                    placeholder="The generated narrative will appear here...",
                )
                
                gr.Markdown("### Compliance Validation (Agent-as-a-Judge)")
                compliance_output = gr.Markdown(value="Waiting for validation...")
            
            # ──────────── Tab 7: Feedback ────────────
            with gr.Tab("💬 Feedback"):
                gr.Markdown("### Human-in-the-Loop Feedback")
                gr.Markdown("Provide structured feedback to refine the narrative.")
                
                with gr.Row():
                    feedback_type = gr.Dropdown(
                        choices=["correction", "addition", "removal", "style", "general"],
                        label="Feedback Type",
                        value="general",
                    )
                
                feedback_original = gr.Textbox(label="Original Text (if correcting)", lines=2)
                feedback_suggested = gr.Textbox(label="Suggested Text / Feedback", lines=4)
                feedback_reason = gr.Textbox(label="Reason for Change", lines=2)
                apply_feedback_btn = gr.Button("🔄 Apply Feedback & Re-generate Narrative", variant="primary")
        
        # ──────────── Wire up the run button ────────────
        run_btn.click(
            fn=run_workflow,
            inputs=[
                case_json,
                hf_token, gemini_api_key, hf_token_mistral, hf_token_llama_8b, hf_token_llama_70b,
                crime_model, planning_model, narrative_model, compliance_model, typology_model,
                enable_privacy_guard, enable_external_intelligence, enable_iterative_refinement,
                max_iterations, quality_threshold,
            ],
            outputs=[
                steps_output,
                crime_debug,
                typology_debug,
                narrative_output,
                compliance_output,
                external_intel_output,
                privacy_output,
                llm_debug_output,
                raw_output,
            ],
        )
        
        # ──────────── Wire up the feedback button ────────────
        apply_feedback_btn.click(
            fn=apply_feedback_and_rerun,
            inputs=[
                feedback_type, feedback_original, feedback_suggested, feedback_reason,
                hf_token, gemini_api_key, hf_token_mistral, hf_token_llama_8b, hf_token_llama_70b,
                crime_model, planning_model, narrative_model, compliance_model, typology_model,
                enable_privacy_guard, enable_external_intelligence, enable_iterative_refinement,
                max_iterations, quality_threshold,
            ],
            outputs=[
                steps_output,
                crime_debug,
                typology_debug,
                narrative_output,
                compliance_output,
                external_intel_output,
                privacy_output,
                llm_debug_output,
                raw_output,
            ],
        )
        
        gr.Markdown("""
        ---
        ### Architecture
        
        | Layer | Component | Description |
        |-------|-----------|-------------|
        | 🛡️ | **Privacy Guard** | Anonymizes PII before LLM processing, deanonymizes after |
        | 📥 | **Data Ingestion** | Structures semi-structured case data into canonical forms |
        | 🔍 | **Crime Detection** | Identifies potential financial crime typologies |
        | 📋 | **Planning Agent** | Dynamic orchestrator — spawns agents based on detection |
        | 🌐 | **External Intelligence** | MCP-based sanctions, PEP, adverse media screening |
        | 🎯 | **Typology Agents (7)** | Specialized analysis per crime pattern |
        | 📊 | **Analytical Tools** | Risk indicator extraction & account-linking analysis |
        | ✍️ | **Narrative Agent** | Chain-of-Thought SAR narrative generation |
        | ✅ | **Compliance Agent** | Agent-as-a-Judge validation (8 compliance dimensions) |
        | 🔄 | **Feedback Agent** | Iterative refinement with human & automated feedback |
        | 📈 | **Evaluation Framework** | Intro + Narrative scoring against FinCEN standards |
        
        **Models:** Mistral 7B v0.2 · Llama 3.2 3B · Llama 3.3 70B (HuggingFace Inference API)
        """)
    
    return app


# Alias for backward compatibility
create_ui = create_app


if __name__ == "__main__":
    app = create_app()
    app.launch(server_name="0.0.0.0", server_port=7860, share=False)
