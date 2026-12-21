"""
Routing & Conditional Edge Functions (Clean Semantic-First Architecture).

Luồng điều hướng duy nhất, gọn gàng, không danh sách từ khóa vá chồng chéo:
  1. Security Guardrail (< 1ms)
  2. Contextual Cart / Reuse Classifier (khi vừa tư vấn sản phẩm)
  3. Semantic Router v2 (1 lượt LLM Structured JSON hiểu đầy đủ ngữ cảnh, nối mạch làm rõ,
     tiếng lóng/phương ngữ và budget semantics: exact | range | floor | unlimited | none)
  4. Single Budget Resolver & Gate (tính trần động từ Neo4j cho `floor`, áp trần flagship cho `unlimited`,
     và chốt chặn nhất quán sang `clarification_needed` nếu `mode == "none"`)
  5. Offline Rule Fallback (chỉ chạy khi mất kết nối Groq API)
"""
from __future__ import annotations

from typing import Dict, Any, Optional

from src.agents.nodes.state import PCBuildState
from src.services.store_knowledge import classify_user_intent


def should_refine_loop(state: PCBuildState) -> str:
    """Chỉ refine nếu có lỗi CRITICAL thực sự và chưa vượt quá 2 vòng."""
    has_critical = not state.get("is_approved_by_critic", True)
    refine_count = state.get("refinement_count", 0)
    if has_critical and refine_count < 2:
        return "refine"
    return "finalize"


def _estimate_balanced_budget_from_neo4j(query: str) -> int:
    """
    Tính ngân sách khả thi thực tế trực tiếp từ Graph-Verified MVB Solver trên Neo4j
    (thay thế hoàn toàn các hệ số nhân cứng * 2.0 / * 4.0).
    """
    try:
        from src.agents.nodes.deep_lane_nodes import (
            resolve_fixed_components_from_neo4j,
            solve_verified_minimum_build,
        )
        resolved = resolve_fixed_components_from_neo4j(query) or {}
        if not resolved:
            return 0
        fixed_map = {cat: info["name"] for cat, info in resolved.items() if info.get("name")}
        mvb = solve_verified_minimum_build(fixed_map)
        if mvb and mvb.get("min_budget_rounded"):
            # Thêm biên thoáng ~15% trên mức sàn đã kiểm chứng để chế độ floor có không gian tối ưu hiệu năng
            return int(round((mvb["min_budget_rounded"] * 1.15) / 1_000_000)) * 1_000_000
        return 0
    except Exception:
        return 0


def _resolve_budget_from_spec(
    budget_spec: Dict[str, Any],
    query: str,
) -> int:
    """
    Chuyển đối tượng budget có cấu trúc {mode, min_vnd, max_vnd} từ Semantic Router
    thành ngân sách thực thi `effective_budget_vnd` dựa trên dữ liệu thật (không magic number cứng).
    """
    mode = (budget_spec or {}).get("mode", "none")
    min_vnd = int(budget_spec.get("min_vnd") or 0)
    max_vnd = int(budget_spec.get("max_vnd") or 0)

    if mode == "unlimited":
        return 120_000_000
    if mode == "range" and max_vnd > 0:
        return max_vnd
    if mode == "exact" and (max_vnd > 0 or min_vnd > 0):
        return max_vnd or min_vnd
    if mode == "floor" and min_vnd > 0:
        # Lấy mức cao hơn giữa (ngưỡng sàn + biên linh hoạt 35%) và mức cân đối theo giá linh kiện thật trong Neo4j
        baseline_ceiling = min_vnd + max(10_000_000, int(round(min_vnd * 0.35 / 1_000_000)) * 1_000_000)
        neo4j_balanced = _estimate_balanced_budget_from_neo4j(query)
        return max(baseline_ceiling, neo4j_balanced)
    return 0


