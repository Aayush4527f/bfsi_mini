"""
API routes for Axiom.
Mirrors the Gradio UI functions as REST endpoints.
"""

import json
import os
import asyncio
import queue
import threading
import traceback
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from config.settings import Settings, LLMModel, AgentConfig, update_settings
from workflow import AxiomWorkflow, WorkflowStepResult
from data.sample_cases import get_sample_case, SAMPLE_CASES
from core.ingestion import DataIngestionLayer
from data.schemas import CaseData

from .models import (
    WorkflowRequest, FeedbackRequest, InlineFeedbackRequest,
    WorkflowResponse, SARValidationRequest, SARValidationResponse,
    PromptLogEntry,
)


router = APIRouter(prefix="/api")

# ──────────────────────────────────────────────────────────────
# Constants (same as original app.py)
# ──────────────────────────────────────────────────────────────

MODEL_CHOICES = [
    "Mistral 7B v0.2", "Mistral 7B v0.3", "Mixtral 8x7B", "Mistral Nemo",
    "Llama 3.2 1B", "Llama 3.2 3B", "Llama 3.1 8B", "Llama 3.3 70B", "Llama 3.1 70B",
    "Phi-3 Mini", "Phi-3.5 Mini",
    "Gemma 2 2B", "Gemma 2 9B", "Gemma 2 27B",
    "Qwen 2.5 3B", "Qwen 2.5 7B", "Qwen 2.5 7B 1M", "Qwen 2.5 32B", "Qwen 2.5 72B", "Qwen 2.5 Coder 32B",
    "DeepSeek R1", "Hermes 3 8B",
    "GPT OSS 120B",
    "Gemini 3.0 Flash", "Gemini 2.5 Flash", "Gemini 2.0 Flash",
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
    "Qwen 2.5 7B 1M": LLMModel.QWEN_2_5_7B_1M,
    "Qwen 2.5 32B": LLMModel.QWEN_2_5_32B,
    "Qwen 2.5 72B": LLMModel.QWEN_2_5_72B,
    "Qwen 2.5 Coder 32B": LLMModel.QWEN_2_5_CODER_32B,
    "DeepSeek R1": LLMModel.DEEPSEEK_R1,
    "Hermes 3 8B": LLMModel.HERMES_3_8B,
    "GPT OSS 120B": LLMModel.GPT_OSS_120B,
    "Gemini 3.0 Flash": LLMModel.GEMINI_3_0_FLASH,
    "Gemini 2.5 Flash": LLMModel.GEMINI_2_5_FLASH,
    "Gemini 2.5 Flash Lite": LLMModel.GEMINI_2_5_FLASH_LITE,
    "Gemini 2.5 Pro": LLMModel.GEMINI_2_5_PRO,
    "Gemini 2.0 Flash": LLMModel.GEMINI_2_0_FLASH,
    "Gemini 2.0 Flash Lite": LLMModel.GEMINI_2_0_FLASH_LITE,
}

# ──────────────────────────────────────────────────────────────
# Global state (mirrors original Gradio app state)
# ──────────────────────────────────────────────────────────────

current_workflow: Optional[AxiomWorkflow] = None
workflow_steps: List[Dict[str, Any]] = []
last_case_data: Optional[CaseData] = None
last_settings_args: Optional[Dict[str, Any]] = None


# ──────────────────────────────────────────────────────────────
# Helpers (extracted from original app.py, unchanged logic)
# ──────────────────────────────────────────────────────────────

def create_settings_from_ui(
    crime_model: str,
    planning_model: str,
    narrative_model: str,
    compliance_model: str,
    typology_model: str,
    temperature: float = 0.7,
    top_p: float = 0.9,
    top_k: int = 50,
) -> Settings:
    """Create Settings from UI inputs.

    Tokens are loaded exclusively from environment variables
    via Settings.from_env() — never accepted from the client.
    """
    def _agent(model_name: str) -> AgentConfig:
        return AgentConfig(
            model=MODEL_MAP.get(model_name, LLMModel.LLAMA_3_1_8B),
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
        )

    # Start from env-based settings (tokens come from .env / round-robin pool)
    settings = Settings.from_env()

    # Override agent configs from UI choices
    settings.crime_detection_agent = _agent(crime_model)
    settings.planning_agent = _agent(planning_model)
    settings.narrative_agent = _agent(narrative_model)
    settings.compliance_agent = _agent(compliance_model)
    settings.transaction_fraud_agent = _agent(typology_model)
    settings.volume_velocity_agent = _agent(typology_model)
    settings.country_risk_agent = _agent(typology_model)
    settings.textual_content_agent = _agent(typology_model)
    settings.geographic_anomaly_agent = _agent(typology_model)
    settings.account_health_agent = _agent(typology_model)
    settings.dispute_pattern_agent = _agent(typology_model)
    settings.feedback_agent = _agent(narrative_model)
    settings.external_intelligence_agent = _agent(planning_model)

    return settings


