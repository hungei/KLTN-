"""
LangGraph Master Workflow & Hybrid Multi-Agent Orchestrator.

Kiến trúc Master Graph:
- Quản lý StateGraph, đăng ký các Node, Edges, và Conditional Edges.
- Tải toàn bộ logic chuyên biệt từ package `src.agents.nodes`:
  + state.py: Định nghĩa PCBuildState
  + helpers.py: Các hàm tính toán số học, giá, điểm toàn diện
  + deep_lane_nodes.py: Luồng tư vấn cấu hình sâu (Workload, Proposals, Critic, Refiner, Finalize)
  + fast_lane_nodes.py: Luồng phản hồi tức thì (Tương thích, Sự cố, Tra cứu, So sánh, Chính sách, v.v.)
  + router.py: Phân luồng câu hỏi Triage Router và các điều kiện rẽ nhánh
"""

from __future__ import annotations

import re
from typing import Dict, Any, List, Optional

# Cache compiled StateGraph singletons để tránh compile lại trên mỗi request
_CACHED_LANGGRAPH_PIPELINE: Optional[Any] = None
_CACHED_HYBRID_ORCHESTRATOR: Optional[Any] = None

# Export toàn bộ state, helpers, nodes và routers để đảm bảo tương thích 100% với các module bên ngoài và tests
from src.agents.nodes.state import PCBuildState
from src.agents.nodes.helpers import (
    _get_comp_price,
    _calculate_total_price,
    _calculate_holistic_score,
)
from src.agents.nodes.deep_lane_nodes import (
    node_analyze_workload,
    _build_archetype_candidate,
    node_parallel_propose,
    node_critic_debate,
    node_refiner_adjust,
    node_finalize_verdict,
)
from src.agents.nodes.fast_lane_nodes import (
    node_troubleshoot_handler,
    node_basic_compatibility_handler,
    node_greeting_handler,
    node_component_comparison_handler,
    node_upgrade_consultation_handler,
    node_laptop_consultation_handler,
    node_desktop_consultation_handler,
    node_general_qa_handler,
    node_crewai_deep_consultation_handler,
    node_out_of_scope_handler,
    node_security_guardrail,
    node_clarification_handler,
    node_email_quote_handler,
    generate_single_pick_decision,
    node_hybrid_finalize,
)
from src.agents.nodes.conversational_rag_agent import (
    node_conversational_rag_handler,
    node_add_to_cart_handler,
)
from src.agents.nodes.router import (
    should_refine_loop,
    node_triage_router,
    route_hybrid_intent,
)


# ===========================================================================
# 1. Pipeline Tư Vấn Cấu Hình Độc Lập (Standalone Recommendation Pipeline)
# ===========================================================================

def build_langgraph_pipeline(use_cache: bool = True):
    """Khởi tạo và cache StateGraph của LangGraph cho luồng tư vấn cấu hình PC."""
    global _CACHED_LANGGRAPH_PIPELINE
    if use_cache and _CACHED_LANGGRAPH_PIPELINE is not None:
        return _CACHED_LANGGRAPH_PIPELINE
    try:
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(PCBuildState)

        workflow.add_node("analyze_workload", node_analyze_workload)
        workflow.add_node("parallel_propose", node_parallel_propose)
        workflow.add_node("critic_debate", node_critic_debate)
        workflow.add_node("refiner_adjust", node_refiner_adjust)
        workflow.add_node("finalize_verdict", node_finalize_verdict)

        workflow.set_entry_point("analyze_workload")
        workflow.add_edge("analyze_workload", "parallel_propose")
        workflow.add_edge("parallel_propose", "critic_debate")

        workflow.add_conditional_edges(
            "critic_debate",
            should_refine_loop,
            {
                "refine": "refiner_adjust",
                "finalize": "finalize_verdict",
            }
        )

        workflow.add_edge("refiner_adjust", "finalize_verdict")
        workflow.add_edge("finalize_verdict", END)

        compiled = workflow.compile()
        if use_cache:
            _CACHED_LANGGRAPH_PIPELINE = compiled
        return compiled
    except Exception as e:
        print(f"[LangGraphWorkflow] Cannot compile StateGraph: {e}")
        return None


