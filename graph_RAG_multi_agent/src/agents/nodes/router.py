"""Routing and Conditional Edge Functions."""
from __future__ import annotations

from typing import Dict, Any, Optional
import re

from src.agents.nodes.state import PCBuildState
from src.services.store_knowledge import (
    classify_user_intent,
    classify_user_intent_with_llm,
)


def normalize_vietnamese_slang(text: str) -> str:
    """
    Tầng tiền xử lý & chuẩn hóa tiếng lóng tiếng Việt trước khi phân loại intent:
    - "củ", "củ khoai" (sau số) -> "triệu VNĐ"
    - "đội xanh" -> "NVIDIA", "đội đỏ" -> "AMD"
    - "main" -> "Mainboard", "card"/"vga" -> "GPU", "chip" -> "CPU", "nguồn" -> "PSU", "tản" -> "Cooler"
    """
    if not text:
        return text
    out = text
    out = re.sub(r"\b(\d+(?:[.,]\d+)?)\s*(?:củ\s*khoai|củ)\b", r"\1 triệu VNĐ", out, flags=re.IGNORECASE)
    out = re.sub(r"\b(?:chip|cpu)\s+đội\s+xanh\b", "CPU Intel", out, flags=re.IGNORECASE)
    out = re.sub(r"\b(?:chip|cpu)\s+đội\s+đỏ\b", "CPU AMD", out, flags=re.IGNORECASE)
    out = re.sub(r"\bđội\s+xanh\b", "NVIDIA", out, flags=re.IGNORECASE)
    out = re.sub(r"\bđội\s+đỏ\b", "AMD", out, flags=re.IGNORECASE)
    out = re.sub(r"(?<!main)\bmain\b(?!board)", "Mainboard", out, flags=re.IGNORECASE)
    out = re.sub(r"\b(?:card|vga)\b", "GPU", out, flags=re.IGNORECASE)
    out = re.sub(r"\bchip\b", "CPU", out, flags=re.IGNORECASE)
    out = re.sub(r"\bnguồn\b", "PSU", out, flags=re.IGNORECASE)
    out = re.sub(r"\btản\b(?!\s*nhiệt)", "Cooler", out, flags=re.IGNORECASE)
    return out


def _is_slang_definition_or_joke(raw_lower: str) -> bool:
    """Nhận diện câu hỏi đùa hoặc hỏi định nghĩa từ lóng (VD: '10 triệu và 10 củ khác gì nhau')."""
    slang_terms = ["củ", "củ khoai", "đội xanh", "đội đỏ"]
    question_cues = ["khác gì nhau", "khác nhau gì", "là bao nhiêu", "là gì", "nghĩa là gì", "có giống nhau", "giống nhau không"]
    return any(s in raw_lower for s in slang_terms) and any(c in raw_lower for c in question_cues)


def _extract_clarification_budget_vnd(text: str, allow_bare_number: bool = False) -> int:
    """Trích xuất ngân sách VND từ câu trả lời bổ sung của khách hàng (VD: 'tốn khoảng 25 triệu', '25tr', '25 củ', '25')."""
    if not text:
        return 0
    low = text.lower().strip()
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:triệu|trieu|tr|củ|cu|m)\b", low)
    if m:
        val = float(m.group(1).replace(",", "."))
        if 3 <= val <= 300:
            return int(val * 1_000_000)
    m_vnd = re.search(r"(\d{1,3}(?:[.,]\d{3}){2,})\s*(?:vnd|vnđ|đ|đồng)?", low)
    if m_vnd:
        val = int(re.sub(r"[.,]", "", m_vnd.group(1)))
        if 3_000_000 <= val <= 300_000_000:
            return val
    if allow_bare_number:
        m_bare = re.search(r"^(?:tầm|khoảng|tốn khoảng|cỡ|ngân sách|tầm khoảng|chừng)?\s*(\d{1,3})\s*$", low)
        if m_bare:
            val = int(m_bare.group(1))
            if 5 <= val <= 200:
                return val * 1_000_000
    return 0


def should_refine_loop(state: PCBuildState) -> str:
    """Chỉ refine nếu có lỗi CRITICAL thực sự và chưa vượt quá 2 vòng."""
    has_critical = not state.get("is_approved_by_critic", True)
    refine_count = state.get("refinement_count", 0)
    if has_critical and refine_count < 2:
        return "refine"
    return "finalize"



