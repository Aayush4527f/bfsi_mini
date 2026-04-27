"""
Prompt Loader — loads and renders prompts from config/prompts.py.

Usage:
    from config.prompt_loader import get_prompt, render_prompt

    # Get raw template string
    raw = get_prompt("planning", "system_prompt")

    # Render with variables filled in
    text = render_prompt("crime_detection", "reason_prompt",
        case_id="C-001",
        alert_reason="Unusual activity",
        total_amount="$50,000.00",
    )
"""

from string import Template
from typing import Dict

from config.prompts import PROMPTS


def get_prompt(agent_name: str, prompt_key: str) -> str:
    """
    Get a raw prompt template string.

    Args:
        agent_name: Name of the agent (e.g. "planning", "crime_detection")
        prompt_key: Key within that agent (e.g. "system_prompt", "reason_prompt")

    Returns:
        The raw template string with ${variable} placeholders still in it.

    Raises:
        KeyError: If agent_name or prompt_key is not found.
    """
    return PROMPTS[agent_name][prompt_key]


def render_prompt(agent_name: str, prompt_key: str, args: dict = None, **extra) -> str:
    """
    Load a prompt template and fill in the ${variable} placeholders.

    Uses safe_substitute so missing variables are left as-is (no crash).

    Args:
        agent_name: Name of the agent (e.g. "planning", "crime_detection")
        prompt_key: Key within that agent (e.g. "system_prompt", "reason_prompt")
        args:       Dict of variable values to substitute. Example:
                        {"case_id": "C-001", "total_amount": "$10,000"}
        **extra:    Additional key=value pairs merged into args.

    Returns:
        The rendered prompt string with variables filled in.
    """
    template_str = get_prompt(agent_name, prompt_key)
    all_vars = dict(args or {})
    all_vars.update(extra)
    return Template(template_str).safe_substitute(all_vars)


def list_agents() -> list:
    """Return a list of all agent names in the config."""
    return list(PROMPTS.keys())


def list_prompts(agent_name: str) -> list:
    """Return a list of all prompt keys for a given agent."""
    return list(PROMPTS[agent_name].keys())