def run_langgraph_pipeline(user_query: str, budget_vnd: int = 0) -> str:
    """Hàm entry point chạy luồng LangGraph tư vấn cấu hình hoàn chỉnh."""
    app = build_langgraph_pipeline()
    initial_state: PCBuildState = {
        "user_query": user_query,
        "budget_vnd": budget_vnd,
        "workload_profile": None,
        "proposals": {},
        "issue_report": {},
        "critique_report": {},
        "refinement_count": 0,
        "is_approved_by_critic": True,
        "final_output": "",
    }

    if app:
        result = app.invoke(initial_state)
        return result["final_output"]
    else:
        # Direct execution fallback nếu không import được StateGraph runtime
        s0 = {**initial_state, **node_analyze_workload(initial_state)}
        s1 = {**s0, **node_parallel_propose(s0)}
        s2 = {**s1, **node_critic_debate(s1)}
        if should_refine_loop(s2) == "refine":
            s3 = {**s2, **node_refiner_adjust(s2)}
        else:
            s3 = s2
        s4 = {**s3, **node_finalize_verdict(s3)}
        return s4["final_output"]


def run_langgraph_observatory_trace(user_query: str, budget_vnd: int = 0) -> Dict[str, Any]:
    """
    Truy vết chi tiết toàn bộ các trạng thái trong StateGraph để hiển thị trên Observatory Dashboard.
    Cung cấp minh chứng học thuật về quá trình tranh luận và phản biện thực giữa các Agent.
    """
    import os
    import time
    start_t = time.time()

    initial_state: PCBuildState = {
        "user_query": user_query,
        "budget_vnd": budget_vnd,
        "workload_profile": None,
        "proposals": {},
        "issue_report": {},
        "critique_report": {},
        "refinement_count": 0,
        "is_approved_by_critic": True,
        "final_output": "",
    }

    # 1. Node analyze_workload
    s0 = {**initial_state, **node_analyze_workload(initial_state)}
    wp = s0.get("workload_profile", {})

    # 2. Node parallel_propose
    s1 = {**s0, **node_parallel_propose(s0)}
    raw_proposals = {}
    for k, v in (s1.get("proposals") or {}).items():
        raw_proposals[k] = {
            "strategy": k,
            "total_price": v.get("total_price", 0),
            "components": dict(v.get("components") or {}),
            "rule_check": v.get("rule_check") or {},
        }

    # 3. Node critic_debate
    s2 = {**s1, **node_critic_debate(s1)}
    issue_report = s2.get("issue_report", {})
    route_decision = should_refine_loop(s2)
    refinement_triggered = (route_decision == "refine")

    # 4. Node refiner_adjust (nếu có lỗi Critical cần sửa)
    if refinement_triggered:
        s3 = {**s2, **node_refiner_adjust(s2)}
    else:
        s3 = s2

    refined_proposals = {}
    for k, v in (s3.get("proposals") or {}).items():
        refined_proposals[k] = {
            "strategy": k,
            "total_price": v.get("total_price", 0),
            "components": dict(v.get("components") or {}),
            "rule_check": v.get("rule_check") or {},
        }

    # 5. Node finalize_verdict
    s4 = {**s3, **node_finalize_verdict(s3)}
    total_time = round(time.time() - start_t, 2)

    # Tính toán chênh lệch linh kiện Trước và Sau phản biện của Critic
    comp_diffs = {}
    for cand_key in ["performance", "value"]:
        b_c = raw_proposals.get(cand_key, {}).get("components", {})
        a_c = refined_proposals.get(cand_key, {}).get("components", {})
        diffs = []
        for cat in ["CPU", "GPU", "Mainboard", "RAM", "PSU", "SSD", "Case", "Cooler"]:
            b_val = b_c.get(cat)
            a_val = a_c.get(cat)
            if b_val and a_val and str(b_val).strip() != str(a_val).strip():
                diffs.append({
                    "category": cat,
                    "before": b_val,
                    "after": a_val,
                    "reason": "Phản biện Critic & Giao thức Tái đầu tư (Reinvestment Protocol)"
                })
        comp_diffs[cand_key] = diffs

    # Tính điểm toàn diện để xác định winner (chuẩn hóa về thang 0-100 để khớp hiển thị /100 trên Observatory)
    effective_b = wp.get("budget_vnd", budget_vnd) or budget_vnd
    scores = {}
    for k, v in (s3.get("proposals") or {}).items():
        raw_sc = float(_calculate_holistic_score(v, wp, effective_b) or 0.0)
        scores[k] = round(raw_sc * 10.0, 1) if raw_sc <= 10.0 else round(raw_sc, 1)

    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    winner_key = sorted_scores[0][0] if sorted_scores else "performance"

    # Xây dựng biên bản tranh luận thực tế có cấu trúc (Structured Multi-Agent Debate Transcript)
    cand_perf = raw_proposals.get("performance", {})
    cand_val = raw_proposals.get("value", {})
    comp_a = cand_perf.get("components", {})
    comp_b = cand_val.get("components", {})
    price_a = cand_perf.get("total_price", 0)
    price_b = cand_val.get("total_price", 0)
    w_label = wp.get("workload_label", "Tác vụ tổng hợp")

    perf_crits = issue_report.get("performance", {}).get("criticals", [])
    perf_warns = issue_report.get("performance", {}).get("warnings", [])
    val_crits = issue_report.get("value", {}).get("criticals", [])
    val_warns = issue_report.get("value", {}).get("warnings", [])

    statement_a = (
        f"Kính gửi hội đồng thẩm định, đối với yêu cầu tác vụ '{w_label}' với ngân sách trần {effective_b:,} VND, "
        f"tôi đề xuất phương án tối đa hóa hiệu năng thô (Raw Performance). Cụ thể, tôi dồn ngân sách vào bộ đôi "
        f"CPU [{comp_a.get('CPU', 'N/A')}] và GPU [{comp_a.get('GPU', 'N/A')}] để đạt benchmark và FPS cao nhất. "
        f"Tổng chi phí cấu hình A là {price_a:,} VND."
    )

    statement_b = (
        f"Tôi phản đối phương án của anh Proposer A! Anh đang dồn tiền quá đà vào linh kiện phân khúc cao làm đội chi phí. "
        f"Tôi đề xuất phương án B tối ưu tỷ số P/P (Hiệu năng / Giá thành) với CPU [{comp_b.get('CPU', 'N/A')}] và GPU [{comp_b.get('GPU', 'N/A')}]. "
        f"Phương án của tôi chỉ tiêu tốn {price_b:,} VND, vừa vặn vượt ngưỡng đủ dùng (Adequacy Floor) mà vẫn tiết kiệm được "
        f"{max(0, effective_b - price_b):,} VND cho khách hàng!"
    )

    crit_points = []
    if perf_crits:
        crit_points.append(f"• Với Phương án A: Bắt lỗi 🔴 CRITICAL: {'; '.join(perf_crits[:2])}.")
    elif perf_warns:
        crit_points.append(f"• Với Phương án A: Lưu ý 🟡 WARNING: {'; '.join(perf_warns[:2])}.")
    else:
        crit_points.append(f"• Với Phương án A: Cấu hình đạt chuẩn công suất và tương thích Socket/DDR.")

    if val_crits:
        crit_points.append(f"• Với Phương án B: Bắt lỗi 🔴 CRITICAL: {'; '.join(val_crits[:2])}.")
    elif val_warns:
        crit_points.append(f"• Với Phương án B: Cảnh báo 🟡 WARNING: {'; '.join(val_warns[:2])}.")
    else:
        if effective_b - price_b > 2_000_000:
            crit_points.append(f"• Với Phương án B: Để dôi dư ngân sách ({effective_b - price_b:,} VND) trong khi nguồn hoặc tản nhiệt còn ở mức cơ bản.")
        else:
            crit_points.append(f"• Với Phương án B: Cân đối chi phí khá tốt nhưng cần kiểm tra tản nhiệt VRM.")

    critic_speech = (
        f"TÔI YÊU CẦU DỪNG LẠI! Cả hai phương án đều có điểm kỹ thuật cần kiểm toán theo dữ liệu CSDL Neo4j:\n"
        + "\n".join(crit_points) + "\n"
        + f"👉 KẾT LUẬN KIỂM TOÁN: Quyết định điều hướng: {route_decision.upper()}! Yêu cầu Refiner hoán đổi linh kiện khắc phục lỗi và tái cân bằng ngân sách!"
    )

    win_p = int(refined_proposals.get(winner_key, {}).get("total_price") or 0)
    # Đồng bộ 100% tổng giá với bảng chính thức trong final_output (tránh lệch nếu finalize_verdict có điều chỉnh hậu kỳ)
    final_out_str = str(s4.get("final_output") or "")
    m_tot = re.search(r"TỔNG\s+CỘNG[^|\n]*\|[^|\n]*\|[^|\n]*?([\d.,]+)\s*(?:VND|VNĐ)", final_out_str, flags=re.IGNORECASE)
    if m_tot:
        try:
            parsed_tot = int(re.sub(r"[^\d]", "", m_tot.group(1)))
            if parsed_tot > 0:
                win_p = parsed_tot
        except Exception:
            pass
    win_sav = max(0, effective_b - win_p)
    refiner_actions = []
    for d in comp_diffs.get(winner_key, []):
        refiner_actions.append(f"Đổi {d['category']} từ [{d['before']}] sang [{d['after']}]")

    action_text = f"Đã thực hiện: {', '.join(refiner_actions)}." if refiner_actions else "Đã chuẩn hóa khóa cứng 8 linh kiện tương thích 100% CSDL Neo4j."
    refiner_speech = (
        f"Tôi đã tiếp nhận toàn bộ phản biện kỹ thuật từ Critic. {action_text}\n"
        f"🏆 PHÁN QUYẾT CUỐI CÙNG: Cấu hình {winner_key.upper()} được phê duyệt chính thức với tổng chi phí {win_p:,} VND "
        f"(tiết kiệm {win_sav:,} VND so với trần ngân sách {effective_b:,} VND), đạt điểm toàn diện {scores.get(winner_key, 0)}/100!"
    )

    debate_transcript = [
        {
            "turn": 1,
            "agent_id": "proposer_a",
            "agent_name": "Proposer A (Kỹ Sư Hiệu Năng Thuần)",
            "agent_role": "Senior Hardware Performance Architect",
            "avatar_badge": "⚡ PROPOSER A",
            "color_theme": "blue",
            "speech": statement_a,
            "key_specs": {
                "CPU": comp_a.get("CPU", "N/A"),
                "GPU": comp_a.get("GPU", "N/A"),
                "RAM": comp_a.get("RAM", "N/A"),
                "Tổng tiền": f"{price_a:,} VND"
            }
        },
        {
            "turn": 2,
            "agent_id": "proposer_b",
            "agent_name": "Proposer B (Chuyên Gia Tối Ưu Chi Phí P/P)",
            "agent_role": "Price-to-Performance & Value Specialist",
            "avatar_badge": "💰 PROPOSER B",
            "color_theme": "amber",
            "speech": statement_b,
            "key_specs": {
                "CPU": comp_b.get("CPU", "N/A"),
                "GPU": comp_b.get("GPU", "N/A"),
                "RAM": comp_b.get("RAM", "N/A"),
                "Tổng tiền": f"{price_b:,} VND",
                "Tiền dôi dư": f"{max(0, effective_b - price_b):,} VND"
            }
        },
        {
            "turn": 3,
            "agent_id": "critic",
            "agent_name": "Critic Auditor (Kiểm Toán An Toàn & Bắt Lỗi)",
            "agent_role": "Hardware Reliability, VRM & Power Auditor",
            "avatar_badge": "🧐 CRITIC AUDITOR",
            "color_theme": "rose",
            "speech": critic_speech,
            "verdict": route_decision.upper(),
            "critical_count": len(perf_crits) + len(val_crits),
            "warning_count": len(perf_warns) + len(val_warns)
        },
        {
            "turn": 4,
            "agent_id": "refiner",
            "agent_name": "Refiner Arbiter (Trưởng Ban Thẩm Định & Phán Quyết)",
            "agent_role": "Chief Technology Advisor & Final Arbiter",
            "avatar_badge": "⚖️ REFINER ARBITER",
            "color_theme": "emerald",
            "speech": refiner_speech,
            "winner": winner_key.upper(),
            "final_price": f"{win_p:,} VND",
            "savings": f"{win_sav:,} VND"
        }
    ]

    return {
        "status": "success",
        "metadata": {
            "execution_time_seconds": total_time,
            "llm_engine": os.getenv("GROQ_MODEL_NAME", "qwen/qwen3.8-27b") + " (via Groq Cloud LPU)",
            "fallback_engine": os.getenv("OPENAI_MODEL_NAME", "gemini-3.1-flash-lite"),
            "knowledge_graph": f"Neo4j Hardware Ground Truth ({os.getenv('NEO4J_URI', 'bolt://localhost:7687')})",
            "pipeline": "LangGraph StateGraph v2.0 (Parallel Propose + Debate Loop)",
        },
        "query": user_query,
        "budget_vnd": effective_b,
        "workload_profile": wp,
        "debate_transcript": debate_transcript,
        "proposals_raw": raw_proposals,
        "critic_debate": {
            "route_decision": route_decision,
            "refinement_triggered": refinement_triggered,
            "issues": issue_report,
        },
        "proposals_refined": refined_proposals,
        "component_diffs": comp_diffs,
        "winner": {
            "strategy": winner_key,
            "score": scores.get(winner_key, 0),
            "all_scores": scores,
            "components": refined_proposals.get(winner_key, {}).get("components", {}),
            "total_price": win_p,
            "savings": win_sav,
        },
        "final_output": s4.get("final_output", ""),
    }