def format_step_result(step: WorkflowStepResult) -> Dict[str, Any]:
    """Format a step result for display."""
    return {
        "Step": step.step_name,
        "Agent": step.agent_name,
        "Status": step.status,
        "Time": f"{step.execution_time:.2f}s",
        "Error": step.error or "None",
    }


def _apply_feedback_to_case_data(case_data: CaseData, human_feedback: list) -> CaseData:
    """
    Apply eligible feedback corrections (name, amount, account-id changes)
    to a deep copy of case_data so the graph reflects the feedback.
    Only text-substitution style feedback is applied.
    """
    import copy, re

    cd = copy.deepcopy(case_data)
    if not human_feedback:
        return cd

    for fb in human_feedback:
        original = (fb.get("original_text") or "").strip()
        suggested = (fb.get("suggested_text") or "").strip()
        if not original or not suggested:
            continue

        # ── Try amount change (e.g. "$15,000.00" → "$12,000.00") ──
        def _parse_amount(s: str):
            m = re.search(r"\$?([\d,]+(?:\.\d+)?)", s)
            return float(m.group(1).replace(",", "")) if m else None

        orig_amt = _parse_amount(original)
        new_amt = _parse_amount(suggested)
        if orig_amt is not None and new_amt is not None and orig_amt != new_amt:
            for txn in (cd.transactions or []):
                if abs(txn.amount - orig_amt) < 0.01:
                    txn.amount = new_amt
            continue  # amount feedback handled

        # ── Try name / text substitution on subjects ──
        for subj in (cd.subjects or []):
            if original in (subj.name or ""):
                subj.name = subj.name.replace(original, suggested)
            if original in (subj.address or ""):
                subj.address = subj.address.replace(original, suggested)
            if original in (subj.occupation or ""):
                subj.occupation = subj.occupation.replace(original, suggested)

        # ── Try on accounts ──
        for acct in (cd.accounts or []):
            if original == acct.account_id:
                acct.account_id = suggested
            if original in (acct.owner_id or ""):
                acct.owner_id = acct.owner_id.replace(original, suggested)

        # ── Try on transactions ──
        for txn in (cd.transactions or []):
            if original in (txn.sender_name or ""):
                txn.sender_name = txn.sender_name.replace(original, suggested)
            if original in (txn.receiver_name or ""):
                txn.receiver_name = txn.receiver_name.replace(original, suggested)
            if original == (txn.sender_account or ""):
                txn.sender_account = suggested
            if original == (txn.receiver_account or ""):
                txn.receiver_account = suggested
            if original in (txn.description or ""):
                txn.description = txn.description.replace(original, suggested)

    return cd


def _build_graph_data(case_data: CaseData) -> str:
    """
    Build a JSON graph representation from case data.
    Nodes = accounts + transactions.  Edges = money flow.
    """
    nodes = []
    edges = []
    account_ids_seen = set()

    # ── Account nodes ──
    for acct in (case_data.accounts or []):
        account_ids_seen.add(acct.account_id)
        nodes.append({
            "id": f"acct_{acct.account_id}",
            "type": "account",
            "label": acct.account_id,
            "details": {
                "account_type": acct.account_type,
                "owner_id": acct.owner_id,
                "status": acct.status,
                "balance": acct.balance,
                "risk_score": acct.risk_score,
                "risk_flags": acct.risk_flags,
                "linked_accounts": acct.linked_accounts,
            },
        })

    # ── Transaction nodes + edges ──
    for txn in (case_data.transactions or []):
        txn_node_id = f"txn_{txn.transaction_id}"
        nodes.append({
            "id": txn_node_id,
            "type": "transaction",
            "label": f"${txn.amount:,.2f}",
            "details": {
                "transaction_id": txn.transaction_id,
                "date": str(txn.date),
                "amount": txn.amount,
                "currency": txn.currency,
                "transaction_type": txn.transaction_type.value if hasattr(txn.transaction_type, 'value') else str(txn.transaction_type),
                "sender_account": txn.sender_account,
                "receiver_account": txn.receiver_account,
                "sender_name": txn.sender_name,
                "receiver_name": txn.receiver_name,
                "location": txn.location,
                "country": txn.country,
                "description": txn.description,
                "status": txn.status,
                "risk_flags": txn.risk_flags,
            },
        })

        # Ensure sender/receiver account nodes exist even if not in accounts list
        sender = txn.sender_account or txn.sender_name
        receiver = txn.receiver_account or txn.receiver_name
        for entity, prefix in [(sender, "acct_"), (receiver, "acct_")]:
            if entity and entity not in account_ids_seen:
                account_ids_seen.add(entity)
                nodes.append({
                    "id": f"{prefix}{entity}",
                    "type": "account",
                    "label": entity,
                    "details": {"account_type": "unknown", "owner_id": "", "status": "unknown"},
                })

        if sender:
            edges.append({"source": f"acct_{sender}", "target": txn_node_id})
        if receiver:
            edges.append({"source": txn_node_id, "target": f"acct_{receiver}"})

    # ── Subject nodes ──
    for subj in (case_data.subjects or []):
        nodes.append({
            "id": f"subj_{subj.customer_id}",
            "type": "subject",
            "label": subj.name,
            "details": {
                "customer_id": subj.customer_id,
                "address": subj.address,
                "occupation": subj.occupation,
                "risk_rating": subj.risk_rating.value if hasattr(subj.risk_rating, 'value') else str(subj.risk_rating),
                "pep_status": subj.pep_status,
                "sanctions_hit": subj.sanctions_hit,
                "accounts": subj.accounts,
            },
        })
        # Link subjects to their accounts
        for acct_id in (subj.accounts or []):
            target = f"acct_{acct_id}"
            edges.append({"source": f"subj_{subj.customer_id}", "target": target})

    return json.dumps({"nodes": nodes, "edges": edges})