def node_triage_router(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 1 (Triage Router): Điều hướng thống nhất dựa trên Semantic Router v2 + 1 Budget Gate duy nhất.
    """
    raw_query = (state.get("user_query") or "").strip()
    session_id = state.get("session_id", "default_user")

    # 1. Security Guardrail (< 1ms) — chặn tuyệt đối Prompt/SQL/Cypher Injection & rò rỉ dữ liệu
    from src.services.security_guard import detect_security_threat
    threat = detect_security_threat(raw_query)
    if threat:
        current_meta = dict(state.get("metadata") or {})
        current_meta["security_category"] = threat["category"]
        print(f"\n🛡️ [SECURITY GUARD] Chặn truy vấn nguy hiểm ({threat['category']}): '{raw_query[:70]}'")
        return {"intent": "security_block", "metadata": current_meta}

    # 2. Lấy ngữ cảnh hội thoại & bộ nhớ phiên
    from src.agents.memory import agent_memory
    conv_context = agent_memory.get_conversation_context_str(session_id=session_id, limit=4)
    recent_comps = agent_memory.get_recent_components(session_id=session_id)
    comp_ctx = agent_memory.get_comparison_context(session_id=session_id)
    candidate_pool = agent_memory.get_candidate_pool(session_id=session_id)
    # Tách biệt 3 ngăn bộ nhớ: active_comparison (so sánh), active_inquiry (tra cứu), active_build (build PC 8 món)
    inquiry_items = agent_memory.get_inquiry_items(session_id=session_id)
    active_candidates = (
        candidate_pool
        if len(candidate_pool) >= 2
        else ([it.get("name") for it in inquiry_items if isinstance(it, dict) and it.get("name")] or recent_comps)
    )
    last_bot_msg = agent_memory.get_last_bot_message(session_id=session_id) or ""
    build_ctx = agent_memory.get_build_context(session_id) or {}
    pending_clar = agent_memory.get_pending_clarification(session_id)
    pending_opts = agent_memory.get_pending_options(session_id)

    # 2b. TIER-0 FAST-PATH (< 1ms, 0 token LLM): Lời chào / cảm ơn / tạm biệt thuần túy khi không chờ làm rõ
    if not pending_clar and not pending_opts:
        import re as _re_t0
        q_norm = _re_t0.sub(r"[^\w\s]", "", raw_query.lower()).strip()
        pure_greetings = {
            "hi", "hello", "hey", "alo", "chào", "xin chào", "chào bạn", "chào shop",
            "chào ad", "chào admin", "chào bot", "chào ai", "hello shop", "hi shop",
            "cảm ơn", "cảm ơn bạn", "cảm ơn shop", "thank you", "thanks", "tks",
            "tạm biệt", "bye", "goodbye", "bạn là ai", "bạn làm được gì",
        }
        if q_norm in pure_greetings:
            current_meta = dict(state.get("metadata") or {})
            current_meta["original_query"] = raw_query
            current_meta["router_mode"] = "tier0_fast_path"
            print(f"\n⚡ [TIER-0 FAST-PATH] '{raw_query}' -> [GREETING] (<1ms, 0 token)")
            return {"intent": "greeting", "user_query": raw_query, "metadata": current_meta}

    # 3. TẦNG CHÍNH: Semantic Router v2 (1 lượt LLM Structured JSON duy nhất — đã gộp cả add_to_cart, bỏ gọi LLM phụ dư thừa)
    from src.services.semantic_router import route_and_rewrite_with_llm

    comp_winner = comp_ctx.get("recommended_winner")
    losing_comps = [c for c in (active_candidates or []) if comp_winner and c != comp_winner]
    conv_context_for_router = conv_context or ""
    if comp_winner:
        conv_context_for_router = (
            f"{conv_context_for_router}\n"
            f"[LINH KIỆN THẮNG CUỘC ĐƯỢC AI KHUYÊN DÙNG Ở LƯỢT TRƯỚC]: {comp_winner}\n"
            f"(Nếu khách tham chiếu con tốt hơn/con đó -> dùng duy nhất '{comp_winner}', không nhắc lại {', '.join(losing_comps) if losing_comps else 'con còn lại'})."
        ).strip()

    ordered_recent = list(active_candidates or [])
    if comp_winner:
        ordered_recent = [comp_winner] + [c for c in ordered_recent if c != comp_winner]

    sem_res = route_and_rewrite_with_llm(
        query=raw_query,
        conversation_context=conv_context_for_router,
        recent_components=ordered_recent,
        build_context=build_ctx or None,
        pending_clarification=(pending_clar or {}).get("query") if isinstance(pending_clar, dict) else None,
        pending_options=pending_opts if isinstance(pending_opts, dict) else None,
    )

    if sem_res:
        # 2b. Tầng 2 — Semantic Safety Classifier (OWASP Defense-in-Depth, 0ms độ trễ tăng thêm)
        sec_risk = str(sem_res.get("security_risk") or "none").strip().lower()
        if sec_risk in ("prompt_injection", "data_exfiltration", "role_hijack"):
            current_meta = dict(state.get("metadata") or {})
            current_meta["security_category"] = (
                "pii_data_exfiltration" if sec_risk == "data_exfiltration" else "prompt_injection"
            )
            current_meta["security_source"] = "semantic_safety_classifier"
            print(f"\n🛡️ [SEMANTIC SECURITY GUARD] Chặn tấn công ngữ nghĩa ({sec_risk}): '{raw_query[:70]}'")
            return {"intent": "security_block", "metadata": current_meta}

        sem_intent = sem_res["intent"]
        rewritten_q = sem_res["rewritten_query"]
        extracted = dict(sem_res.get("extracted_entities") or {})
        budget_spec = sem_res.get("budget") or {"mode": "none", "min_vnd": None, "max_vnd": None}
        budget_action = str(sem_res.get("budget_action") or "none").strip().lower()
        is_modifying_prev = bool(sem_res.get("is_modifying_previous_build", False))
        selected_opt_id = sem_res.get("selected_option_id")
        if not selected_opt_id and budget_action == "accept_suggested" and pending_opts and pending_opts.get("options"):
            selected_opt_id = str(pending_opts["options"][0].get("id") or "1")
        option_meta_overrides: Dict[str, Any] = {}
        matched_pending_opt: Optional[Dict[str, Any]] = None

        # Áp dụng phương án có cấu trúc nếu người dùng chọn 1 trong các pending_options
        if pending_opts and isinstance(pending_opts.get("options"), list):
            if selected_opt_id:
                matched_pending_opt = next(
                    (o for o in pending_opts["options"] if str(o.get("id")) == str(selected_opt_id)),
                    None,
                )
            if matched_pending_opt:
                if matched_pending_opt.get("intent"):
                    sem_intent = matched_pending_opt["intent"]
                if matched_pending_opt.get("rewritten_query"):
                    rewritten_q = matched_pending_opt["rewritten_query"]
                option_meta_overrides = dict(matched_pending_opt.get("metadata_overrides") or {})
                option_meta_overrides["selected_option_id"] = str(matched_pending_opt.get("id"))
                # Nếu người dùng không nêu ngân sách mới khác biệt trong câu trả lời, dùng ngân sách của phương án đã chọn
                opt_budget = int(matched_pending_opt.get("budget_vnd") or 0)
                explicit_user_budget = _resolve_budget_from_spec(budget_spec, raw_query)
                if opt_budget > 0 and (explicit_user_budget <= 0 or explicit_user_budget == opt_budget):
                    budget_spec = {"mode": "exact", "min_vnd": None, "max_vnd": opt_budget}
                elif explicit_user_budget > 0 and opt_budget > 0 and explicit_user_budget != opt_budget:
                    from src.services.workload_analyzer import _strip_budget_expressions
                    rewritten_q = f"{_strip_budget_expressions(rewritten_q)} ngân sách {explicit_user_budget:,} VND".strip()
                print(
                    f"🧭 [PENDING OPTION RESOLVED] Khách chọn phương án #{matched_pending_opt.get('id')}: "
                    f"'{matched_pending_opt.get('label', '')[:80]}'"
                )
            # Xóa pending_options sau khi đã giải quyết hoặc khách chuyển hướng sang câu hỏi khác
            agent_memory.clear_pending_options(session_id)

        # Kế thừa ứng viên so sánh CHỈ từ comparison candidate_pool (tối đa 4 linh kiện) khi câu hỏi KHÔNG tự nêu rõ 2 linh kiện mới
        # Tuyệt đối KHÔNG đổ toàn bộ 8 linh kiện từ build PC cũ vào danh sách so sánh!
        if sem_intent == "component_comparison":
            import re as _re_cmp
            raw_comps = list(extracted.get("components") or [])
            has_explicit_pair = bool(_re_cmp.search(r"\b(?:và|va|vs|versus|hay|với)\b", raw_query.lower()))
            if len(raw_comps) < 2 and not has_explicit_pair:
                comp_pool = list(comp_ctx.get("candidate_pool") or [])[:4]
                anchor = comp_ctx.get("base_component")
                if anchor and anchor not in raw_comps:
                    raw_comps.insert(0, anchor)
                for ac in comp_pool:
                    if ac not in raw_comps:
                        raw_comps.append(ac)
            extracted["components"] = raw_comps[:4]

        if sem_intent == "add_to_cart":
            current_meta = dict(state.get("metadata") or {})
            current_meta["cart_selected_names"] = extracted.get("components") or []
            print(f"\n🛒 [ROUTER SEMANTIC] Thêm giỏ hàng tự nhiên: '{raw_query[:70]}' -> [ADD_TO_CART]")
            return {"intent": "add_to_cart", "user_query": raw_query, "metadata": current_meta}

        # Bất biến kiến trúc: Khi khách đang chỉnh sửa cấu hình PC vừa tư vấn trong phiên (`is_modifying_previous_build=True`),
        # BẮT BUỘC đi vào `deep_consultation` để kích hoạt luồng Modify Previous Build (không rơi sang `upgrade_consultation` cho máy cũ ở nhà)
        if is_modifying_prev and (build_ctx.get("raw_components") or build_ctx.get("components")):
            if sem_intent in ("upgrade_consultation", "component_inquiry", "conversational_rag"):
                sem_intent = "deep_consultation"

        # Gom thống nhất cả chính sách cửa hàng & tra cứu danh mục/sản phẩm vào Conversational RAG Agent
        # (1 công cụ Tool-Use duy nhất tra thẳng Neo4j + Policy RAG, loại bỏ hoàn toàn luồng component_inquiry fallback mù cũ)
        if sem_intent in ("store_policy", "component_inquiry"):
            sem_intent = "conversational_rag"

        # 5. SINGLE BUDGET GATE: Bảo đảm 100% nhất quán cho mọi luồng tư vấn chọn mua (Build PC, Laptop, PC lắp sẵn)
        # Dùng enum có cấu trúc `budget_action` từ SemanticRouter thay cho mảng từ khóa cứng
        llm_resolved_budget = _resolve_budget_from_spec(budget_spec, rewritten_q)
        if matched_pending_opt and llm_resolved_budget > 0:
            resolved_budget = llm_resolved_budget
        else:
            resolved_budget = llm_resolved_budget or state.get("budget_vnd") or 0

        saved_prev_budget = int(agent_memory.get_last_budget(session_id) or build_ctx.get("budget_vnd") or 0)
        if budget_action == "keep_previous_total" and saved_prev_budget > 0:
            resolved_budget = saved_prev_budget
            is_modifying_prev = True
            if sem_intent in ("upgrade_consultation", "clarification_needed", "conversational_rag"):
                sem_intent = "deep_consultation"
            print(f"💰 [BUDGET_ACTION=keep_previous_total] Giữ nguyên tổng ngân sách {resolved_budget:,} VND để tối ưu/nâng cấp.")
        is_extreme_lookup = any(k in raw_query.lower() for k in ["rẻ nhất", "đắt nhất", "mới nhất", "cao cấp nhất"])
        if sem_intent in ("deep_consultation", "laptop_consultation", "desktop_consultation"):
            if resolved_budget <= 0 and not is_extreme_lookup:
                saved_b = agent_memory.get_last_budget(session_id) or build_ctx.get("budget_vnd") or 0
                if sem_intent == "deep_consultation" and is_modifying_prev and saved_b > 0:
                    resolved_budget = int(saved_b)
                    print(f"🎯 [BUDGET GATE] Kế thừa ngân sách {resolved_budget:,} VND cho cấu hình đang chỉnh sửa.")
                elif sem_intent == "deep_consultation" or not extracted.get("components"):
                    sem_intent = "clarification_needed"
                    print(f"🎯 [BUDGET GATE] Yêu cầu tư vấn chưa có ngân sách -> [CLARIFICATION_NEEDED]")

        if sem_intent == "clarification_needed":
            agent_memory.set_pending_clarification(session_id, rewritten_q)
        elif sem_intent in ("deep_consultation", "laptop_consultation", "desktop_consultation", "upgrade_consultation", "component_inquiry"):
            agent_memory.clear_pending_clarification(session_id)
            if resolved_budget > 0:
                agent_memory.set_last_budget(session_id, int(resolved_budget))

        agent_memory.flush_on_intent_shift(session_id, sem_intent)

        current_meta = dict(state.get("metadata") or {})
        if option_meta_overrides:
            current_meta.update(option_meta_overrides)
        current_meta["original_query"] = raw_query
        current_meta["rewritten_query"] = rewritten_q
        current_meta["router_mode"] = "semantic_llm_v2"
        current_meta["router_confidence"] = sem_res.get("confidence", 0.9)
        current_meta["budget_spec"] = budget_spec
        current_meta["is_modifying_previous_build"] = is_modifying_prev
        current_meta["missing_info"] = sem_res.get("missing_info") or (["budget"] if sem_intent == "clarification_needed" else [])
        current_meta["extracted_entities"] = extracted

        out_state: Dict[str, Any] = {
            "intent": sem_intent,
            "user_query": rewritten_q,
            "metadata": current_meta,
        }
        if resolved_budget > 0:
            out_state["budget_vnd"] = int(resolved_budget)
        # Kế thừa có cấu trúc `owned_components` từ build_context khi khách đang nâng cấp/chỉnh sửa cấu hình trước đó
        if is_modifying_prev and not state.get("owned_components"):
            prev_owned = build_ctx.get("owned_components") or []
            if prev_owned:
                out_state["owned_components"] = list(prev_owned)

        print(
            f"\n🧠 [SEMANTIC ROUTER v2] '{raw_query[:55]}' => '{rewritten_q[:65]}' "
            f"-> [{sem_intent.upper()}] (budget={budget_spec.get('mode')}:{resolved_budget:,}, conf={sem_res.get('confidence', 0.9):.2f})"
        )
        return out_state

    # 6. OFFLINE FALLBACK (chỉ chạy khi Groq API hoàn toàn không khả dụng)
    if pending_opts and isinstance(pending_opts.get("options"), list):
        import re as _re
        q_off_low = raw_query.lower().strip()
        m_opt = _re.search(
            r"(?:hướng|phương án|cách|lựa chọn|chọn|số|thứ)\s*(?:xử lý\s*)?(?:thứ\s*)?([1-9])\b|^\s*([1-9])\s*$",
            q_off_low,
        )
        picked_id = (m_opt.group(1) or m_opt.group(2)) if m_opt else None
        # Nếu khách đồng ý nâng ngân sách bằng ngôn ngữ tự nhiên ("nâng đi", "ok nâng lên", "đồng ý", "chốt", "lên đi") -> chọn Option #1
        if not picked_id and any(k in q_off_low for k in ("nâng đi", "nâng lên", "tăng lên", "ok nâng", "đồng ý", "lên đi", "chốt luôn", "rồi đưa cấu hình")):
            picked_id = "1"
        elif not picked_id and any(k in q_off_low for k in ("giữ nguyên", "giữ mức", "không nâng", "hạ yêu cầu", "đồ họa tích hợp")):
            picked_id = "2"
        if picked_id:
            matched_off = next(
                (o for o in pending_opts["options"] if str(o.get("id")) == str(picked_id)),
                None,
            )
            if matched_off:
                agent_memory.clear_pending_options(session_id)
                off_meta = dict(state.get("metadata") or {})
                off_meta.update(matched_off.get("metadata_overrides") or {})
                off_meta["original_query"] = raw_query
                off_meta["selected_option_id"] = str(picked_id)
                out_off: Dict[str, Any] = {
                    "intent": matched_off.get("intent") or "deep_consultation",
                    "user_query": matched_off.get("rewritten_query") or raw_query,
                    "metadata": off_meta,
                }
                if matched_off.get("budget_vnd"):
                    out_off["budget_vnd"] = int(matched_off["budget_vnd"])
                print(f"\n🧭 [ROUTER OFFLINE OPTION] Chọn phương án #{picked_id} -> [{out_off['intent'].upper()}]")
                return out_off
        agent_memory.clear_pending_options(session_id)

    rule_intent = classify_user_intent(raw_query)
    if rule_intent in ("store_policy", "component_inquiry"):
        rule_intent = "conversational_rag"
    if rule_intent == "deep_consultation" and not state.get("budget_vnd"):
        rule_intent = "clarification_needed"
        agent_memory.set_pending_clarification(session_id, raw_query)
    agent_memory.flush_on_intent_shift(session_id, rule_intent)
    print(f"\n⚠️ [ROUTER OFFLINE FALLBACK] '{raw_query[:70]}' -> [{rule_intent.upper()}]")
    return {"intent": rule_intent, "user_query": raw_query}


def route_hybrid_intent(state: PCBuildState) -> str:
    """Điều hướng luồng theo intent của người dùng."""
    return state.get("intent", "deep_consultation")