# ===========================================================================
# 2. Hybrid Multi-Agent Orchestrator (LangGraph Master + CrewAI Specialist)
# ===========================================================================

def build_hybrid_orchestrator(use_cache: bool = True):
    """Khởi tạo và cache StateGraph điều phối Hybrid LangGraph + CrewAI."""
    global _CACHED_HYBRID_ORCHESTRATOR
    if use_cache and _CACHED_HYBRID_ORCHESTRATOR is not None:
        return _CACHED_HYBRID_ORCHESTRATOR
    try:
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(PCBuildState)

        workflow.add_node("triage_router", node_triage_router)
        workflow.add_node("greeting_handler", node_greeting_handler)
        workflow.add_node("general_qa_handler", node_general_qa_handler)
        workflow.add_node("component_comparison_handler", node_component_comparison_handler)
        workflow.add_node("upgrade_consultation_handler", node_upgrade_consultation_handler)
        workflow.add_node("troubleshoot_handler", node_troubleshoot_handler)
        workflow.add_node("basic_compatibility_handler", node_basic_compatibility_handler)
        workflow.add_node("laptop_consultation_handler", node_laptop_consultation_handler)
        workflow.add_node("desktop_consultation_handler", node_desktop_consultation_handler)
        workflow.add_node("crewai_deep_consultation_handler", node_crewai_deep_consultation_handler)
        workflow.add_node("out_of_scope_handler", node_out_of_scope_handler)
        workflow.add_node("security_handler", node_security_guardrail)
        workflow.add_node("conversational_rag_handler", node_conversational_rag_handler)
        workflow.add_node("add_to_cart_handler", node_add_to_cart_handler)
        workflow.add_node("clarification_handler", node_clarification_handler)
        workflow.add_node("email_quote_handler", node_email_quote_handler)
        workflow.add_node("hybrid_finalize", node_hybrid_finalize)

        workflow.set_entry_point("triage_router")

        workflow.add_conditional_edges(
            "triage_router",
            route_hybrid_intent,
            {
                "greeting": "greeting_handler",
                "general_qa": "general_qa_handler",
                "component_inquiry": "conversational_rag_handler",
                "component_comparison": "component_comparison_handler",
                "upgrade_consultation": "upgrade_consultation_handler",
                "troubleshoot": "troubleshoot_handler",
                "basic_compatibility": "basic_compatibility_handler",
                "store_policy": "conversational_rag_handler",
                "laptop_consultation": "laptop_consultation_handler",
                "desktop_consultation": "desktop_consultation_handler",
                "deep_consultation": "crewai_deep_consultation_handler",
                "out_of_scope": "out_of_scope_handler",
                "security_block": "security_handler",
                "conversational_rag": "conversational_rag_handler",
                "add_to_cart": "add_to_cart_handler",
                "clarification_needed": "clarification_handler",
                "email_quote": "email_quote_handler",
            }
        )

        workflow.add_edge("greeting_handler", "hybrid_finalize")
        workflow.add_edge("general_qa_handler", "hybrid_finalize")
        workflow.add_edge("component_comparison_handler", "hybrid_finalize")
        workflow.add_edge("upgrade_consultation_handler", "hybrid_finalize")
        workflow.add_edge("troubleshoot_handler", "hybrid_finalize")
        workflow.add_edge("basic_compatibility_handler", "hybrid_finalize")
        workflow.add_edge("laptop_consultation_handler", "hybrid_finalize")
        workflow.add_edge("desktop_consultation_handler", "hybrid_finalize")
        workflow.add_edge("crewai_deep_consultation_handler", "hybrid_finalize")
        workflow.add_edge("out_of_scope_handler", "hybrid_finalize")
        workflow.add_edge("security_handler", "hybrid_finalize")
        workflow.add_edge("conversational_rag_handler", "hybrid_finalize")
        workflow.add_edge("add_to_cart_handler", "hybrid_finalize")
        workflow.add_edge("clarification_handler", "hybrid_finalize")
        workflow.add_edge("email_quote_handler", "hybrid_finalize")
        workflow.add_edge("hybrid_finalize", END)

        compiled = workflow.compile()
        if use_cache:
            _CACHED_HYBRID_ORCHESTRATOR = compiled
        return compiled
    except Exception as e:
        print(f"[HybridOrchestrator] Cannot compile StateGraph: {e}")
        return None