def _process_step_results(
    workflow: AxiomWorkflow,
    case_data: CaseData,
    human_feedback=None,
    is_feedback_run: bool = False,
    ingestion_info: dict = None,
) -> WorkflowResponse:
    """
    Run the workflow step-by-step and collect all outputs.
    Shared logic for both run_workflow and apply_feedback endpoints.
    """
    steps_output = []
    crime_debug = ""
    typology_debug = ""
    narrative_output = ""
    compliance_output = ""
    external_intel_output = ""
    privacy_output = ""
    llm_debug = ""
    fincen_filing_data = None
    prompt_logs: List[PromptLogEntry] = []

    try:
        for step_result in workflow.run_step_by_step(case_data, human_feedback=human_feedback):
            if isinstance(step_result, str):
                continue

            if isinstance(step_result, dict):
                step_key = step_result.get("step", "")
                if step_key == "privacy_guard":
                    entities_found = step_result.get('entities_found', 0)
                    class_1 = step_result.get('class_1_entities', 0)
                    class_2 = step_result.get('class_2_entities', 0)
                    privacy_output = (
                        f"### Privacy Guard Report\n"
                        f"**Status:** {'PII Detected & Anonymized' if entities_found > 0 else 'No PII Detected'}\n"
                        f"**Total Entities Found:** {entities_found}\n"
                        f"- Class-1 (Critical — SSN, Account, DOB, CC): **{class_1}**\n"
                        f"- Class-2 (Sensitive — Name, Phone, Email, IP, Address): **{class_2}**\n\n"
                    )
                elif step_key == "analytical_tools":
                    external_intel_output += (
                        f"\n---\n### Analytical Tools\n"
                        f"- **Risk Indicators Extracted:** {step_result.get('risk_indicators', 0)}\n"
                        f"- **Account Clusters Detected:** {step_result.get('account_clusters', 0)}\n"
                    )
                continue

            if isinstance(step_result, WorkflowStepResult):
                workflow_steps.append(step_result)
                steps_output.append(format_step_result(step_result))

                if step_result.agent_name == "crime_detection":
                    crime_debug = (
                        f"### Crime Detection Results\n"
                        f"**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s\n\n"
                        f"```json\n{json.dumps(step_result.result, indent=2, default=str) if step_result.result else 'No result'}\n```\n"
                    )

                elif step_result.agent_name == "external_intelligence":
                    result_data = (
                        step_result.result if isinstance(step_result.result, dict)
                        else step_result.result.model_dump() if hasattr(step_result.result, 'model_dump')
                        else str(step_result.result)
                    )
                    external_intel_output = (
                        f"### External Intelligence Report\n"
                        f"**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s\n\n"
                        f"```json\n{json.dumps(result_data, indent=2, default=str) if step_result.result else 'No results'}\n```\n"
                    ) + external_intel_output

                elif step_result.agent_name in [
                    "transaction_fraud", "volume_velocity", "country_risk",
                    "textual_content", "geographic_anomaly", "account_health", "dispute_pattern"
                ]:
                    result_data = (
                        step_result.result.model_dump() if hasattr(step_result.result, 'model_dump')
                        else step_result.result
                    )
                    typology_debug += (
                        f"### {step_result.step_name}\n"
                        f"**Status:** {step_result.status} | **Time:** {step_result.execution_time:.2f}s\n\n"
                        f"```json\n{json.dumps(result_data, indent=2, default=str) if step_result.result else 'No result'}\n```\n---\n"
                    )

                elif step_result.agent_name == "narrative":
                    if step_result.result:
                        narrative_output = (
                            step_result.result.full_narrative
                            if hasattr(step_result.result, "full_narrative")
                            else str(step_result.result)
                        )
                        # Extract FinCEN SAR structured filing data
                        if hasattr(step_result.result, "fincen_filing"):
                            fincen_filing_data = step_result.result.fincen_filing
                    else:
                        narrative_output = f"Error: {step_result.error}"

                elif step_result.agent_name == "compliance":
                    if step_result.result:
                        result = step_result.result
                        compliance_output = (
                            f"### Compliance Validation Results\n\n"
                            f"**Overall Score:** {result.overall_score:.2%}\n"
                            f"**Passed:** {'Yes' if result.passed else 'No'}\n\n"
                            f"#### Scores:\n"
                            f"- Semantic Coherence: {result.semantic_coherence_score:.2%}\n"
                            f"- Regulatory Alignment: {result.regulatory_alignment_score:.2%}\n"
                            f"- Completeness: {result.completeness_score:.2%}\n\n"
                            f"#### Issues:\n"
                            f"{chr(10).join('- ' + issue for issue in result.issues) if result.issues else 'None'}\n\n"
                            f"#### Suggestions:\n"
                            f"{chr(10).join('- ' + s for s in result.suggestions) if result.suggestions else 'None'}\n\n"
                            f"#### Detailed Checks:\n"
                        )
                        for check in result.checks:
                            compliance_output += f"- **{check.check_name}**: {'PASS' if check.passed else 'FAIL'} ({check.score:.2%}) - {check.details}\n"
                    else:
                        compliance_output = f"Error: {step_result.error}"

                elif step_result.agent_name == "feedback":
                    compliance_output += f"\n---\n### Refinement: {step_result.step_name}\n**Status:** {step_result.status}\n"

                # Accumulate LLM calls for debugging
                if hasattr(step_result, 'llm_calls') and step_result.llm_calls:
                    for llm_call in step_result.llm_calls:
                        system_prompt_text = llm_call.get('system_prompt', '')
                        prompt_text = llm_call.get('prompt', 'No prompt')
                        response_text = llm_call.get('response', 'No response')

                        # Full prompt view (untruncated)
                        full_prompt_display = ""
                        if system_prompt_text:
                            full_prompt_display += f"**[SYSTEM PROMPT]**\n```\n{system_prompt_text}\n```\n\n"
                        full_prompt_display += f"**[USER PROMPT]**\n```\n{prompt_text}\n```"

                        llm_debug += (
                            f"\n---\n### {step_result.step_name} - {llm_call.get('step_type', 'unknown').title()}\n"
                            f"**Agent:** {llm_call.get('agent', 'unknown')} | "
                            f"**Model:** {llm_call.get('model', 'unknown')} | "
                            f"**Time:** {llm_call.get('execution_time', 0):.2f}s\n\n"
                            f"{full_prompt_display}\n\n"
                            f"**[LLM RESPONSE]**\n```\n{response_text}\n```\n"
                        )

                        # Structured prompt log for the debug panel
                        prompt_logs.append(PromptLogEntry(
                            agent=llm_call.get('agent', 'unknown'),
                            step_type=llm_call.get('step_type', 'unknown'),
                            model=llm_call.get('model', 'unknown'),
                            system_prompt=system_prompt_text,
                            user_prompt=prompt_text,
                            response=response_text,
                            execution_time=llm_call.get('execution_time', 0),
                            error=llm_call.get('error'),
                        ))

        # Append entity mapping table from privacy guard
        if hasattr(workflow, 'privacy_guard') and workflow.privacy_guard._detected_entities:
            entities = workflow.privacy_guard._detected_entities
            privacy_output += (
                "#### Entity Mapping (Before → After)\n\n"
                "| # | Type | Original Value | Masked Value |\n"
                "|---|------|---------------|-------------|\n"
            )
            for idx, ent in enumerate(entities, 1):
                privacy_output += f"| {idx} | `{ent.entity_type}` | `{ent.original_value}` | `{ent.masked_value}` |\n"
            privacy_output += "\n_All PII above was masked before sending to LLMs and restored in the final narrative output._\n"

        # Build comprehensive ingestion summary from case_data
        if ingestion_info:
            enr = ingestion_info.get("enrichments", {})
            lines = []

            # ── Case Overview ──
            lines.append(f"**Case ID:** {case_data.case_id}")
            lines.append(f"**Alert Date:** {case_data.alert_date.strftime('%B %d, %Y') if case_data.alert_date else 'N/A'}")
            lines.append(f"**Alert Source:** {case_data.alert_source}")
            lines.append(f"**Alert Reason:** {case_data.alert_reason}")
            lines.append(f"**Priority:** {case_data.priority.value.upper()}")
            lines.append("")

            # ── Subject Profiles ──
            if case_data.subjects:
                lines.append(f"**Subjects ({len(case_data.subjects)}):**")
                for s in case_data.subjects:
                    flags = []
                    if s.pep_status:
                        flags.append("PEP")
                    if s.sanctions_hit:
                        flags.append("Sanctions Hit")
                    if s.adverse_media:
                        flags.append("Adverse Media")
                    flag_str = f" [{', '.join(flags)}]" if flags else ""
                    dob_str = f", DOB: {s.date_of_birth.strftime('%m/%d/%Y')}" if s.date_of_birth else ""
                    occ_str = f", Occupation: {s.occupation}" if s.occupation else ""
                    loc_parts = [p for p in [s.city, s.state, s.country] if p]
                    loc_str = f", Location: {', '.join(loc_parts)}" if loc_parts else ""
                    risk_str = f", Risk: {s.risk_rating.value.upper()}" if s.risk_rating else ""
                    lines.append(f"  • **{s.name}** (ID: {s.customer_id}{dob_str}{occ_str}{loc_str}{risk_str}){flag_str}")
                lines.append("")

            # ── Account Summary ──
            if case_data.accounts:
                lines.append(f"**Accounts ({len(case_data.accounts)}):**")
                for a in case_data.accounts:
                    bal_str = f", Balance: ${a.balance:,.2f}" if a.balance is not None else ""
                    risk_str = ""
                    if a.risk_flags:
                        risk_str = f" — Flags: {', '.join(a.risk_flags)}"
                    lines.append(f"  • {a.account_id} ({a.account_type}, Status: {a.status}{bal_str}){risk_str}")
                lines.append("")

            # ── Transaction Breakdown ──
            txns = case_data.transactions or []
            if txns:
                lines.append(f"**Transactions ({len(txns)}):**")

                # By type
                type_counts = {}
                type_amounts = {}
                for t in txns:
                    ttype = t.transaction_type.value
                    type_counts[ttype] = type_counts.get(ttype, 0) + 1
                    type_amounts[ttype] = type_amounts.get(ttype, 0) + t.amount
                for ttype in sorted(type_counts, key=lambda k: type_amounts[k], reverse=True):
                    lines.append(f"  • {ttype.replace('_', ' ').title()}: {type_counts[ttype]} txns, ${type_amounts[ttype]:,.2f}")

                # Countries involved
                countries = set()
                for t in txns:
                    if t.country:
                        countries.add(t.country)
                if countries:
                    lines.append(f"  • Countries: {', '.join(sorted(countries))}")

                # Largest transactions
                sorted_txns = sorted(txns, key=lambda t: t.amount, reverse=True)
                top_n = min(3, len(sorted_txns))
                lines.append(f"  • Largest {top_n}: " + ", ".join(
                    f"${t.amount:,.2f} ({t.transaction_type.value}, {t.date.strftime('%Y-%m-%d')})"
                    for t in sorted_txns[:top_n]
                ))

                # Risk-flagged transactions
                flagged = [t for t in txns if t.risk_flags]
                if flagged:
                    lines.append(f"  • {len(flagged)} transaction(s) with risk flags:")
                    for t in flagged[:5]:
                        lines.append(f"    – {t.transaction_id}: ${t.amount:,.2f} — {', '.join(t.risk_flags)}")
                    if len(flagged) > 5:
                        lines.append(f"    – ... and {len(flagged) - 5} more")

                lines.append("")

            # ── Communications ──
            if case_data.communications:
                lines.append(f"**Communications ({len(case_data.communications)}):**")
                comm_types = {}
                for c in case_data.communications:
                    comm_types[c.type] = comm_types.get(c.type, 0) + 1
                for ct, count in comm_types.items():
                    lines.append(f"  • {ct.title()}: {count}")
                lines.append("")

            # ── Enrichments Applied ──
            lines.append("**Enrichments (computed by ingestion layer):**")
            if enr.get("total_amount") is not None:
                lines.append(f"  • Total Amount: ${enr['total_amount']:,.2f}")
            if enr.get("date_range_start") and enr.get("date_range_end"):
                lines.append(f"  • Date Range: {enr['date_range_start']} → {enr['date_range_end']}")
            if enr.get("initial_risk_score") is not None:
                score = enr["initial_risk_score"]
                risk_label = "CRITICAL" if score >= 0.8 else "HIGH" if score >= 0.6 else "MEDIUM" if score >= 0.4 else "LOW"
                lines.append(f"  • Initial Risk Score: {score:.0%} ({risk_label})")
            lines.append("")

            # ── Warnings ──
            warnings = ingestion_info.get("warnings", [])
            if warnings:
                lines.append("**Ingestion Warnings:**")
                for w in warnings:
                    lines.append(f"  • {w}")
                lines.append("")

            ingestion_info["summary"] = "\n".join(lines)

        # Build final steps table
        header = "### Feedback Re-run Complete\n\n" if is_feedback_run else ""
        steps_table = header + "| Step | Agent | Status | Time |\n|------|-------|--------|------|\n"
        for s in steps_output:
            status_label = "DONE" if s["Status"] == "completed" else "FAIL" if s["Status"] == "failed" else "..."
            steps_table += f"| {s['Step']} | {s['Agent']} | {status_label} {s['Status']} | {s['Time']} |\n"

        raw_data = {"steps": steps_output}
        if is_feedback_run and human_feedback:
            raw_data["feedback_applied"] = human_feedback

        return WorkflowResponse(
            steps_table=steps_table,
            crime_debug=crime_debug,
            typology_debug=typology_debug or "No typology analysis performed.",
            narrative_output=narrative_output or "No narrative generated.",
            compliance_output=compliance_output or "Pending...",
            external_intel_output=external_intel_output or "Not enabled or no results.",
            privacy_output=privacy_output or "Not enabled.",
            llm_debug=llm_debug or "No LLM calls recorded.",
            raw_output=json.dumps(raw_data, indent=2),
            graph_data=_build_graph_data(
                _apply_feedback_to_case_data(case_data, human_feedback) if human_feedback else case_data
            ),
            fincen_filing_data=fincen_filing_data,
            ingestion_info=ingestion_info,
            prompt_logs=prompt_logs,
        )

    except Exception as e:
        return WorkflowResponse(
            steps_table=f"Workflow error: {e}",
            crime_debug=crime_debug,
            typology_debug=typology_debug,
            narrative_output=narrative_output,
            compliance_output=f"Error: {e}",
            external_intel_output=external_intel_output,
            privacy_output=privacy_output,
            llm_debug=llm_debug,
            raw_output=json.dumps({"error": str(e)}, indent=2),
            graph_data=_build_graph_data(
                _apply_feedback_to_case_data(case_data, human_feedback) if human_feedback else case_data
            ),
            fincen_filing_data=fincen_filing_data,
            ingestion_info=ingestion_info,
            prompt_logs=prompt_logs,
            error=str(e),
        )


