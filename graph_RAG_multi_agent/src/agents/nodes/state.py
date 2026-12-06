"""State definition for LangGraph & Hybrid Orchestrator."""
from __future__ import annotations

from typing import Dict, Any, List, Optional, TypedDict


class PCBuildState(TypedDict, total=False):
    """Trạng thái chia sẻ xuyên suốt các node trong StateGraph LangGraph."""
    user_query: str
    budget_vnd: int

    # Workload profile & requirements
    workload_profile: Optional[Dict[str, Any]]

    # Candidate proposals across archetypes
    proposals: Dict[str, Any]

    # Critic audit report (CRITICAL / WARNING / NOTE)
    issue_report: Dict[str, Any]

    # Legacy fields
    critique_report: Dict[str, Any]
    refinement_count: int
    is_approved_by_critic: bool
    final_output: str

    # Hybrid Orchestrator fields
    intent: Optional[str]                        # troubleshoot, basic_compatibility, store_policy, greeting, component_inquiry, component_comparison, upgrade_consultation, deep_consultation
    diagnostic_result: Optional[Dict[str, Any]]
    compatibility_result: Optional[Dict[str, Any]]
    policy_result: Optional[Dict[str, Any]]
    greeting_result: Optional[str]
    inquiry_result: Optional[Dict[str, Any]]
    inquiry_results: Optional[List[Dict[str, Any]]]
    catalog_result: Optional[Dict[str, Any]]
    comparison_result: Optional[Dict[str, Any]]
    upgrade_result: Optional[Dict[str, Any]]
    laptop_result: Optional[Dict[str, Any]]
    desktop_result: Optional[Dict[str, Any]]
    out_of_scope_result: Optional[str]
    clarification_result: Optional[str]
    general_qa_result: Optional[str]
    crewai_report: Optional[str]
    session_id: Optional[str]
    user_id: Optional[str]
    owned_components: Optional[List[str]]
    user_memory: Optional[Dict[str, Any]]
    execution_route: Optional[str]
    metadata: Optional[Dict[str, Any]]