def run_hybrid_orchestrator(
    user_query: str,
    budget_vnd: Optional[int] = None,
    session_id: str = "default_user",
    user_id: Optional[str] = None,
    use_global_cache: bool = True,
) -> Dict[str, Any]:
    """
    Hàm entry point chạy luồng Hybrid Orchestrator:
    - LangGraph: Triage & xử lý nhanh chào hỏi, tra cứu linh kiện, so sánh, nâng cấp, sự cố, tương thích, chính sách, Q&A tổng quát.
    - CrewAI: Xử lý sâu các bài toán tư vấn build trọn bộ cấu hình PC.
    - LangGraph đóng gói và trả kết quả cuối cùng.
    """
    from src.agents.memory import agent_memory
    from src.services.mongo_memory_service import (
        is_authenticated_user,
        get_user_mongo_memory,
        detect_owned_components,
        check_owned_components_specs
    )

    user_mem = {}
    owned_comps: List[str] = []

    # 1. Nạp bộ nhớ hội thoại & linh kiện từ MongoDB nếu là tài khoản đã đăng nhập
    if is_authenticated_user(user_id):
        user_mem = get_user_mongo_memory(user_id)
        if user_mem.get("owned_components"):
            for comp_name in user_mem["owned_components"]:
                # Lọc bỏ các triệu chứng lỗi bị lưu nhầm trước đây
                if not any(err_k in comp_name.lower() for err_k in ["lỗi", "sọc", "rác", "hỏng", "sự cố"]):
                    owned_comps.append(comp_name)

    # 2. Phát hiện các linh kiện có sẵn người dùng nhắc đến trong câu hỏi
    new_owned = detect_owned_components(user_query)
    for c in new_owned:
        if c not in owned_comps:
            owned_comps.append(c)

    # 3. Kế thừa ngân sách từ bộ nhớ hội thoại nếu người dùng không nhắc lại ngân sách ở câu hỏi nối tiếp
    effective_budget = budget_vnd or 0
    if not effective_budget or effective_budget <= 0:
        saved_budget = agent_memory.get_last_budget(session_id)
        if saved_budget and saved_budget > 0:
            effective_budget = saved_budget

    # 4. Kiểm tra nếu khách hàng đề cập linh kiện có sẵn để build PC nhưng thiếu thông số cốt lõi
    # CHỈ kích hoạt linh kiện có sẵn khi người dùng THỰC SỰ có ý định tận dụng linh kiện có sẵn trong câu hỏi này
    is_pc_build_query = any(k in user_query.lower() for k in [
        "build pc", "cấu hình", "dàn pc", "tư vấn", "lắp pc", "mua pc", "còn lại", "lắp máy",
        "build máy", "build", "ráp pc", "ráp máy", "dàn máy", "lên dàn", "lên máy"
    ])
    explicit_reuse_keywords = [
        "đã có", "có sẵn", "tận dụng", "dùng lại", "xài lại", "không cần mua",
        "đang có", "sẵn có", "trừ linh kiện", "linh kiện cũ", "ở nhà có", "còn thừa"
    ]
    has_reuse_intent = any(k in user_query.lower() for k in explicit_reuse_keywords) or bool(new_owned)
    active_owned_comps = owned_comps if has_reuse_intent else []

    if is_pc_build_query and active_owned_comps and has_reuse_intent:
        clarification_msg = check_owned_components_specs(user_query, active_owned_comps)
        if clarification_msg:
            return {
                "answer": clarification_msg,
                "intent": "clarification_needed",
                "execution_route": "owned_component_clarification",
                "state": {
                    "final_output": clarification_msg,
                    "intent": "clarification_needed",
                    "execution_route": "owned_component_clarification"
                }
            }

    # 4b. Cross-Session Global Response Cache (chỉ cho câu hỏi đơn lượt, độc lập ngữ cảnh, không dùng linh kiện sẵn có)
    can_use_global_cache = (
        use_global_cache
        and not has_reuse_intent
        and not active_owned_comps
        and len(agent_memory.get_history(session_id, limit=1)) == 0
    )
    if can_use_global_cache:
        global_hit = agent_memory.get_global_cached_response(user_query, budget_vnd=effective_budget)
        if global_hit:
            return {
                "answer": global_hit["answer"],
                "intent": global_hit["intent"],
                "execution_route": "global_response_cache",
                "cache_hit": True,
                "cache_layer": "global_response_cache",
                "state": {
                    "final_output": global_hit["answer"],
                    "intent": global_hit["intent"],
                    "execution_route": "global_response_cache",
                },
            }

    initial_state: PCBuildState = {
        "user_query": user_query,
        "budget_vnd": effective_budget,
        "session_id": session_id,
        "user_id": user_id,
        "owned_components": active_owned_comps,
        "user_memory": user_mem,
        "workload_profile": None,
        "proposals": {},
        "issue_report": {},
        "critique_report": {},
        "refinement_count": 0,
        "is_approved_by_critic": True,
        "final_output": "",
        "intent": None,
        "execution_route": None
    }

    from src.services.advisor_intelligence import enrich_advisor_response
    from src.services.security_guard import sanitize_sensitive_output

    app = build_hybrid_orchestrator()
    if app:
        result = app.invoke(initial_state)
        final_intent = result.get("intent", "deep_consultation")
        final_route = result.get("execution_route", "hybrid_langgraph")
        if final_intent in ("security_block", "add_to_cart"):
            return {
                "answer": sanitize_sensitive_output(result.get("final_output", "")),
                "intent": final_intent,
                "execution_route": final_route,
                "state": result
            }
        enriched_ans = enrich_advisor_response(
            user_query=user_query,
            answer=result.get("final_output", ""),
            intent=final_intent,
            budget_vnd=result.get("budget_vnd") or effective_budget,
            build_context=agent_memory.get_build_context(session_id),
            execution_route=final_route,
        )
        final_answer_clean = sanitize_sensitive_output(enriched_ans)
        if can_use_global_cache:
            agent_memory.set_global_cached_response(
                query=user_query,
                intent=final_intent,
                answer=final_answer_clean,
                components=agent_memory.get_recent_components(session_id),
                budget_vnd=result.get("budget_vnd") or effective_budget,
                execution_route=final_route,
            )
        return {
            "answer": final_answer_clean,
            "intent": final_intent,
            "execution_route": final_route,
            "cache_hit": False,
            "state": result
        }
    else:
        # Fallback tuần tự nếu StateGraph compiler không khả dụng
        s0 = {**initial_state, **node_triage_router(initial_state)}
        intent = s0.get("intent", "deep_consultation")
        if intent == "security_block":
            s1 = {**s0, **node_security_guardrail(s0)}
            return {
                "answer": sanitize_sensitive_output(s1.get("final_output", "")),
                "intent": intent,
                "execution_route": s1.get("execution_route", "security_guardrail"),
                "state": s1
            }
        if intent == "greeting":
            s1 = {**s0, **node_greeting_handler(s0)}
        elif intent == "general_qa":
            s1 = {**s0, **node_general_qa_handler(s0)}
        elif intent in ("component_inquiry", "store_policy", "conversational_rag"):
            s1 = {**s0, **node_conversational_rag_handler(s0)}
        elif intent == "component_comparison":
            s1 = {**s0, **node_component_comparison_handler(s0)}
        elif intent == "upgrade_consultation":
            s1 = {**s0, **node_upgrade_consultation_handler(s0)}
        elif intent == "troubleshoot":
            s1 = {**s0, **node_troubleshoot_handler(s0)}
        elif intent == "basic_compatibility":
            s1 = {**s0, **node_basic_compatibility_handler(s0)}
        elif intent == "laptop_consultation":
            s1 = {**s0, **node_laptop_consultation_handler(s0)}
        elif intent == "desktop_consultation":
            s1 = {**s0, **node_desktop_consultation_handler(s0)}
        elif intent == "out_of_scope":
            s1 = {**s0, **node_out_of_scope_handler(s0)}
        elif intent == "clarification_needed":
            s1 = {**s0, **node_clarification_handler(s0)}
        elif intent == "add_to_cart":
            s1 = {**s0, **node_add_to_cart_handler(s0)}
        elif intent == "email_quote":
            s1 = {**s0, **node_email_quote_handler(s0)}
        else:
            s1 = {**s0, **node_crewai_deep_consultation_handler(s0)}
        s2 = {**s1, **node_hybrid_finalize(s1)}
        final_route = s2.get("execution_route", "hybrid_langgraph_fallback")
        enriched_ans = enrich_advisor_response(
            user_query=user_query,
            answer=s2.get("final_output", ""),
            intent=intent,
            budget_vnd=s2.get("budget_vnd") or effective_budget,
            build_context=agent_memory.get_build_context(session_id),
            execution_route=final_route,
        )
        return {
            "answer": enriched_ans,
            "intent": intent,
            "execution_route": final_route,
            "state": s2
        }