# ──────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────

@router.get("/models")
def get_models():
    """Return the list of available model choices."""
    return {"models": MODEL_CHOICES}


@router.get("/token-pool/stats")
def get_token_pool_stats():
    """Return round-robin token pool health & usage statistics."""
    from core.token_rotator import get_hf_rotator, get_gemini_rotator

    hf = get_hf_rotator()
    gemini = get_gemini_rotator()
    return {
        "hf": {
            "pool_size": hf.pool_size if hf else 0,
            "tokens": hf.stats() if hf else [],
        },
        "gemini": {
            "pool_size": gemini.pool_size if gemini else 0,
            "tokens": gemini.stats() if gemini else [],
        },
    }


@router.get("/sample-cases")
def list_sample_cases():
    """Return the list of available sample case names."""
    return {"cases": list(SAMPLE_CASES.keys())}


@router.get("/sample-cases/{case_type}")
def get_sample_case_data(case_type: str):
    """Load a sample case and return as JSON."""
    if case_type not in SAMPLE_CASES:
        raise HTTPException(status_code=404, detail=f"Case type '{case_type}' not found")
    try:
        case = get_sample_case(case_type)
        return json.loads(json.dumps(case.model_dump(), default=str))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/workflow/run", response_model=WorkflowResponse)
def run_workflow(req: WorkflowRequest):
    """Run the complete workflow (non-streaming)."""
    global current_workflow, workflow_steps, last_case_data, last_settings_args
    workflow_steps = []

    ingestion = DataIngestionLayer()
    result = ingestion.ingest_json(req.case_json)
    if not result.success:
        raise HTTPException(status_code=400, detail=f"Ingestion errors: {'; '.join(result.errors)}")
    case_data = ingestion.enrich_case_data(result.case_data)

    # Capture ingestion metadata for frontend debug display
    ingestion_info = {
        "success": result.success,
        "raw_record_count": result.raw_record_count,
        "parsed_record_count": result.parsed_record_count,
        "warnings": result.warnings,
        "errors": result.errors,
        "enrichments": {
            "total_amount": case_data.total_amount,
            "date_range_start": str(case_data.date_range_start) if case_data.date_range_start else None,
            "date_range_end": str(case_data.date_range_end) if case_data.date_range_end else None,
            "initial_risk_score": case_data.initial_risk_score,
            "transaction_count": len(case_data.transactions) if case_data.transactions else 0,
            "subject_count": len(case_data.subjects) if case_data.subjects else 0,
            "account_count": len(case_data.accounts) if case_data.accounts else 0,
        },
    }

    settings = create_settings_from_ui(
        req.crime_model, req.planning_model, req.narrative_model,
        req.compliance_model, req.typology_model,
        temperature=req.temperature, top_p=req.top_p, top_k=req.top_k,
    )
    update_settings(settings)

    last_case_data = case_data
    last_settings_args = req.model_dump()

    current_workflow = AxiomWorkflow(
        settings=settings,
        enable_privacy_guard=req.enable_privacy_guard,
        enable_external_intelligence=req.enable_external_intelligence,
        enable_iterative_refinement=req.enable_iterative_refinement,
        max_refinement_iterations=int(req.max_iterations),
        quality_threshold=req.quality_threshold,
    )

    return _process_step_results(current_workflow, case_data, ingestion_info=ingestion_info)


