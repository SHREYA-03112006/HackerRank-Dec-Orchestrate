"""Dataclass-based state definition for the LangGraph Marketing Agent."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class APICallBudgetExceeded(RuntimeError):
    """Raised before a Gemini request when the configured run budget is exhausted."""


@dataclass
class AgentState:
    case_id: str
    sample: bool = False
    # Node 1 & 2: Request & Evidence
    request: Dict[str, Any] = field(default_factory=dict)
    campaign_brief: str = ""
    bundle: Dict[str, Any] = field(default_factory=dict)
    # Node 3: Performance
    computed_metrics: List[Dict[str, Any]] = field(default_factory=list)
    evidence_refs: List[Dict[str, str]] = field(default_factory=list)
    # Node 4: Creative Analysis
    creative_analyses: List[Dict[str, Any]] = field(default_factory=list)
    # Node 5: Ad Comparison
    ab_comparisons: List[Dict[str, Any]] = field(default_factory=list)
    # Node 6: Budget Allocation
    allocations: List[Dict[str, Any]] = field(default_factory=list)
    unallocated_budget_usd: float = 0.0
    creative_recommendations: List[Dict[str, Any]] = field(default_factory=list)
    comparisons_output: List[Dict[str, Any]] = field(default_factory=list)
    rationale: str = ""
    # Node 7 & 8: Validation & Revision
    validation_errors: List[str] = field(default_factory=list)
    revision_count: int = 0
    max_revisions: int = 2
    # Node 9: Final Output Row
    final_row: Dict[str, Any] = field(default_factory=dict)
    # Token / Cost tracking
    token_usage: Dict[str, int] = field(default_factory=lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0})
    usage_records: List[Dict[str, Any]] = field(default_factory=list)
    trace_events: List[Dict[str, Any]] = field(default_factory=list)