def node_triage_router(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 1 (Triage Router): Phân loại câu hỏi của người dùng thành 9 nhóm intent:
    - Fast Lane:
      1. 'greeting': Chào hỏi, cảm ơn, năng lực bot
      2. 'general_qa': Hỏi đáp kiến thức chung, Q&A theo ngữ cảnh
      3. 'component_inquiry': Tra cứu thông số, giá bán 1 linh kiện cụ thể
      4. 'component_comparison': So sánh trực tiếp 2 linh kiện hoặc chọn cái tốt nhất từ lượt trước
      5. 'upgrade_consultation': Tư vấn mua lẻ / nâng cấp 1-2 linh kiện theo ngân sách
      6. 'troubleshoot': Bắt bệnh, chẩn đoán sự cố phần cứng / phần mềm
      7. 'basic_compatibility': Kiểm tra tương thích vật lý 2 linh kiện qua Neo4j rules
      8. 'store_policy': Tra cứu chính sách bảo hành, đổi trả, giờ mở cửa, trả góp 0%
    - Deep Lane:
      9. 'deep_consultation': Tư vấn cấu hình trọn bộ 8 linh kiện (CrewAI Specialist Council)
    """
    raw_query = state.get("user_query", "")
    session_id = state.get("session_id", "default_user")

    # Fast-track -1 (Security Guardrail): Chặn tuyệt đối Prompt Injection, SQL/Cypher Injection, rò rỉ dữ liệu CSDL/PII (< 1ms)
    from src.services.security_guard import detect_security_threat
    threat = detect_security_threat(raw_query)
    if threat:
        current_meta = dict(state.get("metadata") or {})
        current_meta["security_category"] = threat["category"]
        print(f"\n🛡️ [SECURITY GUARD] Chặn truy vấn nguy hiểm ({threat['category']}): '{raw_query[:70]}'")
        return {
            "intent": "security_block",
            "metadata": current_meta,
        }

    # Fast-track -0.5: Hỏi đùa / hỏi định nghĩa từ lóng (VD: "10 triệu và 10 củ khác gì nhau") -> conversational_rag
    raw_lower = raw_query.lower().strip()
    if _is_slang_definition_or_joke(raw_lower):
        print(f"\n🎯 [ROUTER TRIAGE] Hỏi định nghĩa/đùa tiếng lóng: '{raw_query[:70]}' -> Nhóm: [CONVERSATIONAL_RAG]")
        return {"intent": "conversational_rag", "user_query": raw_query}

    # Tầng tiền xử lý & chuẩn hóa tiếng lóng tiếng Việt trước khi phân loại intent
    query = normalize_vietnamese_slang(raw_query)

    # Lấy ngữ cảnh hội thoại, danh sách linh kiện và phân vùng comparison_context từ bộ nhớ phiên
    from src.agents.memory import agent_memory
    conv_context = agent_memory.get_conversation_context_str(session_id=session_id, limit=4)
    recent_comps = agent_memory.get_recent_components(session_id=session_id)
    comp_ctx = agent_memory.get_comparison_context(session_id=session_id)
    candidate_pool = agent_memory.get_candidate_pool(session_id=session_id)
    active_candidates = candidate_pool if len(candidate_pool) >= 2 else recent_comps
    last_bot_msg = agent_memory.get_last_bot_message(session_id=session_id) or ""

    q_lower = query.lower().strip()

    # Fast-track 0 (Semantic Contextual Follow-up — TỔNG QUÁT bằng LLM, không liệt kê cụm từ cứng):
    # Thu thập danh sách sản phẩm vừa tư vấn từ cả build_ctx (8 món), last_cart_items và active_candidates
    build_ctx_early = agent_memory.get_build_context(session_id) or {}
    raw_recent_sources = (
        list(build_ctx_early.get("last_cart_items") or [])
        or list(build_ctx_early.get("components") or [])
        or list(active_candidates or [])
    )
    recent_item_names = []
    for c in raw_recent_sources:
        cname = (c.get("name") if isinstance(c, dict) else str(c)).strip()
        if cname and cname not in recent_item_names:
            recent_item_names.append(cname)

    # Tối ưu tốc độ & độ nhất quán Build PC:
    # Nếu câu hỏi là yêu cầu build PC ĐỘC LẬP (không nhắc đại từ tham chiếu lượt trước) và đã nêu rõ ngân sách
    # HOẶC nêu rõ linh kiện cụ thể (VD: "build cho tôi pc có gpu 4070 ti", "ráp máy dùng i5-13400f")
    # -> Cho đi thẳng vào Deep Lane (< 10ms) để hệ thống tự cân đối ngân sách theo linh kiện, không gọi thừa LLM router & không lúc hỏi lúc không!
    explicit_budget_early = _extract_clarification_budget_vnd(query, allow_bare_number=False)
    has_build_phrase = (
        any(k in q_lower for k in ["build pc", "build máy", "ráp pc", "ráp máy", "lắp pc", "lắp máy", "cấu hình pc", "dàn pc", "tư vấn pc", "tư vấn cấu hình"])
        or (
            any(v in q_lower for v in ["build", "ráp", "lắp", "lên dàn", "lên cấu hình", "cấu hình"])
            and any(n in q_lower for n in ["pc", "máy tính", "thùng máy", "bộ máy", "dàn máy", "cây máy"])
        )
    )
    has_no_pronoun_ref = not any(
        p in raw_lower
        for p in ["dựa vào", "dựa trên", "em nó", "con đó", "con này", "card đó", "card này", "vừa tìm", "vừa hỏi", "hồi nãy", "ban nãy", "ở trên", "theo nó", "với nó", "tương thích", "gắn được không", "lắp được không"]
    )
    if has_build_phrase and has_no_pronoun_ref:
        if explicit_budget_early > 0:
            agent_memory.clear_pending_clarification(session_id)
            agent_memory.flush_on_intent_shift(session_id, "deep_consultation")
            print(f"\n⚡ [ROUTER FAST-BUILD] Build PC độc lập rõ ngân sách ({explicit_budget_early:,}): '{query[:70]}' -> [DEEP_CONSULTATION]")
            return {"intent": "deep_consultation", "user_query": query, "budget_vnd": explicit_budget_early}
        try:
            from src.agents.nodes.deep_lane_nodes import extract_user_build_preferences
            _early_fixed = (extract_user_build_preferences(query) or {}).get("fixed_components") or {}
            if _early_fixed:
                agent_memory.clear_pending_clarification(session_id)
                agent_memory.flush_on_intent_shift(session_id, "deep_consultation")
                print(f"\n⚡ [ROUTER FAST-BUILD] Build PC theo linh kiện cố định ({list(_early_fixed.values())}): '{query[:70]}' -> [DEEP_CONSULTATION]")
                return {"intent": "deep_consultation", "user_query": query}
        except Exception:
            pass

    if recent_item_names and len(raw_query.split()) <= 28:
        from src.agents.nodes.conversational_rag_agent import classify_contextual_followup_with_llm
        followup = classify_contextual_followup_with_llm(raw_query, last_bot_msg, recent_item_names)
        if followup.get("action") == "add_to_cart":
            current_meta = dict(state.get("metadata") or {})
            current_meta["cart_selected_names"] = followup.get("selected_names") or []
            print(f"\n🛒 [ROUTER SEMANTIC] Hiểu ý định thêm giỏ hàng tự nhiên: '{raw_query[:70]}' -> [ADD_TO_CART]")
            return {"intent": "add_to_cart", "user_query": raw_query, "metadata": current_meta}
        if followup.get("action") == "reuse_for_build" and followup.get("component_name"):
            chosen_comp = str(followup["component_name"]).strip()
            merged_build_q = query if chosen_comp.lower() in query.lower() else f"{query.strip()} (sử dụng linh kiện: {chosen_comp})"
            agent_memory.clear_pending_clarification(session_id)
            agent_memory.flush_on_intent_shift(session_id, "deep_consultation")
            print(f"\n🎯 [ROUTER SEMANTIC] Hiểu ngữ cảnh build theo linh kiện trước: '{chosen_comp}' -> [DEEP_CONSULTATION]")
            return {"intent": "deep_consultation", "user_query": merged_build_q}

    # Fast-track -0.2: Khách hỏi hàng miễn phí (0đ) -> conversational_rag
    if any(p in raw_lower for p in ["miễn phí không", "cần miễn phí", "có cái nào miễn phí", "linh kiện miễn phí", "sản phẩm miễn phí", "giá 0 đồng", "0đ không"]):
        print(f"\n🎯 [ROUTER TRIAGE] Hỏi hàng miễn phí: '{raw_query[:70]}' -> Nhóm: [CONVERSATIONAL_RAG]")
        return {"intent": "conversational_rag", "user_query": raw_query}

    # Fast-track -0.1: Hỏi thống kê số lượng, tìm theo mã SKU (có hoặc không có tiền tố 'mã'/'sku'), hoặc sản phẩm mới nhất của hãng -> conversational_rag
    is_catalog_count = any(p in raw_lower for p in ["mấy mặt hàng", "bao nhiêu mặt hàng", "có mấy sản phẩm", "có bao nhiêu sản phẩm", "có mấy mã", "có bao nhiêu mã", "có bao nhiêu card", "có bao nhiêu cpu", "có bao nhiêu ram", "có mấy con", "có bao nhiêu con", "số lượng mặt hàng", "tổng số sản phẩm"])
    is_sku_lookup = bool(
        re.search(r"(?:#p\d{3,}|(?:mã|sku)\s*[:#]?\s*[a-z0-9\-_]{3,}|\b[a-z0-9]{2,}(?:-[a-z0-9]{2,}){2,}\b)", raw_lower)
    )
    is_brand_latest = any(p in raw_lower for p in ["mới nhất", "đời mới nhất", "thế hệ mới nhất", "ra mắt mới nhất"]) and any(b in q_lower for b in ["nvidia", "amd", "intel", "asus", "msi", "gigabyte", "corsair", "samsung", "kingston", "rtx", "ryzen", "core", "gpu", "cpu"])
    if is_catalog_count or is_sku_lookup or is_brand_latest:
        print(f"\n🎯 [ROUTER TRIAGE] Thống kê/SKU/Mới nhất theo hãng: '{query[:70]}' -> Nhóm: [CONVERSATIONAL_RAG]")
        return {"intent": "conversational_rag", "user_query": raw_query if is_sku_lookup else query}

    # Fast-track 0: Chốt chặn Scope, Clarification Guardrails & Nối mạch bổ sung thông tin (< 5ms)
    rule_intent = classify_user_intent(query)

    # Nếu lượt trước AI vừa hỏi làm rõ thông tin build PC (ngân sách / mục đích / màn hình),
    # và lượt này người dùng cung cấp thêm dữ kiện (VD: "tốn khoảng 25 triệu", "chơi game tầm 20tr")
    # -> Tự động gộp với yêu cầu gốc và đi thẳng vào DEEP_CONSULTATION, không bị lạc sang GENERAL_QA!
    pending_clar = agent_memory.get_pending_clarification(session_id)
    if pending_clar and rule_intent not in (
        "out_of_scope", "store_policy", "troubleshoot", "email_quote",
        "laptop_consultation", "desktop_consultation", "component_comparison"
    ):
        extracted_budget = _extract_clarification_budget_vnd(query, allow_bare_number=True)
        purpose_keywords = [
            "chơi game", "chiến game", "gaming", "game", "đồ họa", "render", "văn phòng",
            "học tập", "lập trình", "code", "dev", "ai", "học máy", "giả lập", "ảo hóa",
            "edit", "dựng phim", "3d", "livestream", "stream", "đa dụng", "làm việc",
            "cs2", "valorant", "lol", "cyberpunk", "gta", "blender", "premiere", "photoshop", "autocad", "2k", "4k", "1080p"
        ]
        screen_keywords = [
            "chưa có màn", "đã có màn", "có sẵn màn", "có màn rồi", "có rồi", "chưa có",
            "chỉ thùng", "chỉ cây", "chỉ pc", "cả màn", "kèm màn", "không cần màn", "chưa có phụ kiện"
        ]
        has_purpose_ans = any(pk in q_lower for pk in purpose_keywords)
        has_screen_ans = any(sk in q_lower for sk in screen_keywords)

        if extracted_budget > 0 or has_purpose_ans or has_screen_ans:
            merged_query = f"{pending_clar['query']} ({query.strip()})"
            if extracted_budget > 0 or has_purpose_ans or classify_user_intent(merged_query) == "deep_consultation":
                agent_memory.clear_pending_clarification(session_id)
                agent_memory.flush_on_intent_shift(session_id, "deep_consultation")
                if extracted_budget > 0:
                    agent_memory.set_last_budget(session_id, extracted_budget)
                print(f"\n🎯 [ROUTER TRIAGE] Nối mạch làm rõ: '{merged_query[:80]}' -> Nhóm: [DEEP_CONSULTATION] (Fast-track < 5ms)")
                res: Dict[str, Any] = {
                    "intent": "deep_consultation",
                    "user_query": merged_query,
                }
                if extracted_budget > 0:
                    res["budget_vnd"] = extracted_budget
                return res
            else:
                # Mới trả lời màn hình/phụ kiện nhưng vẫn chưa có ngân sách hay mục đích -> lưu gộp để không mất dữ kiện
                agent_memory.set_pending_clarification(session_id, merged_query)
                print(f"\n🎯 [ROUTER TRIAGE] Cập nhật ngữ cảnh làm rõ: '{merged_query[:80]}' -> Nhóm: [CLARIFICATION_NEEDED]")
                return {"intent": "clarification_needed", "user_query": merged_query}

    # Chỉ fast-track out_of_scope (KHÔNG bỏ qua Semantic Router với clarification_needed để giải quyết đại từ trước!)
    if rule_intent == "out_of_scope":
        agent_memory.flush_on_intent_shift(session_id, rule_intent)
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [OUT_OF_SCOPE] (Fast-track < 5ms)")
        return {"intent": rule_intent}

    if rule_intent == "email_quote":
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [EMAIL_QUOTE]")
        return {"intent": "email_quote"}

    # Fast-track cho câu hỏi chính sách/thông tin cửa hàng AI Build -> đi vào Conversational RAG Agent
    # (cho phép gọi song song cả tool chính sách + tool kho Neo4j nếu câu hỏi gộp 2 ý!).
    if rule_intent == "store_policy":
        agent_memory.flush_on_intent_shift(session_id, "conversational_rag")
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [CONVERSATIONAL_RAG] (Policy + Tool-Use)")
        return {"intent": "conversational_rag", "user_query": query}

    # Fast-track cho lời chào thuần túy rất ngắn (<= 5 từ, không chứa đại từ/linh kiện)
    if rule_intent == "greeting" and len(q_lower.split()) <= 5:
        agent_memory.flush_on_intent_shift(session_id, "greeting")
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [GREETING] (Fast-track < 5ms)")
        return {"intent": "greeting"}

    # =========================================================================
    # TẦNG 2 (CHUẨN AGENTIC GRAPHRAG): LLM Contextual Query Rewriter + Semantic Router
    # Bao quát mọi cách diễn đạt tự nhiên, sửa lỗi chính tả, giải quyết đại từ đa lượt
    # ('con này', 'còn này', 'card đó' -> tên linh kiện thật) trước khi điều hướng.
    # =========================================================================
    from src.services.semantic_router import route_and_rewrite_with_llm

    build_ctx = agent_memory.get_build_context(session_id)
    comp_winner = comp_ctx.get("recommended_winner")
    losing_comps = [c for c in (active_candidates or []) if comp_winner and c != comp_winner]
    conv_context_for_router = conv_context or ""
    if comp_winner:
        conv_context_for_router = (
            f"{conv_context_for_router}\n"
            f"[LINH KIỆN THẮNG CUỘC ĐƯỢC AI KHUYÊN DÙNG Ở LƯỢT SO SÁNH TRƯỚC]: {comp_winner}\n"
            f"(Nếu khách nói 'con tốt hơn', 'linh kiện tốt hơn', 'con đó', 'con này', 'linh kiện vừa gợi ý' -> BẮT BUỘC dùng duy nhất '{comp_winner}', TUYỆT ĐỐI KHÔNG nhắc lại {', '.join(losing_comps) if losing_comps else 'linh kiện còn lại'})."
        ).strip()

    ordered_recent = list(active_candidates or [])
    if comp_winner:
        ordered_recent = [comp_winner] + [c for c in ordered_recent if c != comp_winner]

    sem_res = route_and_rewrite_with_llm(
        query=query,
        conversation_context=conv_context_for_router,
        recent_components=ordered_recent,
        build_context=build_ctx,
    )
    if sem_res:
        sem_intent = sem_res["intent"]
        rewritten_q = sem_res["rewritten_query"]
        extracted = dict(sem_res.get("extracted_entities") or {})

        # Chốt chặn an toàn: nếu rule-based đã nhận diện rõ câu hỏi kiểm tra tương thích (VD: AIO 360mm + M100A, GPU + nguồn W),
        # không cho LLM nhầm sang liệt kê danh mục sản phẩm (component_inquiry).
        if rule_intent == "basic_compatibility" and sem_intent == "component_inquiry":
            sem_intent = "basic_compatibility"

        # Chốt chặn chốt phương án / xuất lại danh sách linh kiện mới của dàn PC đang bàn:
        # tránh nhầm cụm "danh sách linh kiện" sang component_inquiry (liệt kê toàn bộ kho Product)!
        confirm_rebuild_kws = [
            "chốt con này", "chốt phương án", "chốt phương án", "đưa lại danh sách linh kiện",
            "danh sách linh kiện mới", "lên lại danh sách linh kiện", "gửi lại danh sách linh kiện",
            "xuất lại danh sách linh kiện", "lên lại bảng linh kiện", "cập nhật lại cấu hình",
            "cập nhật cấu hình mới", "lên lại cấu hình mới", "đổi sang con này", "lấy con này build",
        ]
        if any(ck in q_lower for ck in confirm_rebuild_kws) and (build_ctx or active_candidates or comp_winner):
            sem_intent = "deep_consultation"
            target_pick = comp_winner or (active_candidates[0] if active_candidates else None)
            if target_pick and target_pick.lower() not in rewritten_q.lower():
                rewritten_q = f"{rewritten_q.strip()} (sử dụng linh kiện: {target_pick})"
                extracted["components"] = [target_pick]

        if sem_intent == "deep_consultation" and comp_winner:
            ref_pronouns = [
                "tốt hơn", "ngon hơn", "mạnh hơn", "đáng mua hơn", "tốt nhất",
                "thắng", "vừa gợi ý", "vừa khuyên", "vừa chọn", "đã chọn", "được gợi ý",
                "con đó", "con này", "cái đó", "cái này", "card đó", "card này",
                "chip đó", "chip này", "linh kiện đó", "linh kiện này", "theo nó", "dùng nó",
            ]
            user_explicitly_named_loser = any(
                lc.lower() in q_lower or any(tok in q_lower for tok in re.findall(r"\b(?:rtx|gtx|rx|i[3579]|ryzen|b\d{3}|z\d{3})[\s-]?\d{3,4}[a-z]*\b", lc.lower()))
                for lc in losing_comps
            )
            if any(rp in q_lower for rp in ref_pronouns) and not user_explicitly_named_loser:
                cleaned_rw = rewritten_q
                for lc in losing_comps:
                    if lc and lc.lower() in cleaned_rw.lower():
                        cleaned_rw = re.sub(re.escape(lc), comp_winner, cleaned_rw, flags=re.IGNORECASE)
                    # Xóa luôn mã ngắn của con thua cuộc nếu LLM viết tắt (vd "RTX 3050" thay vì tên đầy đủ)
                    for short_m in re.findall(r"\b(?:rtx|gtx|rx|i[3579]|ryzen\s*[3579])[\s-]?\d{3,4}[a-z]*\b", lc, flags=re.IGNORECASE):
                        if short_m.lower() not in comp_winner.lower():
                            cleaned_rw = re.sub(re.escape(short_m), "", cleaned_rw, flags=re.IGNORECASE)
                if comp_winner.lower() not in cleaned_rw.lower():
                    cleaned_rw = f"{cleaned_rw.strip()} (sử dụng linh kiện: {comp_winner})"
                rewritten_q = re.sub(r"\s{2,}", " ", cleaned_rw).strip()
                extracted["components"] = [comp_winner]

        # Kế thừa linh kiện từ anchor / candidate pool nếu là câu hỏi so sánh thiếu < 2 ứng viên
        raw_comps = list(extracted.get("components") or [])
        if len(raw_comps) < 2 and sem_intent == "component_comparison":
            anchor = comp_ctx.get("base_component")
            if anchor and anchor not in raw_comps:
                raw_comps.insert(0, anchor)
            for ac in active_candidates:
                if ac not in raw_comps:
                    raw_comps.append(ac)
        extracted["components"] = raw_comps

        # Chốt chặn nhất quán: nếu khách muốn build PC quanh 1 linh kiện cụ thể (VD: "build cho tôi pc có gpu 4070 ti")
        # mà không báo giá, LUÔN đi thẳng deep_consultation để hệ thống tự ước tính ngân sách cân bằng (không lúc hỏi lúc không).
        if sem_intent == "clarification_needed":
            try:
                from src.agents.nodes.deep_lane_nodes import extract_user_build_preferences
                _prefs_check = extract_user_build_preferences(rewritten_q)
                _fixed_check = _prefs_check.get("fixed_components") or {}
                if _fixed_check or extracted.get("components"):
                    sem_intent = "deep_consultation"
                    print(
                        f"🎯 [ROUTER CONSISTENCY] Phát hiện linh kiện cụ thể ({list(_fixed_check.values()) or extracted.get('components')}) "
                        "-> Chuyển thẳng [DEEP_CONSULTATION] (tự động cân đối ngân sách)"
                    )
            except Exception:
                pass

        # Xử lý trạng thái clarification & intent shift (LƯU rewritten_q đã giải quyết đại từ thay vì query thô!)
        if sem_intent == "clarification_needed":
            if not pending_clar or any(k in rewritten_q.lower() for k in ["build", "ráp", "lắp", "cấu hình", "thùng máy", "vga", "gpu", "cpu", "rtx", "rx ", "ryzen", "intel"]):
                agent_memory.set_pending_clarification(session_id, rewritten_q)
        elif sem_intent == "deep_consultation":
            agent_memory.clear_pending_clarification(session_id)

        agent_memory.flush_on_intent_shift(session_id, sem_intent)

        current_meta = dict(state.get("metadata") or {})
        current_meta["original_query"] = query
        current_meta["rewritten_query"] = rewritten_q
        current_meta["router_mode"] = "semantic_llm_v2"
        current_meta["router_confidence"] = sem_res.get("confidence", 0.9)
        current_meta["extracted_entities"] = extracted

        out_state: Dict[str, Any] = {
            "intent": sem_intent,
            "user_query": rewritten_q,
            "metadata": current_meta,
        }
        if extracted.get("budget") and not state.get("budget_vnd"):
            out_state["budget_vnd"] = extracted["budget"]
            agent_memory.set_last_budget(session_id, extracted["budget"])

        print(
            f"\n🧠 [SEMANTIC ROUTER v2] '{query[:55]}' => '{rewritten_q[:65]}' "
            f"-> [{sem_intent.upper()}] (conf={sem_res.get('confidence', 0.9):.2f})"
        )
        return out_state

    # =========================================================================
    # TẦNG 3 (FALLBACK AN TOÀN KHI OFFLINE / MẤT KẾT NỐI LLM): Rule-based Fast-tracks
    # =========================================================================
    rebuild_repair_keywords = [
        "tiến hành sửa", "sửa cho tôi", "sửa lại cấu hình", "sửa cấu hình",
        "sửa lại giúp", "sửa giúp tôi", "tiến hành đi", "sửa hộ tôi",
        "fix lại", "fix cấu hình", "chỉnh lại cấu hình", "sửa lỗi", "sửa lại dàn",
        "nâng cấp lại", "nâng cấp cấu hình", "tối ưu lại", "tối ưu lại cấu hình",
        "thay main", "đổi main", "sửa main", "lệch socket", "amd gắn intel",
        "intel gắn amd", "0 đồng", "không đưa ra được giá", "tổng cộng 0", "chưa tương thích",
        "sửa lại bảng", "sửa lại giá",
        "giữ nguyên cấu hình", "nâng ổ ssd", "nâng ram", "báo lại tổng tiền", "cắt giảm giúp", "cắt giảm xuống",
        "chốt con này", "chốt phương án", "đưa lại danh sách linh kiện", "danh sách linh kiện mới",
        "lên lại danh sách linh kiện", "lên lại bảng linh kiện", "cập nhật lại cấu hình"
    ]
    if rule_intent == "deep_consultation" or any(kw in q_lower for kw in rebuild_repair_keywords):
        agent_memory.clear_pending_clarification(session_id)
        agent_memory.flush_on_intent_shift(session_id, "deep_consultation")
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [DEEP_CONSULTATION] (Rule Fallback)")
        return {"intent": "deep_consultation", "user_query": query}

    if rule_intent == "laptop_consultation":
        agent_memory.flush_on_intent_shift(session_id, rule_intent)
        return {"intent": "laptop_consultation"}

    if rule_intent == "desktop_consultation":
        agent_memory.flush_on_intent_shift(session_id, rule_intent)
        return {"intent": "desktop_consultation"}

    # Fast-track 1: Nếu trong phiên đã có chuỗi so sánh / danh sách linh kiện và người dùng hỏi chốt con tốt nhất hoặc so sánh các ứng viên vừa nêu
    pick_followup_keywords = [
        "cái nào tốt nhất", "con nào tốt nhất", "nào tốt nhất", "tốt nhất",
        "ngon nhất", "đáng mua nhất", "đáng tiền nhất", "tối ưu nhất", "phù hợp nhất",
        "cái nào tốt hơn", "con nào tốt hơn", "nào tốt hơn", "cái nào hơn", "con nào hơn",
        "trong 3 cái trên", "trong các cái trên", "trong những cái trên",
        "trong 3 con trên", "trong các con trên", "trong số trên",
        "nên chọn cái nào", "nên chọn con nào", "nên mua cái nào", "nên mua con nào",
        "nên lấy cái nào", "nên lấy con nào", "chọn cái nào", "chọn con nào",
        "lấy cái nào", "lấy con nào", "chốt con nào", "chốt cái nào", "chốt 1 con", "chọn 1 con",
        "chốt đơn", "chốt hạ", "chọn giúp", "chốt giúp", "chốt hộ", "chọn hộ",
        "vừa nêu", "vừa rồi", "các cái trên", "những cái trên", "các con trên", "những con trên",
        "so sánh 3", "so sánh các", "so sánh những", "so sánh với cái vừa nêu"
    ]
    if active_candidates and any(kw in q_lower for kw in pick_followup_keywords):
        current_meta = dict(state.get("metadata") or {})
        current_meta["extracted_entities"] = {
            "components": list(active_candidates),
            "workload": query
        }
        return {
            "intent": "component_comparison",
            "metadata": current_meta
        }

    # Fast-track 2: Chuỗi so sánh nối tiếp ("Thế còn so với RTX 3060", "Còn RX 7600 thì sao", "so với con ban đầu", "Thế nếu so con 4060 đó với RTX 4060 Ti...")
    seq_compare_patterns = [
        "thế còn so với", "thế nếu so", "nếu so", "so con", "so với", "còn so với", "thế còn", "còn với", "so vs", "còn con này", "còn card này", "con ban đầu", "so với con", "so sánh với"
    ]
    if (comp_ctx.get("base_component") or len(active_candidates) >= 1) and any(kw in q_lower for kw in seq_compare_patterns):
        if not any(k in q_lower for k in ["bảo hành", "đổi trả", "trả góp", "lỗi", "hỏng", "sự cố", "không lên"]):
            cleaned_q = re.sub(r"^(?:thế\s+)?(?:nếu\s+)?(?:còn\s+)?(?:so\s+)?(?:với|vs|con\s+[a-z0-9\s]+với)\s+", "", query, flags=re.IGNORECASE).strip()
            cleaned_q = re.sub(r"\s*(?:thì\s+sao|thế\s+nào|hơn|nhỉ|ạ|\?)\s*$", "", cleaned_q, flags=re.IGNORECASE).strip()
            extracted_c = [cleaned_q] if len(cleaned_q) >= 3 else []
            base = comp_ctx.get("base_component") or (active_candidates[0] if active_candidates else None)
            if base and base not in extracted_c:
                extracted_c.insert(0, base)
            current_meta = dict(state.get("metadata") or {})
            current_meta["extracted_entities"] = {
                "components": extracted_c,
                "workload": query
            }
            return {
                "intent": "component_comparison",
                "metadata": current_meta
            }

    if rule_intent in ("basic_compatibility", "troubleshoot", "upgrade_consultation", "clarification_needed"):
        if rule_intent == "clarification_needed":
            # Nếu phiên đã có cấu hình & ngân sách từ lượt trước (VD: "cũng với điều kiện như vậy cho bộ cấu hình khác"),
            # KHÔNG hỏi lại 3 câu làm rõ mà kế thừa ngân sách cũ để build phương án khác!
            saved_b = agent_memory.get_last_budget(session_id)
            if saved_b and saved_b > 0 and build_ctx_early:
                print(f"\n🎯 [ROUTER TRIAGE] Kế thừa ngân sách {saved_b:,} từ phiên trước -> [DEEP_CONSULTATION]")
                return {"intent": "deep_consultation", "user_query": query, "budget_vnd": saved_b}
            # Nếu khách đã chỉ định linh kiện cụ thể (VD: GPU 4070 Ti, CPU i5-13400F) dù chưa báo giá -> đi thẳng deep_consultation
            try:
                from src.agents.nodes.deep_lane_nodes import extract_user_build_preferences
                if extract_user_build_preferences(query).get("fixed_components"):
                    return {"intent": "deep_consultation", "user_query": query}
            except Exception:
                pass
            agent_memory.set_pending_clarification(session_id, query)
        else:
            agent_memory.flush_on_intent_shift(session_id, rule_intent)
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [{rule_intent.upper()}] (Rule Fallback < 5ms)")
        return {"intent": rule_intent}

    if rule_intent == "component_inquiry":
        agent_memory.flush_on_intent_shift(session_id, rule_intent)
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [COMPONENT_INQUIRY] (Fast-track < 5ms)")
        return {"intent": "component_inquiry"}

    if rule_intent == "store_policy":
        agent_memory.flush_on_intent_shift(session_id, rule_intent)
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [STORE_POLICY] (Fast-track < 5ms)")
        return {"intent": "store_policy"}

    if rule_intent == "greeting":
        agent_memory.flush_on_intent_shift(session_id, rule_intent)
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [GREETING] (Fast-track < 5ms)")
        return {"intent": "greeting"}

    from src.agents.definition import get_default_llm
    llm = get_default_llm()
    router_res = classify_user_intent_with_llm(
        query,
        llm=llm,
        return_details=True,
        conversation_context=conv_context
    )
    if isinstance(router_res, dict):
        final_intent = router_res.get("intent", "general_qa")
        if final_intent == "clarification_needed":
            try:
                from src.agents.nodes.deep_lane_nodes import extract_user_build_preferences
                if (extract_user_build_preferences(query) or {}).get("fixed_components"):
                    final_intent = "deep_consultation"
            except Exception:
                pass
        # Xóa sạch ngữ cảnh so sánh nếu chuyển đổi chủ đề (Intent Shift)
        agent_memory.flush_on_intent_shift(session_id, final_intent)

        current_meta = dict(state.get("metadata") or {})
        extracted = router_res.get("extracted_entities", {})
        # Lọc bỏ các từ vô nghĩa hoặc dummy nếu router trích xuất nhầm
        noise = {"linh kiện", "sản phẩm", "cái nào", "con nào", "cái", "con", "none", "", "linh kien", "san pham"}
        raw_comps = [c for c in extracted.get("components", []) if str(c).lower().strip() not in noise]

        # Nếu là câu hỏi tiếp nối / so sánh / chọn lựa mà chưa đủ 2 linh kiện -> tự động kế thừa từ anchor / candidate pool
        if len(raw_comps) < 2 and final_intent == "component_comparison":
            anchor = comp_ctx.get("base_component")
            if anchor and anchor not in raw_comps:
                raw_comps.insert(0, anchor)
            elif active_candidates:
                for ac in active_candidates:
                    if ac not in raw_comps:
                        raw_comps.append(ac)

        extracted["components"] = raw_comps
        current_meta["extracted_entities"] = extracted
        print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [{final_intent.upper()}]")
        return {
            "intent": final_intent,
            "metadata": current_meta
        }

    final_intent = router_res
    agent_memory.flush_on_intent_shift(session_id, final_intent)
    print(f"\n🎯 [ROUTER TRIAGE] Câu hỏi: '{query[:70]}' -> Nhóm: [{final_intent.upper()}]")
    return {"intent": final_intent}



def route_hybrid_intent(state: PCBuildState) -> str:
    """Điều hướng luồng theo intent của người dùng."""
    return state.get("intent", "deep_consultation")