# ──────────────────────────────────────────────────────────────
# WebSocket endpoint — real-time workflow progress
# ──────────────────────────────────────────────────────────────

@router.websocket("/ws/workflow/run")
async def ws_run_workflow(ws: WebSocket):
    """
    WebSocket endpoint that streams step-by-step progress while running the
    workflow.  The client sends a JSON payload identical to WorkflowRequest,
    and receives JSON messages:

        { "type": "progress", "message": "...", "step_index": N }
        { "type": "step",     "step": { Step, Agent, Status, Time }, "step_index": N }
        { "type": "result",   "data": <WorkflowResponse dict> }
        { "type": "error",    "detail": "..." }
    """
    await ws.accept()

    try:
        raw = await ws.receive_text()
        req = WorkflowRequest.model_validate_json(raw)
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await ws.send_json({"type": "error", "detail": f"Invalid payload: {exc}"})
        await ws.close()
        return

    global current_workflow, workflow_steps, last_case_data, last_settings_args

    # ── Ingest ──
    try:
        ingestion = DataIngestionLayer()
        result = ingestion.ingest_json(req.case_json)
        if not result.success:
            await ws.send_json({"type": "error", "detail": f"Ingestion errors: {'; '.join(result.errors)}"})
            await ws.close()
            return
        case_data = ingestion.enrich_case_data(result.case_data)
    except Exception as exc:
        await ws.send_json({"type": "error", "detail": str(exc)})
        await ws.close()
        return

    ingestion_info = {
        "success": result.success,
        "raw_record_count": result.raw_record_count,
        "parsed_record_count": result.parsed_record_count,
        "warnings": result.warnings,
        "errors": result.errors,
        "enrichments": {
            "total_amount": case_data.total_amount,
            "date_range_start": str(case_data.date_range_start) if case_data.date_range_start else None,
            "date_range_end": str(case_data.date_range_end) if case_data.date_range_end else None,
            "initial_risk_score": case_data.initial_risk_score,
            "transaction_count": len(case_data.transactions) if case_data.transactions else 0,
            "subject_count": len(case_data.subjects) if case_data.subjects else 0,
            "account_count": len(case_data.accounts) if case_data.accounts else 0,
        },
    }

    settings = create_settings_from_ui(
        req.crime_model, req.planning_model, req.narrative_model,
        req.compliance_model, req.typology_model,
        temperature=req.temperature, top_p=req.top_p, top_k=req.top_k,
    )
    update_settings(settings)

    last_case_data = case_data
    last_settings_args = req.model_dump()

    current_workflow = AxiomWorkflow(
        settings=settings,
        enable_privacy_guard=req.enable_privacy_guard,
        enable_external_intelligence=req.enable_external_intelligence,
        enable_iterative_refinement=req.enable_iterative_refinement,
        max_refinement_iterations=int(req.max_iterations),
        quality_threshold=req.quality_threshold,
    )

    workflow_steps = []

    # ── Stream step-by-step results via a producer thread ──
    # The workflow generator is synchronous (LLM calls block); we run it
    # in a background thread and relay items to the async WebSocket handler
    # through a thread-safe queue for true real-time streaming.
    step_queue: queue.Queue = queue.Queue()
    _SENTINEL = object()

    def _producer():
        """Run the synchronous generator and push items to the queue."""
        try:
            for item in current_workflow.run_step_by_step(case_data):
                step_queue.put(item)
            step_queue.put(_SENTINEL)
        except Exception as exc:
            step_queue.put(exc)
            step_queue.put(_SENTINEL)

    # Reset — we'll collect afresh via the queue
    workflow_steps = []
    producer_thread = threading.Thread(target=_producer, daemon=True)
    producer_thread.start()

    step_index = 0
    try:
        while True:
            # Poll the queue so the async loop stays responsive
            while step_queue.empty():
                await asyncio.sleep(0.1)

            item = step_queue.get_nowait()
            if item is _SENTINEL:
                break
            if isinstance(item, Exception):
                await ws.send_json({"type": "error", "detail": str(item)})
                break

            if isinstance(item, str):
                await ws.send_json({
                    "type": "progress",
                    "message": item,
                    "step_index": step_index,
                })
                step_index += 1
            elif isinstance(item, dict):
                await ws.send_json({
                    "type": "progress",
                    "message": json.dumps(item, default=str),
                    "step_index": step_index,
                })
                step_index += 1
            elif isinstance(item, WorkflowStepResult):
                workflow_steps.append(item)
                await ws.send_json({
                    "type": "step",
                    "step": format_step_result(item),
                    "step_index": step_index,
                })
                step_index += 1

        # ── Compute full response (reuses existing helper) ──
        final = _process_step_results(
            current_workflow, case_data, ingestion_info=ingestion_info,
        )
        await ws.send_json({
            "type": "result",
            "data": final.model_dump(),
        })
    except WebSocketDisconnect:
        return
    except Exception as exc:
        try:
            await ws.send_json({"type": "error", "detail": str(exc)})
        except Exception:
            pass
    finally:
        try:
            await ws.close()
        except Exception:
            pass


