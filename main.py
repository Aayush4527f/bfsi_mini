"""
# Axiom — CLI Entry Point.

An agentic AI framework for generating FinCEN-compliant
Suspicious Activity Report (SAR) narratives.
"""

import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning, module="pandas")
warnings.filterwarnings("ignore", message=".*Pandas4Warning.*")
warnings.filterwarnings("ignore", message=".*future.no_silent_downcasting.*")
warnings.filterwarnings("ignore", message=".*copy keyword is deprecated.*")

import argparse
import json
import sys
from datetime import datetime

from config.settings import get_settings, update_settings, Settings
from data.sample_cases import SAMPLE_CASES, get_sample_case
from workflow import AxiomWorkflow


def run_case(case_type: str, verbose: bool = False) -> None:
    """Run the full workflow on a sample case."""
    settings = get_settings()
    
    if not settings.hf_token:
        print("[WARNING] No HF_TOKEN set. LLM calls will fail.")
        print("Set HF_TOKEN in .env or environment.\n")
    
    print(f"{'─' * 60}")
    print(f"  Axiom — SAR Narrative Generator")
    print(f"{'─' * 60}")
    print(f"  Case Type : {case_type}")
    print(f"  Timestamp : {datetime.now().isoformat()}")
    print(f"{'─' * 60}\n")
    
    case_data = get_sample_case(case_type)
    print(f"Case ID     : {case_data.case_id}")
    print(f"Alert Reason: {case_data.alert_reason}")
    print(f"Subjects    : {', '.join(s.name for s in case_data.subjects)}")
    print(f"Transactions: {len(case_data.transactions)}")
    print(f"Total Amount: ${case_data.total_amount:,.2f}" if case_data.total_amount else "")
    print()
    
    workflow = AxiomWorkflow(settings=settings)
    
    print("Running workflow step by step...\n")
    for step_output in workflow.run_step_by_step(case_data):
        if isinstance(step_output, str):
            print(f"  → {step_output}")
        elif isinstance(step_output, dict):
            print(f"  → {json.dumps(step_output, indent=2, default=str)}")
        else:
            status = getattr(step_output, "status", "unknown")
            name = getattr(step_output, "step_name", "step")
            t = getattr(step_output, "execution_time", 0)
            print(f"  ✓ {name}: {status} ({t:.1f}s)")
    
    print(f"\n{'─' * 60}")
    print("  Workflow complete!")
    print(f"{'─' * 60}")


def list_cases() -> None:
    """List available sample cases."""
    print("Available sample cases:")
    for name in SAMPLE_CASES:
        case = get_sample_case(name)
        print(f"  • {name:25s} — {case.alert_reason}")


def launch_ui() -> None:
    """Launch the Gradio web UI."""
    from app import create_app
    app = create_app()
    app.launch()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Axiom — Agentic SAR Narrative Generator"
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")
    
    # run
    run_parser = sub.add_parser("run", help="Run workflow on a sample case")
    run_parser.add_argument(
        "case_type",
        choices=list(SAMPLE_CASES.keys()),
        help="Which sample case to process",
    )
    run_parser.add_argument("-v", "--verbose", action="store_true")
    
    # list
    sub.add_parser("list", help="List available sample cases")
    
    # ui
    sub.add_parser("ui", help="Launch Gradio web interface")
    
    args = parser.parse_args()
    
    if args.command == "run":
        run_case(args.case_type, verbose=args.verbose)
    elif args.command == "list":
        list_cases()
    elif args.command == "ui":
        launch_ui()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