@router.post("/workflow/feedback", response_model=WorkflowResponse)
def apply_feedback(req: FeedbackRequest):
    """Apply human feedback by re-running the entire pipeline."""
    global current_workflow, workflow_steps, last_case_data

    if last_case_data is None:
        raise HTTPException(
            status_code=400,
            detail="No previous workflow run found. Please run the full workflow first.",
        )

    if not req.feedback_suggested and not req.feedback_original:
        raise HTTPException(
            status_code=400,
            detail="Please provide feedback text (original text or suggested change).",
        )

    workflow_steps = []

    human_feedback = [{
        "feedback_type": req.feedback_type or "general",
        "original_text": req.feedback_original or "",
        "suggested_text": req.feedback_suggested or "",
        "reason": req.feedback_reason or "",
    }]

    settings = create_settings_from_ui(
        req.crime_model, req.planning_model, req.narrative_model,
        req.compliance_model, req.typology_model,
        temperature=req.temperature, top_p=req.top_p, top_k=req.top_k,
    )
    update_settings(settings)

    current_workflow = AxiomWorkflow(
        settings=settings,
        enable_privacy_guard=req.enable_privacy_guard,
        enable_external_intelligence=req.enable_external_intelligence,
        enable_iterative_refinement=req.enable_iterative_refinement,
        max_refinement_iterations=int(req.max_iterations),
        quality_threshold=req.quality_threshold,
    )

    return _process_step_results(
        current_workflow, last_case_data,
        human_feedback=human_feedback, is_feedback_run=True,
    )


@router.post("/workflow/inline-feedback", response_model=WorkflowResponse)
def apply_inline_feedback(req: InlineFeedbackRequest):
    """Apply multiple inline comments from the SAR Narrative page."""
    global current_workflow, workflow_steps, last_case_data

    if last_case_data is None:
        raise HTTPException(
            status_code=400,
            detail="No previous workflow run found. Please run the full workflow first.",
        )

    if not req.comments:
        raise HTTPException(
            status_code=400,
            detail="No comments provided.",
        )

    workflow_steps = []

    # Convert inline comments to the human_feedback format the narrative agent expects
    human_feedback = []
    for item in req.comments:
        human_feedback.append({
            "feedback_type": item.feedback_type,
            "original_text": item.selected_text,
            "suggested_text": item.comment,
            "reason": f"Inline comment on: \"{item.selected_text[:80]}...\""
                      if len(item.selected_text) > 80
                      else f"Inline comment on: \"{item.selected_text}\"",
        })

    settings = create_settings_from_ui(
        req.crime_model, req.planning_model, req.narrative_model,
        req.compliance_model, req.typology_model,
        temperature=req.temperature, top_p=req.top_p, top_k=req.top_k,
    )
    update_settings(settings)

    current_workflow = AxiomWorkflow(
        settings=settings,
        enable_privacy_guard=req.enable_privacy_guard,
        enable_external_intelligence=req.enable_external_intelligence,
        enable_iterative_refinement=req.enable_iterative_refinement,
        max_refinement_iterations=int(req.max_iterations),
        quality_threshold=req.quality_threshold,
    )

    return _process_step_results(
        current_workflow, last_case_data,
        human_feedback=human_feedback, is_feedback_run=True,
    )


# ──────────────────────────────────────────────────────────────
# FinCEN SAR Validation Endpoints
# ──────────────────────────────────────────────────────────────

@router.post("/sar/validate", response_model=SARValidationResponse)
async def validate_sar_filing(req: SARValidationRequest):
    """
    Validate a FinCEN SAR filing against regulatory requirements.

    Uses the MCP SAR validation tool to check required fields, formatting,
    prohibited words, filing thresholds, and cross-references between Parts I-V.
    """
    from mcp_server.tools.sar_validation import SARValidationTool

    tool = SARValidationTool()
    result = await tool.execute(
        filing_data=req.filing_data,
        institution_type=req.institution_type,
        detection_date=req.detection_date,
    )

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error or "Validation failed")

    data = result.data or {}
    return SARValidationResponse(
        is_valid=data.get("is_valid", False),
        compliance_score=data.get("compliance_score", 0.0),
        errors=data.get("errors", []),
        warnings=data.get("warnings", []),
        info=data.get("info", []),
        summary=data.get("summary", {}),
    )


@router.post("/sar/validate-last-run", response_model=SARValidationResponse)
async def validate_last_run():
    """
    Validate the FinCEN SAR filing data from the most recent workflow run.
    Requires a prior workflow run that produced fincen_filing_data.
    """
    if last_case_data is None:
        raise HTTPException(
            status_code=400,
            detail="No previous workflow run found. Please run the full workflow first.",
        )

    from mcp_server.tools.sar_validation import SARValidationTool

    filing_data = None
    for step in reversed(workflow_steps):
        if hasattr(step, 'agent_name') and step.agent_name == "narrative":
            if hasattr(step.result, 'fincen_filing') and step.result.fincen_filing:
                filing_data = step.result.fincen_filing
                break

    if not filing_data:
        raise HTTPException(
            status_code=400,
            detail="No FinCEN SAR filing data found from the last run. "
                   "The narrative agent may not have produced structured filing data.",
        )

    tool = SARValidationTool()
    result = await tool.execute(filing_data=filing_data)

    if not result.success:
        raise HTTPException(status_code=400, detail=result.error or "Validation failed")

    data = result.data or {}
    return SARValidationResponse(
        is_valid=data.get("is_valid", False),
        compliance_score=data.get("compliance_score", 0.0),
        errors=data.get("errors", []),
        warnings=data.get("warnings", []),
        info=data.get("info", []),
        summary=data.get("summary", {}),
    )
