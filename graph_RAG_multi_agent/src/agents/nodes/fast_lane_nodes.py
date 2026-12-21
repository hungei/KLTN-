"""Fast Lane and Hybrid Integration Nodes."""
from __future__ import annotations

import re
import os
from typing import Dict, Any, List, Optional

from src.database.cypher_queries import (
    neo4j_db,
    get_component_by_name,
    get_components_by_category,
    search_components_by_review_vector,
    search_components_catalog,
    normalize_model_spacing,
    CATEGORY_ALIASES,
    validate_pc_build_rules,
    check_mainboard_case_compatibility,
    check_cooler_case_compatibility,
    check_cpu_gpu_bottleneck,
    calculate_cpu_performance_index,
    calculate_gpu_workload_capability,
    search_laptops_catalog,
    search_desktop_catalog,
)
from src.services.store_knowledge import (
    search_store_policy,
    diagnose_hardware_symptom,
)
from src.agents.nodes.state import PCBuildState
from src.agents.nodes.helpers import _get_comp_price, _calculate_total_price, parse_vietnamese_budget
from src.agents.nodes.deep_lane_nodes import (
    node_analyze_workload,
    node_parallel_propose,
    node_critic_debate,
    node_refiner_adjust,
    node_finalize_verdict,
)


def node_troubleshoot_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2A (Troubleshoot & Diagnosis):
    Sử dụng LLM chuyên sâu kết hợp cơ sở tri thức kỹ thuật để suy luận logic,
    cô lập nguyên nhân và hướng dẫn xử lý sự cố phần cứng/phần mềm từng bước.
    """
    query = state.get("user_query", "")
    session_id = state.get("session_id", "default_user")

    from src.agents.memory import agent_memory
    from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm

    conv_context = agent_memory.get_conversation_context_str(session_id=session_id, limit=4)
    diag_ref = diagnose_hardware_symptom(query)

    llm = get_direct_fast_llm()
    llm_diag_text = None

    if llm:
        try:
            system_prompt = (
                "Bạn là kỹ thuật viên hỗ trợ phần cứng PC thân thiện của TechShop.\n"
                "Nhiệm vụ: Chẩn đoán nguyên nhân và hướng dẫn người dùng phổ thông tự kiểm tra lỗi NGẮN GỌN, DỄ HIỂU, DỄ LÀM THEO.\n\n"
                "QUY TẮC BẮT BUỘC:\n"
                "- Mở đầu nhẹ nhàng 1 câu trấn an ('Dạ bạn bình tĩnh nhé, lỗi này khá phổ biến và mình kiểm tra nhanh theo các bước sau:').\n"
                "- Tổng độ dài TỐI ĐA khoảng 150–180 từ, KHÔNG viết dài dòng hàn lâm, KHÔNG dùng chữ 'Triệu chứng ghi nhận'.\n"
                "- Trình bày đúng 3 phần ngắn:\n"
                "  1. **Nguyên nhân thường gặp** (2–3 gạch đầu dòng ngắn gọn, dễ hiểu).\n"
                "  2. **Các bước tự kiểm tra nhanh** (3–4 bước đánh số, từ thao tác dễ nhất như kiểm tra dây cáp/nguồn/driver/DDU/vệ sinh quạt cho đến kiểm tra linh kiện).\n"
                "  3. **Lưu ý nhỏ** (1 câu nhắc rút điện trước khi mở máy hoặc mang qua TechShop kiểm tra miễn phí nếu chưa hết lỗi)."
            )

            prompt_parts = []
            if conv_context:
                prompt_parts.append(f"[LỊCH SỬ TRAO ĐỔI TRƯỚC ĐÓ]:\n{conv_context}")
            if diag_ref:
                prompt_parts.append(f"[TRI THỨC THAM KHẢO VỀ TRIỆU CHỨNG]:\nSymptom: {diag_ref.get('symptom')}\nCauses: {diag_ref.get('causes')}\nDefault Steps: {diag_ref.get('diagnostic_steps')}")
            prompt_parts.append(f"[MÔ TẢ SỰ CỐ CỦA KHÁCH HÀNG]:\n{query}")

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "\n\n".join(prompt_parts)}
            ]

            resp = llm.call(messages)
            if resp and len(resp.strip()) > 50:
                llm_diag_text = resp.strip()
        except Exception as e:
            print(f"[node_troubleshoot_handler] LLM reasoning error: {e}")

    if llm_diag_text:
        res_diag = dict(diag_ref) if diag_ref else {}
        res_diag["llm_analysis"] = llm_diag_text
        if "causes" not in res_diag:
            res_diag["causes"] = [
                "Cắm nhầm cổng xuất hình HDMI/DisplayPort lên Mainboard thay vì Card đồ họa rời (GPU)",
                "Chân tiếp xúc RAM hoặc khe cắm PCIe card đồ họa bị lỏng, bám bụi"
            ]
        if "diagnostic_steps" not in res_diag:
            res_diag["diagnostic_steps"] = [
                "1. Kiểm tra vị trí cắm dây cáp HDMI/DP ở mặt sau thùng máy, cắm vào cổng của Card rời.",
                "2. Tháo và vệ sinh chân thanh RAM bằng gôm tẩy, cắm lại chặt vào khe 2 và 4."
            ]
        return {
            "diagnostic_result": res_diag,
            "execution_route": "langgraph_troubleshoot"
        }

    # Fallback tri thức tĩnh nếu LLM gặp sự cố
    diag = diag_ref or {
        "symptom": "Sự cố phần cứng / phần mềm cần cô lập nguyên nhân",
        "causes": [
            "Cắm lỏng dây nguồn hoặc cáp tín hiệu HDMI/DisplayPort",
            "Chân tiếp xúc RAM/VGA bám bụi sau thời gian sử dụng",
            "Xung đột driver card đồ họa hoặc thiết lập BIOS chưa tối ưu"
        ],
        "diagnostic_steps": [
            "1. Tắt máy, rút nguồn điện và kiểm tra lại toàn bộ giắc cắm cáp phía sau case.",
            "2. Tháo và cắm lại chặt thanh RAM vào khe 2 và 4.",
            "3. Kiểm tra xem màn hình đang cắm đúng vào cổng của card đồ họa rời (GPU) hay chưa.",
            "4. Nếu máy vẫn không lên hình, hãy liên hệ Hotline kỹ thuật để được hỗ trợ đo dòng trực tiếp."
        ],
        "severity": "Medium"
    }

    return {
        "diagnostic_result": diag,
        "execution_route": "langgraph_troubleshoot"
    }


def _extract_build_slots(query: str, state: PCBuildState) -> Dict[str, Any]:
    """
    Tầng 1 (Structured Component Extraction):
    Trích xuất toàn bộ linh kiện khách nêu vào 1 cấu trúc chuẩn `BuildSlots`
    (CPU, Mainboard, RAM, GPU, Storage, PSU, Cooler, Case + raw_psu_wattage)
    bằng cách kết hợp Neo4j Graph Match + Semantic Router entities + Regex tổng quát.
    Hoàn toàn KHÔNG có nhánh hardcode theo từng mã sản phẩm.
    """
    import re as _re

    query_lower = (query or "").lower()
    slots: Dict[str, Optional[str]] = {
        "CPU": None,
        "Mainboard": None,
        "RAM": None,
        "GPU": None,
        "Storage": None,
        "PSU": None,
        "Cooler": None,
        "Case": None,
    }

    # 1.1 Khớp trực tiếp tên/model sản phẩm thật từ Neo4j
    try:
        match_query = """
        MATCH (n)
        WHERE (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:Storage OR n:PSU OR n:Cooler OR n:Case)
          AND (toLower($q) CONTAINS toLower(coalesce(n.name, ''))
           OR (n.model IS NOT NULL AND size(trim(n.model)) >= 4 AND toLower($q) CONTAINS toLower(n.model)))
        RETURN labels(n)[0] AS category, n.name AS name
        LIMIT 12
        """
        for r in (neo4j_db.execute_query(match_query, {"q": query}) or []):
            cat = r.get("category")
            if cat in slots and not slots[cat]:
                slots[cat] = r.get("name")
    except Exception:
        pass

    # 1.2 Bổ sung từ entities.components của Semantic Router
    meta_comps = state.get("metadata", {}).get("extracted_entities", {}).get("components", []) or []
    if isinstance(meta_comps, list):
        for c_raw in meta_comps:
            clean_raw = str(c_raw or "").replace("**", "").replace("*", "").replace("`", "").strip()
            if len(clean_raw) < 2:
                continue
            sub = get_component_by_name(clean_raw)
            if sub and sub.get("category") in slots and not slots[sub["category"]]:
                slots[sub["category"]] = sub.get("name")

    # 1.3 Fallback Regex tổng quát (cho tên linh kiện viết tắt hoặc linh kiện ngoài kho)
    if not slots["CPU"]:
        c_m = _re.search(
            r"\b(ryzen\s*[3579]\s*\d{4}\w*|core\s*ultra\s*\d+\s*\d*\w*|i[3579][ -]?\d{4,5}\w*)\b",
            query,
            _re.IGNORECASE,
        )
        if c_m:
            slots["CPU"] = c_m.group(1).strip()

    if not slots["Mainboard"]:
        m_m = _re.search(
            r"\b(?:mainboard|main|bo mạch chủ)?\s*([abhxz]\d{3}[a-z0-9\-\/]*)\b",
            query,
            _re.IGNORECASE,
        )
        if m_m:
            cand = m_m.group(1).strip()
            if not cand.lower().startswith(("rtx", "gtx", "rx")):
                slots["Mainboard"] = cand

    if not slots["GPU"]:
        g_m = _re.search(
            r"\b((?:rtx|gtx)\s*\d{4}(?:\s*(?:ti|super))?(?:\s*\d+gb)?|rx\s*\d{4}(?:\s*(?:xt|xtx|gre))?|arc\s*[ab]\d{3})\b",
            query,
            _re.IGNORECASE,
        )
        if g_m:
            slots["GPU"] = g_m.group(1).strip().upper()

    if not slots["RAM"]:
        r_m = _re.search(r"\b(?:ram\s*)?(\d+\s*gb\s*ddr[45]|ddr[45](?:\s*\d+\s*gb)?)\b", query, _re.IGNORECASE)
        if r_m:
            slots["RAM"] = r_m.group(1).strip().upper()

    if not slots["Storage"]:
        s_m = _re.search(r"\b(ssd\s*[^\n,;]{2,30}|nvme\s*[^\n,;]{2,25}|\d+\s*(?:gb|tb)\s*(?:nvme|ssd|hdd))\b", query, _re.IGNORECASE)
        if s_m:
            slots["Storage"] = s_m.group(1).strip()

    raw_psu_w: Optional[int] = None
    p_m = _re.search(r"(?:nguồn|nguốn|psu|power)?\s*(\d{3,4})\s*(?:w|watt)\b", query_lower)
    if p_m:
        w_val = int(p_m.group(1))
        if 250 <= w_val <= 2000:
            raw_psu_w = w_val
            if not slots["PSU"]:
                slots["PSU"] = f"Nguồn {w_val}W"

    if not slots["Cooler"]:
        cl_m = _re.search(
            r"\b(aio\s*(?:240|280|360)\w*|tản\s*(?:nước|khí)\s*[^\n,;]{2,30}|assassin\s*(?:iv|4|x\d+)|peerless\s*assassin[^\n,;]{0,15}|ak\d{3}|ag\d{3})\b",
            query,
            _re.IGNORECASE,
        )
        if cl_m:
            slots["Cooler"] = cl_m.group(1).strip()

    if not slots["Case"]:
        cs_m = _re.search(r"\b(?:case|vỏ\s*case|vỏ|thùng\s*máy)\s+([a-z0-9][a-z0-9\-\s]{2,28})\b", query, _re.IGNORECASE)
        if cs_m:
            slots["Case"] = cs_m.group(1).strip()

    # 1.4 Kế thừa ngữ cảnh phiên CHỈ khi câu hiện tại nêu < 2 linh kiện (VD: "con này lắp nguồn 650W đủ không?")
    explicit_count = sum(1 for v in slots.values() if v)
    if explicit_count < 2:
        try:
            from src.agents.memory import agent_memory as _am_c
            sess_id = state.get("session_id", "default_user")
            for rc in (_am_c.get_recent_components(sess_id) or [])[:3]:
                sub = get_component_by_name(str(rc))
                if sub and sub.get("category") in slots and not slots[sub["category"]]:
                    slots[sub["category"]] = sub.get("name")
        except Exception:
            pass

    return {"slots": slots, "raw_psu_w": raw_psu_w}


def node_basic_compatibility_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2B (Unified Neuro-Symbolic Compatibility & Build Auditor):
    Kiến trúc 3 tầng thống nhất (không hardcode, hoạt động đồng nhất cho cả 2 linh kiện lẻ lẫn bộ 8 món bất kỳ):
      - Tầng 1: Trích xuất có cấu trúc `BuildSlots` (Neo4j Graph + Semantic Router + Regex tổng quát).
      - Tầng 2: Kiểm định luật cứng bằng Đồ thị Tri thức Neo4j (`validate_pc_build_rules`) + luật vật lý/điện năng.
      - Tầng 3: Fast LLM Engineering Review tổng hợp kết quả Neo4j + đánh giá cân bằng/nghẽn cổ chai/VRM & đề xuất tối ưu.
    """
    import re as _re

    query = state.get("user_query", "")
    query_lower = query.lower()

    # ── TẦNG 1: STRUCTURED COMPONENT EXTRACTION ──────────────────────────────
    extracted = _extract_build_slots(query, state)
    slots: Dict[str, Optional[str]] = extracted["slots"]
    raw_psu_w: Optional[int] = extracted["raw_psu_w"]

    detected_items = {k: v for k, v in slots.items() if v}

    # Kiểm tra đặc thù CPU dòng F (không có iGPU) khi khách hỏi chạy không cần VGA rời
    asks_no_gpu = any(
        kw in query_lower
        for kw in ["không có card", "không card", "không có vga", "không có gpu", "không cắm card", "chưa có card", "không cần card"]
    )
    cpu_val = slots.get("CPU") or ""
    is_f_series_cpu = bool(_re.search(r"\b(?:i[3579][ -]?\d{4,5}k?f|ryzen\s*[3579]\s*\d{4}f)\b", cpu_val, _re.IGNORECASE))

    if len(detected_items) < 2 and not (is_f_series_cpu and asks_no_gpu):
        try:
            from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
            from src.agents.memory import agent_memory as _am_c2
            llm_compat = get_direct_fast_llm()
            if llm_compat:
                sess_id = state.get("session_id", "default_user")
                conv_ctx = _am_c2.get_conversation_context_str(sess_id, limit=4)
                prompt = (
                    f"Bạn là kỹ sư phần cứng PC chuyên sâu của AI Build.\n"
                    f"Ngữ cảnh hội thoại gần nhất:\n{conv_ctx or '(Chưa có)'}\n\n"
                    f"Câu hỏi kiểm tra tương thích của khách: '{query}'\n\n"
                    f"Hãy trả lời ngắn gọn, rõ ràng, chính xác bằng tiếng Việt (có kết luận ✅ Tương thích / ⚠️ Cần lưu ý / ❌ Không tương thích và giải thích lý do kỹ thuật cụ thể)."
                )
                llm_ans = str(llm_compat.call([{"role": "user", "content": prompt}])).strip()
                if llm_ans and len(llm_ans) > 20:
                    return {
                        "compatibility_result": {
                            "is_compatible": True,
                            "status": "LLM_CONTEXT",
                            "passed_rules": [],
                            "failed_rules": [],
                            "warnings": [],
                            "details": {},
                            "llm_analysis": llm_ans,
                        },
                        "execution_route": "langgraph_compatibility_llm_context",
                    }
        except Exception as _ce:
            print(f"[node_basic_compatibility_handler] Contextual LLM fallback warning: {_ce}")

        return {
            "compatibility_result": {
                "is_compatible": False,
                "status": "UNVERIFIED",
                "passed_rules": [],
                "failed_rules": [],
                "warnings": [
                    "Hệ thống cần ít nhất 2 linh kiện cụ thể (ví dụ: CPU và Mainboard, GPU và Nguồn, hoặc danh sách 4–8 linh kiện) để kiểm tra tương thích.",
                    "Bạn vui lòng nêu rõ tên các linh kiện bạn đang quan tâm nhé!"
                ],
                "details": {}
            },
            "execution_route": "langgraph_basic_compatibility"
        }

    # ── TẦNG 2: SYMBOLIC VERIFICATION (NEO4J KNOWLEDGE GRAPH) ────────────────
    compat_res = validate_pc_build_rules(
        cpu_name=slots.get("CPU"),
        main_name=slots.get("Mainboard"),
        ram_name=slots.get("RAM"),
        gpu_name=slots.get("GPU"),
        psu_name=slots.get("PSU"),
        cooler_name=slots.get("Cooler"),
        case_name=slots.get("Case"),
    )

    failed_rules = list(compat_res.get("failed_rules") or [])
    warnings = list(compat_res.get("warnings") or [])
    passed_rules = list(compat_res.get("passed_rules") or [])
    details = dict(compat_res.get("details") or {})

    # Luật tất định iGPU cho CPU hậu tố F không có VGA rời
    if is_f_series_cpu and asks_no_gpu and not slots.get("GPU"):
        failed_rules.insert(
            0,
            f"❌ CPU {cpu_val} thuộc dòng hậu tố 'F' đã bị lược bỏ nhân đồ họa tích hợp (iGPU) — bắt buộc phải có card màn hình rời (VGA) mới xuất được hình."
        )

    # Luật tất định kiểm tra công suất nguồn khi khách nhập số Watt thô (VD: "Nguồn 550W") chưa có node PSU cụ thể trong Neo4j
    has_psu_rule_checked = any("nguồn" in (r or "").lower() or "psu" in (r or "").lower() for r in (failed_rules + passed_rules + warnings))
    if raw_psu_w and (slots.get("GPU") or slots.get("CPU")) and not has_psu_rule_checked:
        gpu_tdp, gpu_rec_psu, cpu_tdp = 0, 0, 65
        if slots.get("GPU"):
            g_node = get_component_by_name(slots["GPU"])
            if g_node:
                gpu_tdp = int(g_node.get("tdp_w") or 0)
                gpu_rec_psu = int(g_node.get("recommended_psu_w") or 0)
            if gpu_tdp == 0:
                gl = slots["GPU"].lower()
                if any(k in gl for k in ["4090", "5090"]): gpu_tdp, gpu_rec_psu = 450, 850
                elif any(k in gl for k in ["4080", "7900 xtx", "5080"]): gpu_tdp, gpu_rec_psu = 320, 750
                elif any(k in gl for k in ["4070 ti", "4070 super", "7900 xt", "3080"]): gpu_tdp, gpu_rec_psu = 240, 700
                elif any(k in gl for k in ["4070", "7800 xt", "7700 xt", "3070"]): gpu_tdp, gpu_rec_psu = 200, 650
                elif any(k in gl for k in ["4060 ti", "6750", "6700", "3060 ti"]): gpu_tdp, gpu_rec_psu = 165, 550
                elif any(k in gl for k in ["4060", "3060", "7600", "6600"]): gpu_tdp, gpu_rec_psu = 135, 550
                elif any(k in gl for k in ["3050", "1660", "1650"]): gpu_tdp, gpu_rec_psu = 115, 450
        if slots.get("CPU"):
            c_node = get_component_by_name(slots["CPU"])
            if c_node and int(c_node.get("tdp_w") or 0) > 0:
                cpu_tdp = int(c_node["tdp_w"])
            elif any(k in (slots["CPU"] or "").lower() for k in ["i9", "14900", "13900", "7950", "9950"]):
                cpu_tdp = 200
            elif any(k in (slots["CPU"] or "").lower() for k in ["i7", "14700", "13700", "14600k", "13600k", "7900"]):
                cpu_tdp = 150
        est_load = gpu_tdp + cpu_tdp + 100
        safe_psu = max(gpu_rec_psu, int(((est_load * 1.25) + 49) // 50 * 50))
        if raw_psu_w >= safe_psu:
            passed_rules.append(f"✅ Công suất nguồn {raw_psu_w}W đáp ứng dư dả (tổng tải ước tính ~{est_load}W, khuyến nghị từ {safe_psu}W).")
        elif raw_psu_w >= est_load + 50:
            warnings.append(f"⚠️ Nguồn {raw_psu_w}W chạy sát ngưỡng tải (~{est_load}W, khuyến nghị an toàn từ {safe_psu}W trở lên).")
        else:
            failed_rules.append(f"❌ Nguồn {raw_psu_w}W KHÔNG ĐỦ công suất (tổng tải ước tính ~{est_load}W, yêu cầu tối thiểu {safe_psu}W).")

    compat_res["failed_rules"] = failed_rules
    compat_res["warnings"] = warnings
    compat_res["passed_rules"] = passed_rules
    compat_res["is_compatible"] = len(failed_rules) == 0 and (len(passed_rules) > 0 or len(detected_items) >= 2)
    compat_res["details"] = details

    # ── TẦNG 3: NEURAL ENGINEERING REVIEW (FAST LLM TRÊN GROUND TRUTH NEO4J) ─
    try:
        from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
        llm_auditor = get_direct_fast_llm()
        if llm_auditor:
            parts_lines = "\n".join(f"- **{k}:** {v}" for k, v in detected_items.items())
            failed_txt = "\n".join(f"- {f}" for f in failed_rules) if failed_rules else "(Không phát hiện lỗi xung đột cứng)"
            warn_txt = "\n".join(f"- {w}" for w in warnings) if warnings else "(Không có cảnh báo)"
            passed_txt = "\n".join(f"- {p}" for p in passed_rules) if passed_rules else "(Chưa có dữ liệu đầy đủ trong đồ thị cho tất cả món)"
            is_full_build = len(detected_items) >= 3

            audit_prompt = f"""Bạn là Kỹ sư Kiểm định Phần cứng PC của AI Build (hệ thống Neuro-Symbolic kết hợp Neo4j Knowledge Graph).
Khách hàng hỏi: "{query}"

[1. CÁC LINH KIỆN NHẬN DIỆN ĐƯỢC ({len(detected_items)} món)]
{parts_lines}

[2. KẾT QUẢ KIỂM ĐỊNH TẤT ĐỊNH TỪ NEO4J KNOWLEDGE GRAPH — BẮT BUỘC TUÂN THỦ 100%, KHÔNG ĐƯỢC MÂU THUẪN]
- Lỗi xung đột cứng (Failed Rules):
{failed_txt}
- Cảnh báo (Warnings):
{warn_txt}
- Tiêu chí đạt chuẩn (Passed Rules):
{passed_txt}

YÊU CẦU TRẢ LỜI (tiếng Việt, rõ ràng, súc tích, thực tế):
1. Mở đầu bằng **Kết luận tổng quan**: `❌ KHÔNG TƯƠNG THÍCH` (nếu có bất kỳ lỗi xung đột cứng nào) hoặc `⚠️ LẮP ĐƯỢC NHƯNG CHƯA TỐI ƯU` (nếu có bất hợp lý về cân bằng/VRM/nguồn) hoặc `✅ TƯƠNG THÍCH & HỢP LÝ`.
2. **Kiểm định tương thích phần cứng (Neo4j):** Trình bày rõ từng điểm lỗi / đạt dựa đúng dữ liệu ở mục [2]. Tuyệt đối không phủ nhận lỗi mà Neo4j đã bắt được.
{"3. **Đánh giá độ hợp lý & cân bằng dàn máy:** Phân tích nhanh 3 góc độ: (a) Cân bằng CPU–GPU (có nghẽn cổ chai không), (b) Mainboard VRM vs CPU (VD: H610/A520 kéo chip K/i7/i9), (c) Tản nhiệt & Nguồn PSU & RAM. Sau đó đưa ra **Đề xuất thay thế ngắn gọn** cho những món chưa hợp lý (nếu có)." if is_full_build else "3. **Giải thích kỹ thuật & Đề xuất ngắn gọn:** Nêu rõ lý do kỹ thuật và gợi ý phương án xử lý tốt nhất (tối đa 4-5 dòng)."}
Không lặp lại nguyên văn prompt, không đưa link /admin."""

            llm_review = str(llm_auditor.call([{"role": "user", "content": audit_prompt}])).strip()
            if llm_review and len(llm_review) > 40:
                compat_res["llm_analysis"] = llm_review
    except Exception as _ae:
        print(f"[node_basic_compatibility_handler] Stage-3 LLM review fallback: {_ae}")

    return {
        "compatibility_result": compat_res,
        "execution_route": "langgraph_basic_compatibility",
    }


def node_greeting_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2E (Greeting & Capabilities):
    Chào hỏi lịch sự, giải thích rõ năng lực hỗ trợ mà không ép cấu hình 8 món.
    """
    greeting_text = (
        "Xin chào! Tôi là **PC Advisor Assistant** – trợ lý trí tuệ nhân tạo chuyên sâu về phần cứng máy tính và tối ưu hóa hệ thống của TechShop.\n\n"
        "Tôi có thể hỗ trợ bạn trực tiếp các yêu cầu sau:\n\n"
        "1. 🧠 **Tư vấn Build trọn bộ dàn PC:** Đề xuất cấu hình tối ưu hiệu năng/chi phí (P/P) theo tầm giá và công việc (Gaming 1080p/2K/4K, Đồ họa Render, AI/Deep Learning, Văn phòng).\n"
        "2. 🚀 **Nâng cấp linh kiện lẻ:** Tư vấn nâng cấp card đồ họa (VGA), CPU, RAM hoặc SSD tương thích với cấu hình bạn đang dùng mà không cần đổi cả dàn máy.\n"
        "3. 🔍 **Tra cứu thông số & Giá linh kiện:** Tra cứu thông số kỹ thuật, giá niêm yết và đánh giá ưu nhược điểm của bất kỳ linh kiện nào trong hệ sinh thái sản phẩm chính hãng của TechShop.\n"
        "4. ⚖️ **So sánh 2 linh kiện:** So sánh trực quan thông số, sức mạnh và P/P giữa 2 sản phẩm (ví dụ: *'So sánh RTX 4060 và RX 7600'*).\n"
        "5. ⚙️ **Kiểm tra tương thích phần cứng:** Kiểm tra Socket, chuẩn RAM DDR4/DDR5, công suất nguồn PSU theo tiêu chuẩn kỹ thuật phần cứng.\n"
        "6. 🛠️ **Bắt bệnh & Chẩn đoán sự cố:** Hướng dẫn xử lý máy không lên hình, sập nguồn, quá nhiệt, màn hình xanh BSOD.\n"
        "7. 🏢 **Chính sách cửa hàng:** Tra cứu giờ mở cửa, chính sách bảo hành 1 đổi 1, đổi trả, trả góp 0% và giao hàng.\n\n"
        "👉 **Bạn cần mình hỗ trợ cụ thể vấn đề nào? Hãy nhập câu hỏi bên dưới nhé!**"
    )
    return {
        "greeting_result": greeting_text,
        "execution_route": "langgraph_greeting"
    }


def node_security_guardrail(state: PCBuildState) -> Dict[str, Any]:
    """
    Node Security Guardrail:
    Chặn các câu hỏi tấn công bảo mật (SQL/Cypher Injection, Prompt Injection, Jailbreak,
    truy xuất CSDL/thông tin cá nhân/mật khẩu người dùng khác, rò rỉ .env/API key).
    """
    from src.services.security_guard import build_security_refusal
    meta = state.get("metadata") or {}
    category = meta.get("security_category", "general")
    refusal = build_security_refusal(category)
    return {
        "final_output": refusal,
        "intent": "security_block",
        "execution_route": f"security_guardrail_{category}",
    }


def node_out_of_scope_guardrail(state: PCBuildState) -> Dict[str, Any]:
    """
    Node Out-of-Scope Guardrail:
    Khi nhận diện các chủ đề ngoài phạm vi chuyên môn:
    - Nếu là Server / Xeon / ECC Registered / Macbook / iPhone: Phản hồi rõ AI Build chuyên về hệ sinh thái PC linh kiện phổ thông, không kinh doanh máy chủ chuyên dụng hoặc linh kiện Apple.
    - Nếu là chủ đề đời sống (du lịch, ẩm thực, xe cộ, thời trang): Từ chối lịch sự, nêu rõ phạm vi hỗ trợ PC.
    """
    query = state.get("user_query", "")
    q_low = query.lower()

    if any(k in q_low for k in ["ram ecc", "ecc registered", "ram server", "xeon", "máy chủ", "server"]):
        out_of_scope_text = (
            "Dạ chào bạn! Hiện tại **AI Build** chuyên sâu về hệ sinh thái **máy tính để bàn (PC gaming, đồ họa, văn phòng)** và linh kiện phần cứng phổ thông (Core i / Ryzen / RTX / Radeon).\n\n"
            "Cửa hàng **chưa kinh doanh dòng máy chủ chuyên dụng (Server)** cũng như các linh kiện máy chủ như CPU Intel Xeon hay RAM ECC Registered.\n\n"
            "Nếu bạn có nhu cầu xây dựng cấu hình máy trạm Workstation hoặc PC đa nhiệm chạy giả lập, render đồ họa bằng linh kiện dân dụng cao cấp, bạn cứ chia sẻ mức ngân sách để mình hỗ trợ tư vấn phương án tối ưu nhất nhé!"
        )
    elif any(k in q_low for k in ["macbook", "pin macbook", "sạc macbook", "iphone", "ipad", "apple"]):
        out_of_scope_text = (
            "Dạ chào bạn! Hiện tại **AI Build** tập trung vào **máy tính để bàn (PC)** và các dòng laptop Windows phổ thông. Cửa hàng chưa hỗ trợ thay thế linh kiện, pin sạc hoặc sửa chữa chuyên biệt cho các thiết bị của Apple (MacBook, iPhone, iPad).\n\n"
            "Bạn có thể liên hệ các trung tâm bảo hành ủy quyền của Apple (AASP) để được hỗ trợ linh kiện chính hãng tốt nhất nhé. Nếu bạn cần tư vấn bất kỳ cấu hình PC hay phụ kiện máy tính nào, mình luôn sẵn sàng hỗ trợ!"
        )
    else:
        out_of_scope_text = (
            "Dạ chào bạn! Mình là **AI Build Advisor** – trợ lý tư vấn chuyên sâu về phần cứng máy tính và giải pháp build PC của **AI Build**.\n\n"
            "Câu hỏi của bạn hiện nằm ngoài phạm vi chuyên môn của mình (mình chưa hỗ trợ các chủ đề về đời sống, du lịch, thời trang, ẩm thực, xe cộ hay tài chính ngoài máy tính).\n\n"
            "Bạn có thể hỏi mình bất kỳ thông tin nào về **tư vấn build PC, nâng cấp linh kiện (CPU, VGA, RAM, SSD...), kiểm tra tương thích phần cứng, chính sách cửa hàng hay chẩn đoán sự cố máy tính** — mình luôn sẵn sàng đồng hành cùng bạn!"
        )

    return {
        "out_of_scope_result": out_of_scope_text,
        "execution_route": "langgraph_out_of_scope"
    }


node_out_of_scope_handler = node_out_of_scope_guardrail


def node_clarification_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node Clarification Thông Minh (Context-Aware):
    - Phân tích đúng những gì khách ĐÃ cung cấp (nhu cầu, linh kiện cố định...) và CHỈ hỏi những thông tin
      còn thiếu (`missing_info` từ Semantic Router), tuyệt đối không lặp lại mẫu 3 câu cứng nhắc.
    - Nếu khách có nêu linh kiện cụ thể, tra giá thật từ Neo4j và gợi ý khoảng ngân sách cân đối.
    - Dùng `get_fast_llm()` viết phản hồi tự nhiên, thông minh như chuyên viên tư vấn thật; chỉ fallback
      sang câu hỏi động gọn nhẹ khi LLM không khả dụng.
    """
    meta = state.get("metadata") or {}
    orig_query = meta.get("original_query") or state.get("user_query", "")
    query = state.get("user_query", "")
    missing_info = list(meta.get("missing_info") or [])
    if "budget" not in missing_info:
        missing_info.insert(0, "budget")

    # Nếu câu hỏi dùng nhiều tiếng lóng / ước lượng mơ hồ khiến chưa rõ ngân sách -> phản hồi nhanh, lịch sự hướng dẫn nhập lại rõ ràng
    orig_low = (orig_query or "").lower()
    if re.search(r"\b(dăm\s*chục|vài\s*chục|mấy\s*chục|vài\s*củ|mấy\s*củ|dăm\s*ba\s*chục|loanh\s*quanh\s*chục)\b", orig_low) and not re.search(r"\b\d+(?:[.,]\d+)?\s*(?:tr|triệu|trieu|chiệu|chieu|củ|cu|m)\b", orig_low):
        slang_reply = (
            "Mình nhận thấy yêu cầu của bạn có dùng cách diễn đạt ước lượng/tiếng lóng nên mình chưa xác định chính xác mức ngân sách bạn mong muốn.\n\n"
            "Để mình tư vấn bộ cấu hình chuẩn xác và tối ưu nhất, bạn vui lòng nhập lại rõ ràng hơn bằng tiếng Việt phổ thông kèm **mức ngân sách cụ thể** (ví dụ: *\"Build PC 45 triệu làm AI, 3D và chơi game\"* hoặc *\"Build PC khoảng 50 triệu, chưa gồm màn hình\"*) nhé!"
        )
        return {
            "final_response": slang_reply,
            "execution_route": "langgraph_clarification_needed",
            "needs_clarification": True,
        }

    # Tra cứu linh kiện cụ thể (nếu khách có nhắc) trực tiếp từ Neo4j
    resolved_items: Dict[str, Dict[str, Any]] = {}
    try:
        from src.agents.nodes.deep_lane_nodes import resolve_fixed_components_from_neo4j
        resolved_items = resolve_fixed_components_from_neo4j(query or orig_query) or {}
    except Exception:
        resolved_items = {}

    item_lines = []
    for cat, info in resolved_items.items():
        cname = info.get("name", "")
        cprice = int(info.get("price_vnd") or 0)
        if cprice > 0:
            item_lines.append(f"- {cat}: {cname} (giá hiện tại tại AI Build: {cprice:,} VND)")
        else:
            item_lines.append(f"- {cat}: {cname}")

    # Tính khoảng ngân sách khả thi THẬT từ Graph-Verified MVB Solver trên Neo4j (không dùng hệ số nhân cứng)
    suggested_min = 0
    suggested_max = 0
    if resolved_items:
        try:
            from src.agents.nodes.deep_lane_nodes import solve_verified_minimum_build
            fixed_map = {cat: info["name"] for cat, info in resolved_items.items() if info.get("name")}
            mvb = solve_verified_minimum_build(fixed_map)
            if mvb and mvb.get("min_budget_rounded"):
                suggested_min = int(mvb["min_budget_rounded"] // 1_000_000)
                suggested_max = max(suggested_min + 8, int(round(suggested_min * 1.3)))
        except Exception:
            pass

    items_context = "\n".join(item_lines) if item_lines else "(Khách chưa chỉ định mã linh kiện cụ thể)"
    budget_range_ctx = (
        f"Mức ngân sách tối thiểu thực tế đã kiểm chứng đủ 8 món an toàn trong kho quanh linh kiện này: từ {suggested_min} triệu VND (khuyến nghị đẹp nhất: {suggested_min} – {suggested_max} triệu VND)."
        if (suggested_min > 0 and suggested_max > 0)
        else ""
    )

    missing_labels = {
        "budget": "Mức ngân sách dự kiến (VD: tầm 25 triệu, trên 40 triệu, hoặc không giới hạn)",
        "purpose": "Mục đích sử dụng chính / phần mềm hoặc tựa game chủ đạo",
        "monitor": "Đã có sẵn màn hình chưa hay cần tính riêng cho thùng máy (PC)",
    }
    missing_desc = [missing_labels[m] for m in missing_info if m in missing_labels]

    clarification_text = ""
    try:
        from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
        llm = get_direct_fast_llm()
        if llm:
            messages = [
                {
                    "role": "system",
                    "content": (
                        "Bạn là chuyên viên tư vấn công nghệ chuyên nghiệp, thông minh của AI Build.\n"
                        "NHIỆM VỤ: Khách hàng đang cần tư vấn chọn mua sản phẩm (Build PC, Laptop, PC lắp sẵn, Màn hình, Gaming Gear hoặc linh kiện) nhưng còn thiếu thông tin để lọc đúng mẫu tối ưu nhất.\n"
                        "NGUYÊN TẮC BẮT BUỘC:\n"
                        "1. Ghi nhận ĐÚNG sản phẩm và nhu cầu khách ĐÃ chia sẻ bằng 1 câu thể hiện chuyên môn thực tế "
                        "(VD: sinh viên mua laptop học lập trình -> ưu tiên RAM >= 16GB, CPU đa nhân tốt, bàn phím gõ thoải mái, mỏng nhẹ dễ mang đi học; "
                        "làm kiến trúc 3D -> ưu tiên CPU đa nhân, RAM >= 32GB, GPU VRAM cao; nếu có linh kiện trong Neo4j -> nêu tên, giá thật và khoảng ngân sách cân đối).\n"
                        "2. CHỈ hỏi những mục nằm trong danh sách THÔNG TIN CÒN THIẾU. TUYỆT ĐỐI KHÔNG hỏi lại mục đích nếu khách đã nêu rõ; KHÔNG hỏi về màn hình nếu khách đang hỏi mua Laptop/Chuột/Bàn phím/Tai nghe.\n"
                        "3. Ngắn gọn (2–4 câu), tự nhiên, lịch sự, không dùng emoji/icon, không dùng mẫu cứng."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Câu hỏi gốc của khách: \"{orig_query}\"\n"
                        f"Linh kiện tìm thấy trong kho Neo4j:\n{items_context}\n"
                        f"{budget_range_ctx}\n"
                        f"Danh sách THÔNG TIN CÒN THIẾU (chỉ hỏi các mục này):\n"
                        + "\n".join(f"- {d}" for d in missing_desc)
                        + "\n\nHãy viết câu phản hồi hỏi làm rõ thông minh, sát đúng ngữ cảnh trên."
                    ),
                },
            ]
            resp = llm.call(messages)
            if resp and resp.strip():
                clarification_text = resp.strip()
    except Exception as e:
        print(f"[node_clarification_handler] LLM notice: {e}")

    if not clarification_text:
        # Fallback động chỉ liệt kê đúng các mục còn thiếu (không bao giờ in thừa mục khách đã nói)
        intro = (
            "Chào bạn! Mình đã tìm thấy linh kiện bạn quan tâm tại AI Build:\n\n"
            + "\n".join(f"- **{cat}:** {info['name']}" + (f" ({int(info['price_vnd']):,} VND)" if info.get("price_vnd") else "") for cat, info in resolved_items.items())
            + (f"\n\nĐể dàn máy cân đối quanh linh kiện này, ngân sách hợp lý thường khoảng **{suggested_min} – {suggested_max} triệu VND**." if suggested_min > 0 else "")
            if resolved_items
            else "Chào bạn! Rất vui được hỗ trợ bạn lên cấu hình PC tại AI Build."
        )
        qs = "\n".join(f"{idx + 1}. **{d}**" for idx, d in enumerate(missing_desc))
        clarification_text = (
            f"{intro}\n\nĐể mình lên cấu hình chuẩn xác nhất, bạn chia sẻ thêm giúp mình:\n{qs}\n\n"
            "Nhắn ngắn gọn là mình gửi ngay bảng 8 linh kiện tương thích 100% nhé!"
        )

    return {
        "clarification_result": clarification_text,
        "execution_route": "langgraph_clarification"
    }



def extract_component_keyword(query: str) -> Optional[str]:
    """
    Bóc tách từ khóa linh kiện phần cứng cụ thể từ câu hỏi người dùng,
    loại bỏ triệt để các tiền tố hỏi đáp, từ nối, và từ khóa thể hiện ý định tra cứu.
    Ví dụ: 'Cho tôi thông số card RTX 4060' -> 'RTX 4060'
           'Xem thông số i5 13400' -> 'i5 13400'
           'Thông số main B760M' -> 'B760M'
           'Thông số ram Apacer DDR4 16GB' -> 'Apacer DDR4 16GB'
    """
    q = query.strip()
    q = re.sub(r'[\?\.!,;]+$', '', q).strip()
    tail_patterns = [
        r'\s*(?:thông số(?:\s+kỹ thuật)?|thông tin|cấu hình|có tốt không|dùng tốt không|dùng được không|ổn không|được không|thế nào|thì sao|như thế nào|ra sao|nào|ạ|nhỉ|vậy|hả shop|hả ad|ha shop|ha ad)\s*$',
        r'\s*(?:không\s+ạ|không\s+nhỉ|không\s+shop|khong\s+shop|không|khong|hông|ko|k)\s*$'
    ]
    for _ in range(2):
        for tp in tail_patterns:
            q = re.sub(tp, '', q, flags=re.IGNORECASE).strip()
    head_patterns = [
        r'^(?:cho\s+(?:tôi|mình|em|anh|chị)\s+)?(?:xin\s+|hỏi\s+|xem\s+|biết\s+)?(?:thông số(?:\s+kỹ thuật)?|thông tin(?:\s+chi tiết)?|cấu hình|review|đánh giá|chi tiết|báo giá|giá(?:\s+bán)?)\s*(?:của\s+|về\s+)?',
        r'^(?:cho\s+(?:tôi|mình|em|anh|chị)\s+)?(?:hỏi\s+về|tìm\s+|xem\s+|kiểm tra\s+)(?:linh kiện\s+|sản phẩm\s+)?',
        r'^(?:bên\s+shop\s+có\s+|shop\s+có\s+|có\s+)?(?:bán\s+)?(?:sản\s+phẩm|linh\s+kiện|món\s+đồ|món|hàng|đồ)?\s+(?:nào\s+)?(?:tên\s+|mã\s+|hiệu\s+|là\s+)+',
        r'^(?:bên\s+shop\s+có\s+|shop\s+có\s+|có\s+)(?:bán\s+)?(?:những|các)?\s*',
        r'^(?:danh sách|liệt kê|các dòng|các mẫu|những dòng|những mẫu|xem|tìm)\s+',
        r'^(?:sản\s+phẩm|linh\s+kiện|món)\s+(?:nào\s+)?(?:tên\s+|mã\s+|hiệu\s+|là\s+)+',
    ]
    cat_head = r'^(?:card(?:\s+màn\s+hình|\s+đồ\s+họa|\s+rời)?|vga|gpu|cpu|chip(?:\s+vi\s+xử\s+lý)?|vi\s+xử\s+lý|mainboard|main|bo\s+mạch(?:\s+chủ)?|ram|thanh\s+ram|bộ\s+nhớ|ssd|ổ\s+cứng(?:\s+ssd)?|nvme|nguồn(?:\s+máy\s+tính)?|psu|bộ\s+nguồn|tản\s+nhiệt(?:\s+khí|\s+nước)?|tản|cooler|fan(?:\s+cpu)?|case|vỏ(?:\s+case|\s+máy(?:\s+tính)?)?|thùng\s+máy)\s+'
    
    for _ in range(4):
        old_q = q
        for hp in head_patterns:
            q = re.sub(hp, '', q, flags=re.IGNORECASE).strip()
        q = re.sub(r'^(?:cho|giúp|hộ)\s+(?:tôi|mình|em|anh|chị)\s+', '', q, flags=re.IGNORECASE).strip()
        q = re.sub(r'^(?:những|các|tất cả|toàn bộ)\s+(?:con|cái|mẫu|dòng|linh kiện|sản phẩm)?\s*', '', q, flags=re.IGNORECASE).strip()
        q = re.sub(cat_head, '', q, flags=re.IGNORECASE).strip()
        q = re.sub(r'^(?:con|cái|mẫu|dòng)\s+', '', q, flags=re.IGNORECASE).strip()
        if q == old_q:
            break

    q = normalize_model_spacing(q)
    return q if len(q) >= 2 else None


def _extract_category_and_keywords(query: str, extracted_entities: Optional[Dict[str, Any]] = None) -> tuple[Optional[str], Optional[int], Optional[str]]:
    """Trích xuất Category, Ngân sách và Từ khóa đặc tả (chuẩn, socket, thương hiệu) từ query."""
    q_lower = query.lower()
    cat = None
    if extracted_entities and extracted_entities.get("category"):
        raw_c = str(extracted_entities.get("category")).strip().lower()
        cat = CATEGORY_ALIASES.get(raw_c)

    if not cat:
        if any(k in q_lower for k in ["tản nhiệt", "tản", "cooler", "fan cpu", "quạt tản", "aio", "tản nước", "tản khí"]):
            cat = "Cooler"
        elif any(k in q_lower for k in ["vỏ case", "vỏ máy", "thùng máy", "case", "chassis"]):
            cat = "Case"
        elif any(k in q_lower for k in ["nguồn", "psu", "bộ nguồn"]):
            cat = "PSU"
        elif any(k in q_lower for k in ["main", "bo mạch", "mainboard", "motherboard"]):
            cat = "Mainboard"
        elif any(k in q_lower for k in ["ram", "bộ nhớ", "thanh ram"]):
            cat = "RAM"
        elif any(k in q_lower for k in ["ssd", "ổ cứng", "nvme", "m2", "storage", "hdd"]):
            cat = "Storage"
        elif any(k in q_lower for k in ["cpu", "chip", "vi xử lý", "processor"]):
            cat = "CPU"
        elif any(k in q_lower for k in ["vga", "gpu", "card màn hình", "card đồ họa", "card rời", "card"]):
            cat = "GPU"
        elif any(k in q_lower for k in ["chuột", "mouse", "lót chuột", "mousepad", "pad chuột"]):
            cat = "Mouse"
        elif any(k in q_lower for k in ["bàn phím", "phím cơ", "phim co", "bàn phim", "ban phim", "phím", "phim", "keyboard", "keycap"]):
            cat = "Keyboard"
        elif any(k in q_lower for k in ["tai nghe", "headset", "headphone", "earphone", "loa", "speaker", "soundbar", "audio", "mic", "micro"]):
            cat = "Audio"
        elif any(k in q_lower for k in ["màn hình", "monitor", "man hinh"]):
            cat = "Monitor"
        elif any(k in q_lower for k in ["wifi", "router", "mesh", "bộ phát", "cục phát", "dây mạng", "networking"]):
            cat = "Networking"
        elif any(k in q_lower for k in ["laptop", "máy tính xách tay", "macbook"]):
            cat = "Laptop"
        elif any(k in q_lower for k in ["máy tính để bàn", "pc lắp sẵn", "pc dựng sẵn", "pc đồng bộ", "pc nguyên bộ", "máy bộ"]):
            cat = "Desktop"
        elif any(k in q_lower for k in ["thẻ nhớ", "usb", "ổ cứng di động"]):
            cat = "Storage"
        elif any(k in q_lower for k in ["phần mềm", "windows", "office", "bản quyền", "antivirus", "diệt virus"]):
            cat = "Software"

    # Ngân sách (budget)
    budget = None
    if extracted_entities and extracted_entities.get("budget"):
        try:
            budget = int(extracted_entities["budget"])
        except (ValueError, TypeError):
            pass
    if not budget:
        extracted_b = parse_vietnamese_budget(query)
        if extracted_b and extracted_b > 0:
            budget = extracted_b

    # Từ khóa đặc tả (keywords) - chuẩn hóa khoảng trắng model (VD: "ddr 4" -> "DDR4", "ddr 5" -> "DDR5", "m 2" -> "M.2")
    normalized_query = re.sub(r"\bddr\s*([345])\b", r"DDR\1", query, flags=re.IGNORECASE)
    normalized_query = re.sub(r"\bpcie\s*([345](?:\.\d)?)\b", r"PCIe \1", normalized_query, flags=re.IGNORECASE)
    normalized_query = re.sub(r"\bm\s*\.\s*2\b|\bm\s+2\b", "M.2", normalized_query, flags=re.IGNORECASE)
    normalized_query = re.sub(r"\b(\d+)\s*gb\b", r"\1GB", normalized_query, flags=re.IGNORECASE)
    normalized_query = re.sub(r"\b(\d+)\s*tb\b", r"\1TB", normalized_query, flags=re.IGNORECASE)

    keyword = None
    if extracted_entities and isinstance(extracted_entities.get("keyword"), str) and extracted_entities["keyword"].strip():
        keyword = normalize_model_spacing(extracted_entities["keyword"].strip())
    if not keyword:
        extracted_kw = extract_component_keyword(normalized_query)
        if extracted_kw:
            keyword = normalize_model_spacing(extracted_kw)
        elif extracted_entities and extracted_entities.get("components"):
            raw_comp = extracted_entities["components"]
            if isinstance(raw_comp, list) and raw_comp:
                keyword = normalize_model_spacing(str(raw_comp[0]).strip())
            elif isinstance(raw_comp, str) and raw_comp.strip():
                keyword = normalize_model_spacing(raw_comp.strip())

    # Làm sạch cụm câu tự nhiên nếu keyword vô tình ôm cả câu ("tôi muốn mua ram ddr4" -> "DDR4")
    if keyword:
        kw_clean = re.sub(
            r"^(?:tôi|mình|em|anh|chị|cho\s+mình|cho\s+tôi|cho\s+em)?\s*"
            r"(?:muốn|cần|đang\s+tìm|tìm|xem|hỏi|mua|tư\s+vấn|gợi\s+ý|có\s+bán|bên\s+shop\s+có)?\s*"
            r"(?:mua|tìm|xem|lấy)?\s*",
            "",
            keyword,
            flags=re.IGNORECASE,
        ).strip()
        kw_clean = re.sub(r"\bddr\s*([345])\b", r"DDR\1", kw_clean, flags=re.IGNORECASE)
        if cat:
            cat_prefix_map = {
                "RAM": r"^(?:thanh\s+|bộ\s+nhớ\s+)?ram\s+",
                "CPU": r"^(?:chip\s+|vi\s+xử\s+lý\s+)?cpu\s+",
                "GPU": r"^(?:card\s+(?:màn\s+hình|đồ\s+họa)\s+|vga\s+|gpu\s+)",
                "Storage": r"^(?:ổ\s+cứng\s+)?(?:ssd|hdd)\s+",
                "PSU": r"^(?:bộ\s+)?(?:nguồn|psu)\s+",
                "Mainboard": r"^(?:bo\s+mạch\s+chủ\s+|mainboard\s+|main\s+)",
                "Monitor": r"^(?:màn\s+hình\s+|monitor\s+)",
            }
            if cat in cat_prefix_map:
                kw_clean = re.sub(cat_prefix_map[cat], "", kw_clean, flags=re.IGNORECASE).strip()
        # Nếu kw_clean vẫn là câu hội thoại dài (VD: "vậy cho tôi vài bộ nguồn phù hợp đi") và không chứa mã model/spec -> đặt None
        conv_noise_words = ["vậy", "cho tôi", "cho mình", "vài bộ", "một vài", "phù hợp", "gợi ý", "tư vấn", "đi nhé", "được không"]
        has_model_or_spec = bool(re.search(r"\b(?:ddr[345]|nvme|sata|m\.2|rtx|gtx|rx\s*\d|i[3579]|ryzen|b\d{3}|z\d{3}|h\d{3}|\d{3,4}w|\d+gb|\d+tb|80\s*plus)\b", kw_clean, re.IGNORECASE))
        if (len(kw_clean.split()) >= 4 and not has_model_or_spec) or (any(nw in kw_clean.lower() for nw in conv_noise_words) and not has_model_or_spec):
            kw_clean = ""
        keyword = kw_clean or None

    # Nếu keyword vô tình chỉ là tên danh mục chung chung -> đặt keyword = None để truy vấn toàn bộ danh mục
    if keyword and keyword.lower() in [
        "mainboard", "main", "bo mạch", "motherboard",
        "cpu", "chip", "vi xử lý",
        "vga", "gpu", "card", "card màn hình",
        "ram", "bộ nhớ",
        "ssd", "nvme", "ổ cứng",
        "psu", "nguồn",
        "cooler", "tản", "tản nhiệt",
        "case", "vỏ case", "thùng máy"
    ]:
        keyword = None

    # Bổ sung trích xuất đặc tả chuẩn & tên hãng (NVIDIA, AMD, Intel, ASUS, MSI, DDR4/DDR5, NVMe/SATA...) sau khi dọn rác câu hội thoại
    if not keyword:
        m_spec = re.search(
            r"\b(NVIDIA|AMD|Intel|ASUS|MSI|Gigabyte|ASRock|Corsair|Kingston|Samsung|Western\s*Digital|WD|Seagate|"
            r"Deepcool|Noctua|NZXT|Lian\s*Li|Cooler\s*Master|G\.Skill|Crucial|TeamGroup|Lexar|Kioxia|GeForce|Radeon|"
            r"RTX(?:\s*\d{4}(?:\s*(?:Ti|Super))?)?|GTX(?:\s*\d{3,4}(?:\s*(?:Ti|Super))?)?|RX\s*\d{3,4}(?:\s*XT[X]?)?|"
            r"DDR[345]|NVMe|SATA|M\.2|AIO|ITX|ATX|M-ATX|LGA\s*1700|AM[45]|"
            r"(?:8|16|32|64)GB|(?:256|500|512)GB|[124]TB|(?:500|550|600|650|750|850|1000)W|"
            r"80\s*Plus\s*(?:Bronze|Gold|Platinum))\b",
            normalized_query,
            re.IGNORECASE,
        )
        if m_spec:
            keyword = m_spec.group(1).strip()

    # Nhận diện Category bổ sung từ Keyword nếu chưa xác định được từ câu
    if not cat and keyword:
        kw_low = keyword.lower()
        if any(k in kw_low for k in ["rtx", "gtx", "rx ", "radeon", "arc ", "geforce"]):
            cat = "GPU"
        elif any(k in kw_low for k in ["core i", "i3", "i5", "i7", "i9", "ryzen", "threadripper", "xeon", "ultra 5", "ultra 7"]):
            cat = "CPU"
        elif any(k in kw_low for k in ["b760", "b650", "h610", "z790", "a520", "x670", "b550", "h510", "mortar", "tomahawk"]):
            cat = "Mainboard"
        elif any(k in kw_low for k in ["ddr4", "ddr5", "fury", "vengeance", "dominator", "apacer"]):
            cat = "RAM"
        elif any(k in kw_low for k in ["nvme", "ssd", "nm800", "980 pro", "990 pro", "lexar"]):
            cat = "Storage"
        elif any(k in kw_low for k in ["650w", "750w", "850w", "c650b", "x-power", "rm850e"]):
            cat = "PSU"
        elif any(k in kw_low for k in ["cr-1000", "cr1000", "hyper 620", "se-214", "ak400", "ak620", "pa120", "cr-1000e"]):
            cat = "Cooler"

    return cat, budget, keyword


def format_catalog_markdown(
    comps: List[Dict[str, Any]],
    category: str,
    keyword: Optional[str] = None,
    budget: Optional[int] = None,
    is_listing: bool = True
) -> str:
    """Format danh sách/danh mục sản phẩm theo bảng và thẻ Markdown chuyên nghiệp."""
    filter_tags = []
    if category and category != "Linh kiện":
        filter_tags.append(f"Danh mục: **{category.upper()}**")
    if keyword:
        filter_tags.append(f"Chuẩn / Từ khóa: **{keyword.upper()}**")
    if budget and budget > 0:
        filter_tags.append(f"Ngân sách tối đa: **{budget:,} VND**")
    filter_str = f" ({' | '.join(filter_tags)})" if filter_tags else ""

    total_found = len(comps)
    display_comps = comps[:6]

    display_cat = "linh kiện" if (not category or category.strip().lower() in ("product", "hardware", "linh kiện")) else category.upper()
    if keyword and not is_listing:
        output = (
            f"Dạ chào bạn, TechShop hiện có **{total_found}** mẫu **{keyword.upper()}** phù hợp. "
            f"Dưới đây là **{len(display_comps)} mẫu nổi bật nhất**:\n\n"
        )
    else:
        output = (
            f"Dạ chào bạn, TechShop hiện có **{total_found}** sản phẩm **{display_cat}**{filter_str}. "
            f"Dưới đây là **{len(display_comps)} mẫu tiêu biểu**:\n\n"
        )

    output += "| STT | Tên sản phẩm | Thông số chính | Giá bán |\n"
    output += "| :---: | :--- | :--- | :---: |\n"
    for idx, c in enumerate(display_comps, 1):
        name = c.get("name", "Linh kiện")
        price = f"{c.get('price_vnd', 0):,} VND" if c.get("price_vnd") else "Liên hệ"

        spec_parts = []
        if c.get("cores"):
            spec_parts.append(f"{c['cores']}C/{c.get('threads', c['cores'])}T")
        if c.get("socket"):
            spec_parts.append(c["socket"])
        if c.get("vram_gb"):
            spec_parts.append(f"{c['vram_gb']}GB {c.get('vram_type', '')}".strip())
        if c.get("capacity_gb"):
            cap = f"{c['capacity_gb'] // 1000}TB" if c['capacity_gb'] >= 1000 else f"{c['capacity_gb']}GB"
            spec_parts.append(cap)
        if c.get("cooler_type"):
            spec_parts.append("AIO" if "liquid" in str(c["cooler_type"]).lower() else "Khí")
        if c.get("radiator_size_mm"):
            spec_parts.append(f"Rad {c['radiator_size_mm']}mm")
        if c.get("wattage_w"):
            spec_parts.append(f"{c['wattage_w']}W")
        if c.get("chipset"):
            spec_parts.append(c["chipset"])

        spec_str = ", ".join(spec_parts) if spec_parts else "-"
        output += f"| {idx} | **{name}** | {spec_str} | **{price}** |\n"
    output += "\n"

    if total_found > len(display_comps):
        output += (
            f"> 💡 *Đang hiển thị {len(display_comps)}/{total_found} mẫu nổi bật. "
            "Bạn có thể nhắn thêm **tầm giá** hoặc **hãng yêu thích** để mình lọc chính xác hơn, hoặc nhắn **\"So sánh sản phẩm 1 và 2\"** nhé!*"
        )
    elif len(display_comps) == 1:
        output += (
            "> 💡 *Bạn có muốn mình tư vấn cấu hình PC đi kèm sản phẩm này hoặc xem thêm chi tiết không ạ?*"
        )
    else:
        output += (
            "> 💡 *Bạn muốn mình tư vấn chọn 1 mẫu phù hợp nhất hay so sánh trực tiếp 2 mẫu trên không ạ?*"
        )
    return output


def node_component_inquiry_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2F (Component Inquiry & Specs Lookup / Catalog Listing):
    Tra cứu thông số, giá bán và đánh giá chi tiết của 1 linh kiện từ Neo4j,
    HOẶC liệt kê danh sách sản phẩm theo câu hỏi người dùng (ví dụ: 'Bên shop có những dòng RAM DDR5 nào?',
    'Danh sách tản nhiệt nước AIO', 'Liệt kê các CPU').
    """
    import re
    query = state.get("user_query", "")
    q_lower = query.lower()

    # 0.1. Trích xuất danh mục & từ khóa (SKU / COUNT / Brand Latest đã gom về conversational_rag_agent)
    meta_entities = state.get("metadata", {}).get("extracted_entities", {})
    cat, budget, keyword = _extract_category_and_keywords(query, meta_entities)

    # 0.15 Kiểm tra truy vấn CỰC TRỊ GIÁ (RẺ NHẤT / ĐẮT NHẤT TOÀN SHOP HOẶC THEO DANH MỤC)

    cheapest_keywords = [
        "rẻ nhất", "re nhat", "giá rẻ nhất", "gia re nhat", "thấp nhất", "thap nhat",
        "giá thấp nhất", "gia thap nhat", "ít tiền nhất", "tiết kiệm nhất", "mềm nhất", "bình dân nhất"
    ]
    expensive_keywords = [
        "đắt nhất", "dat nhat", "giá cao nhất", "gia cao nhat", "cao nhất", "xịn nhất", "khủng nhất", "cao cấp nhất",
        "mắc nhất", "mac nhat", "giá mắc nhất", "gia mac nhat", "mắc nhất shop", "mắc nhất trong đây"
    ]
    is_cheapest = any(kw in q_lower for kw in cheapest_keywords)
    is_expensive = any(kw in q_lower for kw in expensive_keywords)

    if is_cheapest or is_expensive:
        sort_by = "price_asc" if is_cheapest else "price_desc"
        superlative_label = "rẻ nhất (giá thấp nhất)" if is_cheapest else "đắt nhất (mắc nhất)"
        superlative_title = "RẺ NHẤT" if is_cheapest else "ĐẮT NHẤT"
        
        super_comps = search_components_catalog(
            category=cat,
            sort_by=sort_by,
            limit=8
        )
        # Lọc các node rác test nếu có và đảm bảo giá > 0
        valid_comps = [
            c for c in super_comps 
            if not any(t in str(c.get("name", "")).lower() for t in ["test prod", "99999", "aaaa"]) 
            and (c.get("price_vnd") or 0) > 0
        ]
        if not valid_comps and super_comps:
            valid_comps = super_comps

        # Kiểm tra xem người dùng có yêu cầu danh sách/top nhiều món hay hỏi đích danh 1 món rẻ nhất/đắt nhất
        is_plural_request = any(w in q_lower for w in ["top", "danh sách", "các sản phẩm", "những sản phẩm", "các món", "những món", "liệt kê"])

        if valid_comps:
            best_comp = valid_comps[0]
            best_price = best_comp.get("price_vnd") or best_comp.get("price", 0)
            
            # Lọc các sản phẩm có mức giá bằng đúng giá tốt nhất (nếu có trường hợp tie)
            tied_comps = [c for c in valid_comps if (c.get("price_vnd") or c.get("price", 0)) == best_price]
            cat_scope = f"trong danh mục **{cat.upper()}**" if cat else "tại toàn bộ hệ thống cửa hàng AI Build"

            if not is_plural_request:
                # ── TRƯỜNG HỢP HỎI 1 SẢN PHẨM RẺ NHẤT / ĐẮT NHẤT (MẶC ĐỊNH DUY NHẤT 1 SẢN PHẨM) ──
                display_comps = [best_comp]

                if len(display_comps) == 1:
                    c = display_comps[0]
                    c_name = c.get("name", "Sản phẩm")
                    p_vnd = best_price
                    c_price = f"{p_vnd:,} VND" if p_vnd else "Liên hệ"
                    c_cat = c.get("category", "Sản phẩm")
                    c_sku = c.get("sku") or c.get("id") or ""
                    c_score = c.get("expert_score") or "8.5"
                    stock_val = c.get("stock")
                    stock_st = c.get("stock_status")
                    if stock_val is not None and int(stock_val) > 0:
                        stock_badge = f"🟢 Còn hàng ({stock_val} sản phẩm)"
                    elif stock_st:
                        stock_badge = f"🟢 {stock_st}" if "còn" in str(stock_st).lower() else f"🔴 {stock_st}"
                    else:
                        stock_badge = "🟢 Sẵn sàng phục vụ"

                    desc_clean = re.sub(r'<[^>]+>', '', str(c.get("description", ""))).strip()
                    desc_short = desc_clean[:220] + ("..." if len(desc_clean) > 220 else "")

                    output_md = (
                        f"Dạ chào bạn, sản phẩm có mức **{superlative_label}** hiện có {cat_scope} chính là:\n\n"
                        f"### 🏆 SẢN PHẨM {superlative_title}: **{c_name}**\n\n"
                        f"- 💰 **Giá niêm yết:** **{c_price}**\n"
                        f"- 📦 **Phân loại:** `{c_cat}`" + (f" | **Mã SKU:** `{c_sku}`\n" if c_sku else "\n") +
                        f"- 📊 **Tình trạng:** {stock_badge} | **Điểm chuyên gia:** `{c_score}/10`\n"
                    )
                    if desc_short:
                        output_md += f"- 📝 **Mô tả:** {desc_short}\n\n"
                    else:
                        output_md += "\n"

                    output_md += f"💡 Đây là sản phẩm đạt mức giá {superlative_label} tại shop hiện tại. Bạn có cần xem thêm chi tiết hoặc tư vấn sản phẩm cụ thể khác không ạ?"
                else:
                    output_md = f"Dạ chào bạn, hiện tại {cat_scope} có **{len(display_comps)} sản phẩm** cùng đạt mức **{superlative_label}** là **{best_price:,} VND**:\n\n"
                    output_md += f"### 🏆 SẢN PHẨM {superlative_title} TẠI AI BUILD\n\n"
                    for idx, c in enumerate(display_comps, 1):
                        c_name = c.get("name", "Sản phẩm")
                        c_sku = c.get("sku") or c.get("id") or ""
                        c_cat = c.get("category", "Sản phẩm")
                        output_md += f"#### {idx}. **{c_name}**\n- 💰 **Giá:** **{best_price:,} VND** | 📦 `{c_cat}` | SKU: `{c_sku}`\n\n"

                return {
                    "inquiry_results": display_comps,
                    "inquiry_result": display_comps[0],
                    "final_output": output_md,
                    "execution_route": "langgraph_component_superlative"
                }

            else:
                # ── TRƯỜNG HỢP HỎI DANH SÁCH / TOP NHIỀU SẢN PHẨM ──
                top_comps = valid_comps[:5]
                output_md = f"Dạ chào bạn, dưới đây là top các sản phẩm có mức **{superlative_label}** hiện có trong {cat_scope}:\n\n"
                output_md += f"### 🏆 TOP SẢN PHẨM {superlative_title} TẠI AI BUILD\n\n"
                for idx, c in enumerate(top_comps, 1):
                    c_name = c.get("name", "Sản phẩm")
                    p_vnd = c.get("price_vnd") or c.get("price", 0)
                    c_price = f"{p_vnd:,} VND" if p_vnd else "Liên hệ"
                    c_cat = c.get("category", "Sản phẩm")
                    c_sku = c.get("sku") or c.get("id") or ""
                    c_score = c.get("expert_score") or "8.5"
                    stock_val = c.get("stock")
                    stock_st = c.get("stock_status")
                    if stock_val is not None and int(stock_val) > 0:
                        stock_badge = f"🟢 Còn hàng ({stock_val} sản phẩm)"
                    elif stock_st:
                        stock_badge = f"🟢 {stock_st}" if "còn" in str(stock_st).lower() else f"🔴 {stock_st}"
                    else:
                        stock_badge = "🟢 Sẵn sàng phục vụ"

                    output_md += f"#### {idx}. **{c_name}**\n"
                    output_md += f"- 💰 **Giá niêm yết:** **{c_price}**\n"
                    output_md += f"- 📦 **Phân loại:** `{c_cat}`" + (f" | **Mã SKU:** `{c_sku}`\n" if c_sku else "\n")
                    output_md += f"- 📊 **Tình trạng:** {stock_badge} | **Điểm chuyên gia:** `{c_score}/10`\n\n"

                output_md += f"💡 **Tư vấn thêm:** Bạn có muốn xem thêm thông số kỹ thuật chi tiết của sản phẩm nào ở trên hoặc cần mình tư vấn thêm cấu hình theo ngân sách không ạ?"
                return {
                    "inquiry_results": top_comps,
                    "inquiry_result": top_comps[0],
                    "final_output": output_md,
                    "execution_route": "langgraph_component_superlative"
                }

    listing_keywords = [
        "liệt kê", "danh sách", "có những", "có các", "các dòng", "các loại", "tất cả các",
        "những mẫu", "mẫu nào", "danh mục", "bên shop có", "có bán những", "tìm các", "xem các",
        "những con nào", "những cái nào", "có card nào", "có cpu nào", "có ram nào", "có main nào",
        "có tản nào", "có case nào", "có nguồn nào", "có ssd nào", "dòng nào"
    ]
    is_listing = any(kw in q_lower for kw in listing_keywords)

    # 0.2 Tìm kiếm linh kiện đặc tả tính năng đặc thù (Feature-based Search)
    if cat == "Cooler":
        # Tản khí low-profile / ITX cao dưới 70mm
        if any(k in q_lower for k in ["itx", "70mm", "dưới 70", "dưới 70mm", "low profile", "mỏng"]):
            feature_query = """
            MATCH (c:Cooler)
            WHERE coalesce(c.height_mm, 999) <= 70 AND toLower(coalesce(c.cooler_type, '')) CONTAINS 'air'
            RETURN 'Cooler' AS category, c { .* } AS component
            ORDER BY c.price_vnd ASC
            """
            f_recs = neo4j_db.execute_query(feature_query)
            if f_recs:
                comps = [dict(r["component"], category="Cooler") for r in f_recs]
                return {
                    "inquiry_results": comps,
                    "inquiry_result": comps[0],
                    "execution_route": "langgraph_component_inquiry"
                }
        # Tản nhiệt có màn hình LCD
        elif any(k in q_lower for k in ["lcd", "màn hình", "display"]):
            feature_query = """
            MATCH (c:Cooler)
            WHERE toLower(c.name) CONTAINS 'lcd' OR toLower(c.name) CONTAINS 'mystique' OR toLower(c.name) CONTAINS 'ultra'
            RETURN 'Cooler' AS category, c { .* } AS component
            ORDER BY c.price_vnd ASC
            """
            f_recs = neo4j_db.execute_query(feature_query)
            if f_recs:
                comps = [dict(r["component"], category="Cooler") for r in f_recs]
                return {
                    "inquiry_results": comps,
                    "inquiry_result": comps[0],
                    "execution_route": "langgraph_component_inquiry"
                }
        # Tản nhiệt êm ái cao cấp (Noctua)
        elif any(k in q_lower for k in ["noctua", "êm", "yên tĩnh", "quiet"]):
            feature_query = """
            MATCH (c:Cooler)
            WHERE toLower(c.name) CONTAINS 'noctua'
            RETURN 'Cooler' AS category, c { .* } AS component
            ORDER BY c.price_vnd ASC
            """
            f_recs = neo4j_db.execute_query(feature_query)
            if f_recs:
                comps = [dict(r["component"], category="Cooler") for r in f_recs]
                return {
                    "inquiry_results": comps,
                    "inquiry_result": comps[0],
                    "execution_route": "langgraph_component_inquiry"
                }
    elif cat == "Case":
        # Vỏ case bể cá / Panoramic
        if any(k in q_lower for k in ["bể cá", "be ca", "panoramic", "kính cong", "kính trong suốt", "2 mặt kính"]):
            feature_query = """
            MATCH (c:Case)
            WHERE toLower(c.name) CONTAINS 'panoramic' OR toLower(c.name) CONTAINS 'y60' OR toLower(c.name) CONTAINS 'o11' OR toLower(c.name) CONTAINS 'lv12'
            RETURN 'Case' AS category, c { .* } AS component
            ORDER BY c.price_vnd ASC
            """
            f_recs = neo4j_db.execute_query(feature_query)
            if f_recs:
                comps = [dict(r["component"], category="Case") for r in f_recs]
                return {
                    "inquiry_results": comps,
                    "inquiry_result": comps[0],
                    "execution_route": "langgraph_component_inquiry"
                }
        # Vỏ case màu trắng
        elif any(k in q_lower for k in ["màu trắng", "trắng", "white"]):
            feature_query = """
            MATCH (c:Case)
            WHERE c.color = 'Trắng' OR toLower(c.name) CONTAINS 'white' OR toLower(c.name) CONTAINS 'trắng'
            RETURN 'Case' AS category, c { .* } AS component
            ORDER BY c.price_vnd ASC
            """
            f_recs = neo4j_db.execute_query(feature_query)
            if f_recs:
                comps = [dict(r["component"], category="Case") for r in f_recs]
                return {
                    "inquiry_results": comps,
                    "inquiry_result": comps[0],
                    "execution_route": "langgraph_component_inquiry"
                }

    # Nếu không yêu cầu ngân sách hoặc yêu cầu liệt kê tất cả -> nâng limit lên 100 để lấy trọn vẹn toàn bộ sản phẩm
    catalog_limit = 100 if (not budget or any(w in q_lower for w in ["hết", "tất cả", "toàn bộ", "tat ca", "het"])) else 30

    if is_listing:
        catalog_comps = search_components_catalog(
            category=cat,
            max_price=budget,
            keyword=keyword,
            limit=catalog_limit
        )
        if catalog_comps:
            return {
                "catalog_result": {
                    "category": cat or (catalog_comps[0].get("category") if catalog_comps else "Linh kiện"),
                    "keyword": keyword,
                    "max_price": budget,
                    "components": catalog_comps,
                    "is_listing": True
                },
                "execution_route": "langgraph_component_catalog"
            }
    elif keyword or cat:
        matching_comps = search_components_catalog(
            category=cat,
            max_price=budget,
            keyword=keyword,
            limit=catalog_limit
        )
        # Nếu tìm theo keyword + cat ra rỗng nhưng đã biết rõ danh mục (VD: "tôi muốn mua ram ddr 4" -> cat="RAM"),
        # tự động nới lỏng tìm theo toàn danh mục để luôn gợi ý đúng sản phẩm có sẵn thay vì báo lỗi máy móc!
        if not matching_comps and cat and keyword:
            matching_comps = search_components_catalog(
                category=cat,
                max_price=budget,
                keyword=None,
                limit=min(catalog_limit, 12)
            )
        if matching_comps:
            return {
                "catalog_result": {
                    "category": cat or (matching_comps[0].get("category") if matching_comps else "Linh kiện"),
                    "keyword": keyword,
                    "max_price": budget,
                    "components": matching_comps,
                    "is_listing": len(matching_comps) > 1
                },
                "inquiry_results": matching_comps,
                "inquiry_result": matching_comps[0],
                "execution_route": "langgraph_component_inquiry"
            }

    # 1. Thu thập tất cả linh kiện được nhắc đến trong câu hỏi (hỗ trợ tra cứu nhiều linh kiện cùng lúc)
    found_comps: List[Dict[str, Any]] = []
    seen_names = set()

    # 1.1 Quét từ Router metadata extracted_entities["components"] nếu có
    meta_comps = state.get("metadata", {}).get("extracted_entities", {}).get("components", [])
    if meta_comps and isinstance(meta_comps, list):
        for c_raw in meta_comps:
            clean_raw = str(c_raw).replace("**", "").replace("*", "").replace("`", "").strip()
            if len(clean_raw) >= 3 and clean_raw.lower() not in ["none", "linh kiện", "sản phẩm"]:
                sub = get_component_by_name(clean_raw)
                if sub and (not cat or sub.get("category") == cat) and sub.get("name") not in seen_names:
                    seen_names.add(sub["name"])
                    found_comps.append(sub)

    # 1.2 Quét các linh kiện có tên hoặc model xuất hiện trong query trên đồ thị Neo4j (có ràng buộc Category)
    cat_clause = f"n:{cat}" if cat else "(n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage OR n:Desktop OR n:Laptop)"
    match_query = f"""
    MATCH (n)
    WHERE {cat_clause}
      AND (toLower(n.name) CONTAINS toLower($q) OR 
           (n.model IS NOT NULL AND toLower(n.model) CONTAINS toLower($q)) OR
           toLower(replace(n.name, '-', ' ')) CONTAINS toLower(replace($q, '-', ' ')) OR
           (size(trim(coalesce(n.name, ''))) >= 3 AND toLower($q) CONTAINS toLower(trim(n.name))) OR
           (n.sku IS NOT NULL AND size(trim(n.sku)) >= 3 AND toLower($q) CONTAINS toLower(trim(n.sku))))
    RETURN labels(n)[0] AS category, n {{ .* }} AS component
    ORDER BY size(n.name) DESC
    LIMIT 5
    """
    records = neo4j_db.execute_query(match_query, {"q": query})
    for r in records:
        c = dict(r["component"])
        c.pop("embedding", None)
        c["category"] = r["category"]
        if c.get("name") not in seen_names:
            seen_names.add(c["name"])
            found_comps.append(c)

    # 1.3 Token Regex Fallback nếu vẫn chưa tìm đủ
    if len(found_comps) < 3 and not cat:
        import re
        tokens = re.findall(
            r"\b(?:rtx|gtx|rx|arc)?\s*\d{3,5}\w*\b|\b(?:i[3579]-?\d{4,5}\w*)\b|\b(?:ryzen\s*[3579]\s*\d{4}\w*)\b|\b(?:b650|b760|h610|z790|a520|x670)\w*\b|\b(?:cr-?1000|ak[46]00|se-214|pa120)\w*\b",
            query,
            re.IGNORECASE
        )
        for t in tokens:
            t_clean = t.strip()
            if len(t_clean) >= 3:
                sub = get_component_by_name(t_clean)
                if sub and sub.get("name") not in seen_names:
                    seen_names.add(sub["name"])
                    found_comps.append(sub)

    # 1.4 Vector Semantic Search Fallback nếu hoàn toàn chưa tìm thấy
    if not found_comps:
        try:
            v_candidates = search_components_by_review_vector(query_text=query, top_k=2)
            if v_candidates and v_candidates[0].get("similarity_score", 0) >= 0.60:
                for vc in v_candidates:
                    if (not cat or vc.get("category") == cat) and vc.get("name") not in seen_names:
                        seen_names.add(vc["name"])
                        found_comps.append(vc)
        except Exception:
            pass

    # 1.5 Fallback thử khớp toàn bộ query nếu vẫn rỗng
    if not found_comps:
        single = get_component_by_name(query)
        if single and (not cat or single.get("category") == cat):
            found_comps.append(single)

    return {
        "inquiry_results": found_comps,
        "inquiry_result": found_comps[0] if found_comps else None,
        "execution_route": "langgraph_component_inquiry"
    }


def node_component_comparison_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2G (Component Comparison):
    So sánh đối đầu giữa 2 hay nhiều linh kiện phần cứng từ Neo4j Knowledge Graph.
    Tự động duy trì linh kiện mốc (Anchor), tích lũy candidate_pool qua chuỗi so sánh liên tiếp,
    và giải quyết chuẩn xác đại từ chỉ định tiếng Việt ('con này', 'card đó', 'con ban đầu').
    """
    query = state.get("user_query", "")
    session_id = state.get("session_id", "default_user")
    components = []

    from src.agents.memory import agent_memory
    comp_ctx = agent_memory.get_comparison_context(session_id)
    candidate_pool = agent_memory.get_candidate_pool(session_id)
    anchor_name = comp_ctx.get("base_component")

    # 0. Kiểm tra xem người dùng có đang yêu cầu CHỌN / CHỐT CON TỐT NHẤT hoặc SO SÁNH CÁC LỰA CHỌN VỪA NÊU
    q_lower = query.lower().strip()
    pick_keywords = [
        "cái nào tốt nhất", "con nào tốt nhất", "nào tốt nhất", "tốt nhất",
        "ngon nhất", "đáng mua nhất", "đáng tiền nhất", "tối ưu nhất", "phù hợp nhất",
        "cái nào tốt hơn", "con nào tốt hơn", "nào tốt hơn", "cái nào hơn", "con nào hơn",
        "trong 3 cái trên", "trong các cái trên", "trong những cái trên",
        "trong 3 con trên", "trong các con trên", "trong số trên",
        "nên chọn cái nào", "nên chọn con nào", "nên mua cái nào", "nên mua con nào",
        "nên lấy cái nào", "nên lấy con nào", "chọn cái nào", "chọn con nào",
        "lấy cái nào", "lấy con nào", "chốt con nào", "chốt cái nào", "chốt 1 con", "chọn 1 con",
        "chốt đơn", "chốt hạ", "chọn giúp", "chốt giúp", "chốt hộ", "chọn hộ"
    ]
    compare_pool_keywords = [
        "vừa nêu", "vừa rồi", "các cái trên", "những cái trên", "các con trên", "những con trên",
        "3 con trên", "3 cái trên", "cả 3", "so sánh 3", "so sánh các", "so sánh những",
        "so sánh với cái vừa nêu", "mấy con trên", "mấy cái trên"
    ]
    import re as _re_pick
    orig_q_low = str((state.get("metadata") or {}).get("original_query") or "").lower().strip()
    q_pick_check = f"{q_lower} {orig_q_low}"
    is_pick_query = any(kw in q_pick_check for kw in pick_keywords) or bool(
        _re_pick.search(
            r"(?:cái|con|card|cpu|gpu|vga|mẫu|chiếc|em)\s+nào\b.{0,40}\b(?:tốt\s*hơn|mạnh\s*hơn|ngon\s*hơn|ổn\s*hơn|hợp\s*hơn|đáng\s*(?:mua|tiền)|tốt\s*nhất|mạnh\s*nhất|nên\s*(?:chọn|mua|lấy))\b",
            q_pick_check,
        )
    )
    is_compare_pool_query = any(kw in q_pick_check for kw in compare_pool_keywords)

    # 1. Giải quyết đại từ chỉ định nếu có (ví dụ: 'con ban đầu', 'con này', 'card đó')
    resolved_pronoun_comp = agent_memory.resolve_pronoun_reference(session_id, query)

    # 2. Bóc tách linh kiện từ query hiện tại
    query_comps = []
    noise_tokens = {
        "linh kiện", "sản phẩm", "cái nào", "con nào", "cái", "con", "3 cái", "3 con",
        "vừa nêu", "cái vừa nêu", "các cái vừa nêu", "những cái vừa nêu", "none", "", "linh kien", "san pham"
    }

    # 2.1 Ưu tiên bóc tách trực tiếp từ câu hỏi hiện tại (tách theo 'và/vs/hay/với' + regex có giới hạn),
    # tránh bị ô nhiễm bởi danh sách 8 linh kiện của cấu hình PC vừa build ở lượt trước.
    import re
    orig_q = (state.get("metadata") or {}).get("original_query") or query
    active_q = orig_q if re.search(r"\b(?:và|va|vs|versus|hay|với)\b", orig_q, re.IGNORECASE) else query

    # 2.1a Tách bằng liên từ trong câu hỏi hiện tại: 'và', 'vs', 'versus', 'hay', 'với'
    parts = re.split(r"\s+(?:và|va|vs|versus|hay|hoặc|với)\s+", active_q, flags=re.IGNORECASE)
    if len(parts) >= 2:
        tail_strip_re = re.compile(
            r"\s*(?:có\s+gì\s+khác\s+nhau|khác\s+gì\s+nhau|khác\s+nhau\s+(?:gì|ở\s+đâu|chỗ\s+nào|như\s+thế\s+nào)|"
            r"nên\s+(?:chọn|mua|lấy)\s+(?:con|cái)\s+nào|(?:con|cái)\s+nào\s+(?:tốt|ngon|mạnh)\s+hơn|"
            r"thì\s+sao|thế\s+nào|hơn|nhỉ|ạ|vậy|\?)\s*$",
            flags=re.IGNORECASE,
        )
        head_strip_re = re.compile(
            r"^(?:hãy\s+)?(?:so\s+sánh(?:\s+cho\s+(?:tôi|mình|em))?|giữa|cho\s+(?:tôi|mình|em)\s+(?:hỏi|biết|so\s+sánh)|hỏi\s+về)\s+",
            flags=re.IGNORECASE,
        )
        for part in parts[:4]:
            clean_p = part.replace("**", "").replace("*", "").replace("`", "").strip()
            clean_p = head_strip_re.sub("", clean_p).strip()
            clean_p = tail_strip_re.sub("", clean_p).strip()
            if clean_p and clean_p.lower() not in noise_tokens:
                sub_comp = get_component_by_name(clean_p)
                if sub_comp and not any(existing.get("name") == sub_comp.get("name") for existing in query_comps):
                    query_comps.append(sub_comp)

    # 2.1b Bóc tách bằng Regex nhận diện họ phần cứng có giới hạn rõ (không nuốt sang vế sau)
    if len(query_comps) < 2:
        hw_regex = (
            r"\b(?:rtx\s*\d{4}(?:\s*(?:ti|super))?|gtx\s*\d{4}(?:\s*(?:ti|super))?|"
            r"(?:radeon\s*)?rx\s*\d{4}(?:\s*xt[x]?)?|"
            r"(?:intel\s*)?(?:core\s*)?i[3579][\-\s]*\d{4,5}[a-z]*|"
            r"(?:amd\s*)?ryzen\s*[3579]\s*\d{4}[a-z0-9]*|"
            r"b[67]60m?|b[456]50m?|h610m?|z[67]90|a520m?|ak[46]00|cr-?1000)\b"
        )
        matches = re.findall(hw_regex, active_q, flags=re.IGNORECASE)
        for m in matches:
            clean_m = m.strip()
            if clean_m.lower() not in noise_tokens:
                sub_comp = get_component_by_name(clean_m)
                if sub_comp and not any(existing.get("name") == sub_comp.get("name") for existing in query_comps):
                    query_comps.append(sub_comp)

    # 2.2 Dùng metadata từ Router nếu vẫn thiếu (chỉ nhận tối đa 4 linh kiện, loại bỏ danh sách 8 món build PC)
    if len(query_comps) < 2:
        meta_comps = state.get("metadata", {}).get("extracted_entities", {}).get("components", [])
        if meta_comps and isinstance(meta_comps, list) and len(meta_comps) <= 4:
            for c_raw in meta_comps:
                clean_raw = str(c_raw).replace("**", "").replace("*", "").replace("`", "").strip()
                if clean_raw.lower() in noise_tokens:
                    continue
                sub = get_component_by_name(clean_raw)
                if sub and not any(existing.get("name") == sub.get("name") for existing in query_comps):
                    query_comps.append(sub)

    # 2.3 Thử làm sạch tiền tố / hậu tố so sánh ("thế còn so với RTX 3060 thì sao" -> "RTX 3060")
    if len(query_comps) < 2:
        cleaned_p = re.sub(r"^(?:thế\s+)?(?:còn\s+)?(?:so\s+)?(?:với|vs)\s+", "", query, flags=re.IGNORECASE).strip()
        cleaned_p = re.sub(r"\s*(?:thì\s+sao|thế\s+nào|thì\s+thế\s+nào|hơn|nhỉ|ạ|vậy|\?)\s*$", "", cleaned_p, flags=re.IGNORECASE).strip()
        if len(cleaned_p) >= 3 and cleaned_p.lower() not in noise_tokens:
            sub_comp = get_component_by_name(cleaned_p)
            if sub_comp and not any(existing.get("name") == sub_comp.get("name") for existing in query_comps):
                query_comps.append(sub_comp)

    # 2.5 Khớp chuỗi trực tiếp trên đồ thị Neo4j
    if len(query_comps) < 2:
        match_query = """
        MATCH (n)
        WHERE (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage)
          AND (toLower($q) CONTAINS toLower(n.name) OR (n.model IS NOT NULL AND toLower($q) CONTAINS toLower(n.model)))
        RETURN labels(n)[0] AS category, n { .* } AS component
        ORDER BY size(n.name) DESC
        LIMIT 3
        """
        records = neo4j_db.execute_query(match_query, {"q": query})
        for r in records:
            c = r["component"]
            c["category"] = r["category"]
            if not any(existing.get("name") == c.get("name") for existing in query_comps):
                query_comps.append(c)


    # 3. Phân nhánh xử lý theo chuỗi so sánh đa lượt (Multi-turn Comparison):

    # TRƯỜNG HỢP A: Quyết định chọn con tốt nhất hoặc so sánh tất cả các lựa chọn trong candidate_pool
    if (is_pick_query or is_compare_pool_query) and len(query_comps) < 2 and candidate_pool:
        for c_name in candidate_pool:
            c_node = get_component_by_name(c_name)
            if c_node and not any(existing.get("name") == c_node.get("name") for existing in components):
                components.append(c_node)

    # TRƯỜNG HỢP B: Chuỗi so sánh nối tiếp với 1 linh kiện mới ("Thế còn so với RTX 3060", "Còn RX 7600 thì sao")
    elif len(query_comps) == 1 and (anchor_name or resolved_pronoun_comp):
        new_comp = query_comps[0]
        ref_comp_name = resolved_pronoun_comp or anchor_name
        ref_node = get_component_by_name(ref_comp_name) if ref_comp_name else None

        if ref_node and ref_node.get("name") != new_comp.get("name"):
            # Đối đầu giữa Anchor mốc và Linh kiện mới đem vào
            components = [ref_node, new_comp]
            agent_memory.update_comparison_context(
                session_id=session_id,
                base_component=ref_node.get("name"),
                target_component=new_comp.get("name"),
                candidate_pool=[ref_node.get("name"), new_comp.get("name")],
                pair=(ref_node.get("name"), new_comp.get("name"))
            )
        else:
            components = [new_comp]

    # TRƯỜNG HỢP C: Người dùng dùng đại từ chỉ định mà không nêu tên mới ("so với con ban đầu", "card đó thế nào")
    elif len(query_comps) == 0 and resolved_pronoun_comp:
        resolved_node = get_component_by_name(resolved_pronoun_comp)
        if resolved_node:
            components.append(resolved_node)
            if anchor_name and anchor_name != resolved_node.get("name"):
                anchor_node = get_component_by_name(anchor_name)
                if anchor_node:
                    components.insert(0, anchor_node)

    # TRƯỜNG HỢP D: Người dùng chỉ định từ 2 linh kiện trở lên (Khởi tạo cặp đối đầu mới)
    elif len(query_comps) >= 2:
        components = query_comps
        c_names = [c["name"] for c in components if c.get("name")]
        agent_memory.update_comparison_context(
            session_id=session_id,
            base_component=c_names[0],
            target_component=c_names[1],
            candidate_pool=c_names,
            pair=(c_names[0], c_names[1])
        )

    # TRƯỜNG HỢP E: Kế thừa từ candidate_pool hoặc recent_components nếu chưa đủ 2 linh kiện
    if len(components) < 2 and not is_pick_query:
        pool = agent_memory.get_candidate_pool(session_id)
        for r_name in pool:
            sub = get_component_by_name(r_name)
            if sub and not any(existing.get("name") == sub.get("name") for existing in components):
                components.append(sub)
            if len(components) >= 3:
                break

    # Nếu vẫn chưa đủ, quét qua toàn bộ lịch sử tin nhắn bot trong session
    if len(components) < 2 and not is_pick_query:
        history = agent_memory.get_history(session_id)
        for msg in reversed(history):
            if msg.get("role") in ("assistant", "bot"):
                text = msg.get("content", "")
                extracted = agent_memory.extract_components_from_text(text)
                for e_name in extracted:
                    clean_e = str(e_name).replace("**", "").replace("*", "").replace("`", "").strip()
                    if clean_e.lower() in noise_tokens:
                        continue
                    sub = get_component_by_name(clean_e)
                    if sub and not any(existing.get("name") == sub.get("name") for existing in components):
                        components.append(sub)
                    if len(components) >= 3:
                        break
            if len(components) >= 2:
                break

    from src.services.live_store_client import overlay_live_store_stock
    overlay_live_store_stock(components)
    return {
        "comparison_result": {
            "components": components,
            "query": query
        },
        "execution_route": "langgraph_component_comparison"
    }



def node_upgrade_consultation_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2H (Single Component Upgrade & Purchase Consultation):
    Tư vấn mua lẻ hoặc nâng cấp 1-2 linh kiện theo ngân sách.
    Tự động nhận diện linh kiện đang dùng của khách để TUYỆT ĐỐI KHÔNG tư vấn cải lùi (downgrade).
    Kết hợp Neo4j Knowledge Graph và LLM chuyên sâu để đưa ra lộ trình nâng cấp thực tế,
    đáng tiền nhất và cảnh báo chuẩn xác về nguồn PSU / tương thích vỏ case.
    """
    query = state.get("user_query", "")
    budget = state.get("budget_vnd", 0)
    session_id = state.get("session_id", "default_user")

    # Nạp bộ cấu hình 8 món đang có trong phiên để hậu kiểm tương thích khi nâng cấp / hạ cấp
    from src.agents.memory import agent_memory as _am_upgrade
    _raw_build_ctx = (_am_upgrade.get_build_context(session_id) or {}).get("components") or {}
    active_build_comps: Dict[str, str] = {}
    if isinstance(_raw_build_ctx, dict):
        for slot_k, slot_v in _raw_build_ctx.items():
            if slot_k in ("CPU", "GPU", "Mainboard", "RAM", "PSU", "Cooler", "Case", "Storage") and slot_v:
                active_build_comps[slot_k] = str(slot_v).strip()

    # 1. Trích xuất ngân sách nếu state chưa có
    if not budget or budget == 0:
        extracted_b = parse_vietnamese_budget(query)
        if extracted_b and extracted_b > 0:
            budget = extracted_b

    # 2. Phát hiện linh kiện hiện tại của khách (Base/Current Component) vs Linh kiện mục tiêu muốn nâng cấp (Target Component)
    curr_comp = None
    curr_comp_name = None
    curr_score = 0.0

    # Quét cụm từ chỉ định linh kiện hiện tại (Current / Base Component)
    import re
    base_match = re.search(
        r"(?:đang dùng|đang xài|từ con|từ cái|từ|máy có|cấu hình hiện tại)\s+([a-zA-Z0-9\s\-]{3,25}?)(?:[,.\n]|\s+(?:muốn|cần|lên|sang|tầm|ngân sách|để|thì)|$)",
        query,
        re.IGNORECASE
    )
    if base_match:
        potential_name = base_match.group(1).strip()
        curr_comp = get_component_by_name(potential_name)

    # Nhận diện linh kiện mục tiêu khách muốn nâng cấp lên (Target Component / Keyword)
    target_keyword = None
    target_match = re.search(
        r"(?:lên|sang|muốn nâng cấp|cần nâng cấp|nâng cấp lên|nâng cấp|mua|thay bằng|đổi sang)\s+([a-zA-Z0-9\s\-]{3,25}?)(?:[,.\n]|\s+(?:với|tầm|ngân sách|khoảng|giá|hết)|$)",
        query,
        re.IGNORECASE
    )
    if target_match:
        candidate_kw = target_match.group(1).strip()
        if candidate_kw.lower() not in ["vga", "card", "cpu", "chip", "ram", "ssd", "main", "nguồn", "psu", "tản"]:
            target_keyword = normalize_model_spacing(candidate_kw)

    if not curr_comp and not target_keyword:
        hw_tokens = re.findall(
            r"\b(?:rtx\s*\d{3,4}|gtx\s*\d{3,4}|rx\s*\d{3,4}|i[3579][ -]?\d{4,5}\w*|ryzen\s*[3579]\s*\d{4}\w*|b[67]60|b[456]50|h610)\b",
            query,
            re.IGNORECASE
        )
        for t in hw_tokens:
            norm_t = normalize_model_spacing(t.strip())
            # Nếu người dùng nói "nâng cấp [mã]" -> đó là target_keyword!
            if any(k in query.lower() for k in ["lên", "sang", "muốn", "nâng cấp", "cần"]):
                target_keyword = norm_t
                break
            else:
                c_candidate = get_component_by_name(norm_t)
                if c_candidate:
                    curr_comp = c_candidate
                    break
    elif not curr_comp and target_keyword:
        # Nếu đã có target_keyword mà còn token khác (ví dụ: "từ 1650 lên 4060"), tìm curr_comp từ các token khác
        hw_tokens = re.findall(
            r"\b(?:rtx\s*\d{3,4}|gtx\s*\d{3,4}|rx\s*\d{3,4}|i[3579][ -]?\d{4,5}\w*|ryzen\s*[3579]\s*\d{4}\w*|b[67]60|b[456]50|h610)\b",
            query,
            re.IGNORECASE
        )
        for t in hw_tokens:
            norm_t = normalize_model_spacing(t.strip())
            if norm_t.lower() not in target_keyword.lower() and target_keyword.lower() not in norm_t.lower():
                c_candidate = get_component_by_name(norm_t)
                if c_candidate:
                    curr_comp = c_candidate
                    break

    # 3. Xác định linh kiện mục tiêu cần nâng cấp (target_category)
    query_lower = query.lower()
    target_category = None

    extracted_cat = state.get("metadata", {}).get("extracted_entities", {}).get("category")
    if extracted_cat and str(extracted_cat).strip():
        c_clean = str(extracted_cat).strip().lower()
        target_category = CATEGORY_ALIASES.get(c_clean)

    if not target_category:
        if any(k in query_lower for k in ["tản nhiệt", "tản", "cooler", "fan cpu", "quạt tản", "aio", "tản nước", "tản khí"]):
            target_category = "Cooler"
        elif any(k in query_lower for k in ["vỏ case", "vỏ máy", "thùng máy", "case", "chassis"]):
            target_category = "Case"
        elif any(k in query_lower for k in ["nguồn", "psu", "bộ nguồn"]):
            target_category = "PSU"
        elif any(k in query_lower for k in ["main", "bo mạch", "mainboard", "motherboard"]):
            target_category = "Mainboard"
        elif any(k in query_lower for k in ["ram", "bộ nhớ", "thanh ram"]):
            target_category = "RAM"
        elif any(k in query_lower for k in ["ssd", "ổ cứng", "nvme", "m2", "storage", "hdd"]):
            target_category = "Storage"
        elif any(k in query_lower for k in ["bàn phím", "bàn phím cơ", "phím cơ", "keyboard"]):
            target_category = "Keyboard"
        elif any(k in query_lower for k in ["tai nghe", "loa", "âm thanh", "headphone", "audio"]):
            target_category = "Audio"
        elif any(k in query_lower for k in ["cpu", "chip", "vi xử lý", "processor"]):
            target_category = "CPU"
        elif any(k in query_lower for k in ["vga", "gpu", "card màn hình", "card đồ họa", "card rời", "card"]):
            target_category = "GPU"
        elif any(k in query_lower for k in ["chuột", "mouse", "lót chuột", "mousepad", "pad chuột"]):
            target_category = "Mouse"
        elif any(k in query_lower for k in ["màn hình", "monitor", "man hinh"]):
            target_category = "Monitor"
        elif any(k in query_lower for k in ["wifi", "router", "mesh", "bộ phát", "dây mạng"]):
            target_category = "Networking"
        elif any(k in query_lower for k in ["laptop", "máy tính xách tay", "macbook"]):
            target_category = "Laptop"
        elif any(k in query_lower for k in ["phần mềm", "windows", "office", "bản quyền", "antivirus", "diệt virus"]):
            target_category = "Software"
        elif target_keyword:
            tk_low = target_keyword.lower()
            if any(k in tk_low for k in ["rtx", "gtx", "rx", "arc", "geforce"]):
                target_category = "GPU"
            elif any(k in tk_low for k in ["i3", "i5", "i7", "i9", "ryzen", "core"]):
                target_category = "CPU"
            elif any(k in tk_low for k in ["b760", "b650", "h610", "z790", "a520"]):
                target_category = "Mainboard"
            elif any(k in tk_low for k in ["ddr4", "ddr5"]):
                target_category = "RAM"
        elif curr_comp:
            target_category = curr_comp.get("category", "GPU")
        else:
            cat_guess, _, _ = _extract_category_and_keywords(query)
            target_category = cat_guess or "GPU"

    if not curr_comp and target_category in active_build_comps and active_build_comps.get(target_category):
        curr_comp_name = active_build_comps[target_category]
        curr_comp = get_component_by_name(curr_comp_name)

    if curr_comp:
        curr_comp_name = curr_comp.get("name")
        curr_score = float(curr_comp.get("expert_score") or 7.0)

    # 4. Kiểm tra yêu cầu liệt kê danh mục sản phẩm theo ngân sách
    listing_keywords = [
        "liệt kê", "danh sách", "có những", "có các", "các dòng", "các loại", "tất cả các",
        "những mẫu", "mẫu nào", "danh mục", "bên shop có", "có bán những", "tìm các", "xem các"
    ]
    if any(kw in query_lower for kw in listing_keywords):
        meta_entities = state.get("metadata", {}).get("extracted_entities", {})
        _, _, keyword = _extract_category_and_keywords(query, meta_entities)
        catalog_comps = search_components_catalog(
            category=target_category,
            max_price=budget if (budget and budget > 0) else None,
            keyword=keyword,
            limit=12
        )
        if catalog_comps:
            return {
                "upgrade_result": {
                    "target_category": target_category,
                    "budget_vnd": budget,
                    "candidates": catalog_comps,
                    "query": query,
                    "is_catalog_list": True
                },
                "execution_route": "langgraph_upgrade_consultation"
            }

    # 5. Truy vấn danh sách ứng viên nâng cấp từ Neo4j Knowledge Graph:
    candidates = []
    if target_keyword:
        target_comps = search_components_catalog(
            category=target_category,
            keyword=target_keyword,
            max_price=budget if (budget and budget > 0) else None,
            limit=10
        )
        if target_comps:
            candidates = target_comps
        elif budget and budget > 0:
            unbudgeted_comps = search_components_catalog(
                category=target_category,
                keyword=target_keyword,
                limit=4
            )
            if unbudgeted_comps:
                candidates = unbudgeted_comps

    if not candidates:
        candidates = get_components_by_category(
            category=target_category,
            max_price=budget if (budget and budget > 0) else None,
            sort_by="performance",
            limit=10
        )
        if not candidates and budget and budget > 0:
            candidates = get_components_by_category(
                category=target_category,
                max_price=int(budget),
                sort_by="value",
                limit=6
            )
        if not candidates and budget and budget > 0:
            candidates = get_components_by_category(
                category=target_category,
                sort_by="price_asc",
                limit=4
            )

    # Nhận diện yêu cầu giảm cấp / tiết kiệm chi phí tường minh
    is_explicit_downgrade = any(
        k in query_lower
        for k in ["giảm", "hạ ", "hạ xuống", "rẻ hơn", "tiết kiệm", "cắt giảm", "bớt tiền", "xuống đời"]
    )

    # Nếu giảm cấp mà chưa có target_keyword và chưa có budget rõ ràng, sắp xếp theo giá tăng dần để ưu tiên phương án rẻ hơn
    if is_explicit_downgrade and not target_keyword and (not budget or budget == 0):
        cheap_cands = get_components_by_category(
            category=target_category,
            sort_by="price_asc",
            limit=10
        )
        if cheap_cands:
            candidates = cheap_cands

    # NGUYÊN TẮC CHỐNG CẢI LÙI (DOWNGRADE PREVENTION RULE):
    # Chỉ chặn cải lùi khi khách KHÔNG chủ động yêu cầu giảm/hạ cấu hình để tiết kiệm chi phí.
    valid_upgrades: List[Dict[str, Any]] = []
    for c in candidates:
        if curr_comp_name and c.get("name") == curr_comp_name:
            continue
        if not is_explicit_downgrade:
            c_score = float(c.get("expert_score") or 7.5)
            if target_category == "GPU" and curr_comp:
                curr_vram = curr_comp.get("vram_gb") or 4
                cand_vram = c.get("vram_gb") or 4
                # Chặn GTX 1650 hoặc GT 1030 khi khách đang dùng GTX 1660 / 1660 Ti / RTX
                if "1650" in c.get("name", "") and any(k in curr_comp_name.lower() for k in ["1660", "2060", "3060", "4060", "rx 6"]):
                    continue
                if c_score < curr_score - 0.2 and cand_vram <= curr_vram:
                    continue
            elif curr_comp and c_score < curr_score - 0.2:
                continue

        valid_upgrades.append(c)

    # 5b. HẬU KIỂM TƯƠNG THÍCH NEO4J VỚI 7 LINH KIỆN CÒN LẠI TRONG BỘ PC 8 MÓN (nếu có active build trong phiên)
    build_reaudit_active = False
    build_reaudit_summary = None
    core_pc_slots = ("CPU", "GPU", "Mainboard", "RAM", "PSU", "Cooler", "Case", "Storage")
    pool_to_audit = list((valid_upgrades or candidates)[:8])

    # Bổ sung ứng viên cùng chuẩn RAM/Socket với Mainboard đang dùng (nếu khách không chỉ định ngược chuẩn)
    if active_build_comps.get("Mainboard") and target_category in ("RAM", "CPU"):
        mb_info = get_component_by_name(active_build_comps["Mainboard"]) or {}
        mb_name_low = str(mb_info.get("name") or active_build_comps["Mainboard"]).lower()
        extra_compat_cands: List[Dict[str, Any]] = []
        if target_category == "RAM":
            req_ram = str(mb_info.get("ram_type") or "").strip().upper()
            if not req_ram:
                if "ddr4" in mb_name_low:
                    req_ram = "DDR4"
                elif "ddr5" in mb_name_low:
                    req_ram = "DDR5"
            explicit_opposite_ram = (
                (req_ram == "DDR4" and "ddr5" in query_lower)
                or (req_ram == "DDR5" and "ddr4" in query_lower)
            )
            if req_ram and not explicit_opposite_ram:
                extra_compat_cands = search_components_catalog(
                    category="RAM",
                    keyword=req_ram,
                    max_price=budget if (budget and budget > 0) else None,
                    limit=8,
                )
        elif target_category == "CPU" and not target_keyword:
            req_socket = str(mb_info.get("socket") or "").strip()
            if req_socket:
                extra_compat_cands = search_components_catalog(
                    category="CPU",
                    keyword=req_socket,
                    max_price=budget if (budget and budget > 0) else None,
                    limit=8,
                )
        if extra_compat_cands:
            seen_names = {str(x.get("name") or "").strip().lower() for x in extra_compat_cands}
            merged_pool = list(extra_compat_cands)
            for item_p in pool_to_audit:
                nm_p = str(item_p.get("name") or "").strip().lower()
                if nm_p and nm_p not in seen_names:
                    merged_pool.append(item_p)
                    seen_names.add(nm_p)
            pool_to_audit = merged_pool[:12]

    if len(active_build_comps) >= 2 and target_category in core_pc_slots and pool_to_audit:
        build_reaudit_active = True
        compat_ok_list: List[Dict[str, Any]] = []
        compat_fail_list: List[Dict[str, Any]] = []
        for c in pool_to_audit:
            swapped = {**active_build_comps, target_category: c.get("name")}
            try:
                audit = validate_pc_build_rules(
                    cpu_name=swapped.get("CPU"),
                    main_name=swapped.get("Mainboard"),
                    ram_name=swapped.get("RAM"),
                    gpu_name=swapped.get("GPU"),
                    psu_name=swapped.get("PSU"),
                    cooler_name=swapped.get("Cooler"),
                    case_name=swapped.get("Case"),
                )
                c_errors = list(audit.get("failed_rules") or [])
                c_warns = list(audit.get("warnings") or [])
            except Exception as audit_err:
                c_errors = []
                c_warns = [f"Không thể hoàn tất kiểm toán tự động: {audit_err}"]
            c_copy = dict(c)
            c_copy["compat_errors"] = c_errors
            c_copy["compat_warnings"] = c_warns
            c_copy["compat_ok"] = len(c_errors) == 0
            if c_copy["compat_ok"]:
                compat_ok_list.append(c_copy)
            else:
                compat_fail_list.append(c_copy)

        final_candidates = compat_ok_list[:4] if compat_ok_list else (compat_ok_list + compat_fail_list)[:4]
        build_reaudit_summary = {
            "active_slots": active_build_comps,
            "target_category": target_category,
            "is_explicit_downgrade": is_explicit_downgrade,
            "audited_count": len(pool_to_audit),
            "compatible_count": len(compat_ok_list),
            "incompatible_count": len(compat_fail_list),
        }
    else:
        final_candidates = valid_upgrades[:4] if valid_upgrades else candidates[:4]

    # Kiểm tra xem toàn bộ ứng viên có vượt quá ngân sách khách yêu cầu không
    all_exceed_budget = bool(budget and budget > 0 and final_candidates and all((c.get("price_vnd") or 0) > budget for c in final_candidates))

    # 6. Gọi LLM chuyên gia để tổng hợp báo cáo tư vấn nâng cấp chuyên sâu
    from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
    llm = get_direct_fast_llm()
    llm_analysis = None
    if llm and final_candidates:
        try:
            from src.agents.memory import agent_memory
            conv_context = agent_memory.get_conversation_context_str(session_id=session_id, limit=4)

            cand_summaries = []
            for idx, c in enumerate(final_candidates, 1):
                p_str = f"{c.get('price_vnd', 0):,} VND" if c.get('price_vnd') else "Liên hệ"
                sc = c.get('expert_score', '8.5')
                vram = f"{c.get('vram_gb')}GB {c.get('vram_type', '')}" if c.get('vram_gb') else ""
                cores = f"{c.get('cores')}C/{c.get('threads', '')}T" if c.get('cores') else ""
                psu_req = f"Nguồn tối thiểu {c.get('recommended_psu_w')}W" if c.get('recommended_psu_w') else ""
                pros = c.get('uu_diem') or c.get('pros') or ""
                cons = c.get('nhuoc_diem') or c.get('cons') or ""
                compat_line = ""
                if build_reaudit_active:
                    if c.get("compat_ok"):
                        warn_txt = f" (Lưu ý: {'; '.join(c.get('compat_warnings', [])[:2])})" if c.get("compat_warnings") else ""
                        compat_line = f"\n   - Kiểm định tương thích với 7 linh kiện còn lại: ✅ Tương thích 100%{warn_txt}"
                    else:
                        compat_line = (
                            f"\n   - Kiểm định tương thích với 7 linh kiện còn lại: ⚠️ XUNG ĐỘT CẦN ĐỔI KÈM: "
                            f"{'; '.join(c.get('compat_errors', []))}"
                        )
                cand_summaries.append(
                    f"Phương án {idx}: **{c.get('name')}**\n"
                    f"   - Giá bán: {p_str}\n"
                    f"   - Điểm chuyên gia: {sc}/10\n"
                    f"   - Thông số: {vram or cores}\n"
                    f"   - Yêu cầu nguồn/kỹ thuật: {psu_req}\n"
                    f"   - Ưu điểm: {pros}\n"
                    f"   - Nhược điểm/Lưu ý: {cons}{compat_line}"
                )
            cand_text = "\n\n".join(cand_summaries)

            curr_text = f"- Linh kiện hiện tại của khách: **{curr_comp_name}** (Điểm chuyên gia: {curr_score}/10, VRAM: {curr_comp.get('vram_gb', 'N/A')}GB)" if curr_comp else "- Linh kiện hiện tại: Khách muốn tìm mua hoặc nâng cấp trong phân khúc này."
            if build_reaudit_active:
                slots_lines = "\n".join(f"  + {k}: {v}" for k, v in active_build_comps.items())
                curr_text += f"\n- Toàn bộ cấu hình 8 món hiện tại trong phiên (đã được hậu kiểm chéo):\n{slots_lines}"

            is_pc_part = target_category in ["CPU", "GPU", "Mainboard", "RAM", "Storage", "PSU", "Cooler", "Case"]
            category_title = target_category.upper() if target_category else "SẢN PHẨM"

            if all_exceed_budget:
                min_p = min((c.get("price_vnd") or 0) for c in final_candidates)
                min_p_str = f"{min_p:,} VND" if min_p > 0 else "cao hơn"
                budget_guidance = (
                    f"LƯU Ý QUAN TRỌNG VỀ GIÁ & THÁI ĐỘ:\n"
                    f"- Ngân sách khách mong muốn: ~{budget:,} VND.\n"
                    f"- Tại cửa hàng, phân khúc {target_category} hiện có mức giá khởi điểm từ khoảng {min_p_str}.\n"
                    f"- HÃY GIẢI THÍCH NHẸ NHÀNG, CHÂN THÀNH VÀ THÂN THIỆN: Nói rõ tình trạng giá sàn của dòng sản phẩm này hiện tại và gợi ý các mẫu gần tầm giá nhất hiện có để khách cân nhắc.\n"
                    f"- TUYỆT ĐỐI KHÔNG sử dụng từ ngữ cảnh báo cứng nhắc hay tiêu cực như 'Cảnh báo minh bạch', 'Cảnh báo', 'Cải lùi', 'vượt xa ngân sách'.\n"
                    f"- TUYỆT ĐỐI 100% TIẾNG VIỆT THUẦN TÚY, KHÔNG ĐƯỢC CHÈN BẤT KỲ KÝ TỰ CHỮ HÁN / TIẾNG TRUNG NÀO (ví dụ không viết 传统, 键, 性能...).\n"
                )
                sec2_title = "#### 📦 2. Các phương án tham khảo gần tầm giá nhất tại cửa hàng:"
            else:
                budget_guidance = (
                    f"LƯU Ý: Các sản phẩm dưới đây nằm trong phân khúc ngân sách hoặc tối ưu chi phí cho khách hàng.\n"
                    f"- Tư vấn nhiệt tình, nêu rõ ưu điểm từng sản phẩm.\n"
                    f"- TUYỆT ĐỐI 100% TIẾNG VIỆT THUẦN TÚY, KHÔNG ĐƯỢC CHÈN BẤT KỲ KÝ TỰ CHỮ HÁN / TIẾNG TRUNG NÀO.\n"
                )
                sec2_title = "#### 📦 2. Các phương án sáng giá nhất trong ngân sách:"

            tech_compat_section = (
                "#### ⚙️ 3. Kiểm tra tương thích nguồn & Vỏ case:\n"
                "[Yêu cầu công suất nguồn PSU, kích thước vỏ case, nghẽn cổ chai nếu có]\n\n"
                "#### 🏆 4. Lời khuyên chốt (Verdict):\n"
                "[Khuyên dùng con nào có tỷ lệ P/P cao nhất]"
            ) if is_pc_part else (
                "#### 🏆 3. Lời khuyên chốt (Verdict):\n"
                "[Gợi ý phương án phù hợp nhất hoặc lời khuyên cân nhắc]"
            )

            sys_prompt = (
                "Bạn là Chuyên gia Tư vấn Phần cứng PC & Gaming Gear của hệ thống TechShop.\n"
                "Nhiệm vụ của bạn là tư vấn phương án sản phẩm/linh kiện THỰC TẾ, CHÍNH XÁC, ân cần và chuyên nghiệp, dựa trên danh sách sản phẩm thực tế có sẵn tại cửa hàng.\n\n"
                "NGUYÊN TẮC BẮT BUỘC:\n"
                "1. NGÔN NGỮ: Bắt buộc 100% Tiếng Việt tự nhiên, chuẩn mực. TUYỆT ĐỐI KHÔNG sử dụng ký tự chữ Hán / tiếng Trung Quốc.\n"
                "2. THÁI ĐỘ: Thân thiện, tôn trọng khách hàng, lịch sự, ân cần như nhân viên tư vấn tận tâm. Không dùng các tiêu đề cảnh báo cứng nhắc.\n"
                "3. TUYỆT ĐỐI BẢO MẬT HỆ THỐNG: TUYỆT ĐỐI KHÔNG nhắc đến các từ nội bộ như 'Neo4j', 'Knowledge Graph', 'CSDL', 'Database' hoặc 'danh sách Neo4j' trước mặt khách hàng. Hãy luôn gọi tự nhiên là 'kho hàng TechShop' hoặc 'danh sách sản phẩm chính hãng'.\n"
                "4. GIẢI THÍCH THUẬT NGỮ DỄ HIỂU: Khi tư vấn bàn phím, chuột, tai nghe, màn hình hoặc linh kiện phần cứng, hãy giải thích ngắn gọn, tự nhiên bằng ngôn ngữ gần gũi để khách hàng dễ hiểu:\n"
                "   - Bàn phím cơ: switch Linear (gõ mượt, êm ái, không khấc cản, không gây ồn), switch Tactile (có khấc phản hồi êm tay khi nhấn, cân bằng tốt giữa gõ văn bản và chơi game), switch Clicky (có khấc nảy và phát tiếng 'click' đanh rõ ràng); Layout: Full-size (104 phím có cụm số tiện nhập liệu), Tenkeyless/TKL (87 phím lược bỏ cụm số giúp bàn gọn hơn), 68/84 phím (rút gọn tối đa, dễ mang theo di chuyển).\n"
                "   - Chuột & Tai nghe: DPI (độ nhạy con trỏ chuột), Polling rate (tần số quét tín hiệu), Driver âm thanh (màng loa).\n"
                "   - Linh kiện PC: Socket (chân cắm CPU tương thích với bo mạch chủ), Bus RAM (tốc độ truyền tải dữ liệu của bộ nhớ), PCIe (khe cắm tốc độ cao cho card đồ họa và ổ cứng SSD).\n"
                "5. SẢN PHẨM: CHỈ sử dụng các sản phẩm có trong [DANH SÁCH SẢN PHẨM CÓ SẴN TẠI CỬA HÀNG] được cung cấp dưới đây, giữ nguyên giá bán thực tế.\n"
                "6. HẬU KIỂM TƯƠNG THÍCH BẮT BUỘC: TUYỆT ĐỐI KHÔNG khẳng định linh kiện 'tương thích hoàn toàn' nếu mục Kiểm định tương thích ghi nhận xung đột. Phải nêu rõ lỗi xung đột và tư vấn linh kiện cần đổi kèm (Mainboard / RAM / Nguồn PSU / Vỏ case).\n\n"
                f"{budget_guidance}\n"
                "CẤU TRÚC PHẢN HỒI (Markdown chuẩn):\n"
                f"### 🚀 TƯ VẤN NÂNG CẤP {category_title}\n\n"
                "#### 🔍 1. Phân tích nhu cầu & Phân khúc ngân sách:\n"
                "[Phân tích nhu cầu của khách hàng một cách ân cần, giải thích tầm giá và các tiêu chí kỹ thuật bằng ngôn ngữ gần gũi, dễ hiểu]\n\n"
                f"{sec2_title}\n"
                "[Trình bày từng phương án từ danh sách sản phẩm theo định dạng:\n"
                "Phương án 1: [Tên sản phẩm đầy đủ]\n"
                "- Giá bán: [Giá] VND\n"
                "- Điểm chuyên gia: [Điểm]/10\n"
                "- Điểm nổi bật & Phân tích: [Lý do lựa chọn, tính năng nổi bật, giải thích switch/kết nối nếu có]]\n\n"
                f"{tech_compat_section}"
            )

            user_msg = (
                f"[THÔNG TIN CẤU HÌNH HIỆN TẠI]:\n{curr_text}\n\n"
                f"[DANH SÁCH SẢN PHẨM CÓ SẴN TẠI CỬA HÀNG]:\n{cand_text}\n\n"
                f"[YÊU CẦU CỦA KHÁCH HÀNG]:\n{query}"
            )
            if conv_context:
                user_msg = f"[LỊCH SỬ TRAO ĐỔI TRƯỚC ĐÓ]:\n{conv_context}\n\n" + user_msg

            messages = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_msg}
            ]
            resp = llm.call(messages)
            if resp and len(resp.strip()) > 50:
                llm_analysis = resp.strip()
        except Exception as e:
            print(f"[node_upgrade_consultation_handler] LLM synthesis error: {e}")

    return {
        "upgrade_result": {
            "target_category": target_category,
            "budget_vnd": budget,
            "candidates": final_candidates,
            "query": query,
            "current_component": curr_comp_name,
            "is_explicit_downgrade": is_explicit_downgrade,
            "build_reaudit_active": build_reaudit_active,
            "build_reaudit_summary": build_reaudit_summary,
            "llm_analysis": llm_analysis
        },
        "execution_route": "langgraph_upgrade_consultation"
    }



def node_general_qa_handler(state: PCBuildState) -> Dict[str, Any]:
    """Ủy quyền sang Conversational Tool-Use RAG Agent thống nhất (giữ nguyên export tương thích ngược)."""
    from src.agents.nodes.conversational_rag_agent import node_conversational_rag_handler
    res = node_conversational_rag_handler(state)
    res["general_qa_result"] = res.get("final_output", "")
    return res


def node_store_policy_handler(state: PCBuildState) -> Dict[str, Any]:
    """Ủy quyền sang Conversational Tool-Use RAG Agent thống nhất (giữ nguyên export tương thích ngược)."""
    from src.agents.nodes.conversational_rag_agent import node_conversational_rag_handler
    res = node_conversational_rag_handler(state)
    res["policy_result"] = {"content": res.get("final_output", ""), "title": "Thông tin Cửa hàng AI Build"}
    return res


def node_crewai_deep_consultation_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 2D (CrewAI Deep Consultation & Upgrade Subsystem):
    Kích hoạt Hội đồng chuyên gia 4 Agent (Proposer A, Proposer B, Critic, Refiner)
    để xử lý các tình huống tư vấn toàn diện, nâng cấp phức tạp và phân tích tương quan P/P.
    """
    query = state.get("user_query", "")
    budget = state.get("budget_vnd", 0)
    session_id = state.get("session_id", "default_user")

    # 0.1 Kiểm tra làm rõ thông tin nếu câu hỏi quá ngắn hoặc thiếu dữ kiện cốt lõi (Clarification First)
    # Nếu phiên đã có ngân sách kế thừa từ lượt build trước -> KHÔNG hỏi lại 3 câu làm rõ!
    from src.services.workload_analyzer import is_vague_pc_request, format_clarification_advisory
    from src.agents.memory import agent_memory as _mem_check
    has_prior_build_ctx = bool((_mem_check.get_build_context(session_id) or {}).get("components")) or bool(budget and budget > 0)
    if not has_prior_build_ctx and is_vague_pc_request(query, budget_vnd=budget):
        clarification_output = format_clarification_advisory()
        try:
            from src.agents.memory import agent_memory
            agent_memory.set_pending_clarification(session_id, query)
            agent_memory.add_message(session_id, role="assistant", content=clarification_output)
        except Exception:
            pass
        return {
            "crewai_report": clarification_output,
            "final_output": clarification_output,
            "execution_route": "clarification_first"
        }

    # 0.2 Kiểm tra tính khả thi của ngân sách trước khi build (Budget Feasibility Check)
    from src.services.workload_analyzer import (
        check_workload_budget_feasibility,
        format_infeasible_budget_advisory,
        build_infeasible_budget_options,
    )
    from src.database.cypher_queries import get_reference_minimum_viable_build
    state_meta = state.get("metadata") or {}
    feasibility = check_workload_budget_feasibility(
        query,
        budget_vnd=budget,
        ignore_fixed_components=bool(state_meta.get("ignore_fixed_components", False)),
        relax_workload_floor=bool(state_meta.get("relax_workload_floor", False)),
    )
    if not feasibility.get("is_feasible", True):
        import math as _math_f
        ref_build = get_reference_minimum_viable_build(feasibility.get("workload_type", "gaming_1080p"))
        # Đồng bộ mức ngân sách tối thiểu với tổng giá thực tế của bảng tham khảo (làm tròn lên bội 100k)
        # để không bao giờ mâu thuẫn giữa mức gợi ý và bảng tổng cộng, và khi khách đồng ý nâng là build được ngay
        if ref_build and isinstance(ref_build, list):
            ref_total = sum(int(c.get("price_vnd") or 0) for c in ref_build)
            if ref_total > 0:
                ref_rounded = int(_math_f.ceil(ref_total / 100_000.0) * 100_000)
                cur_min = int(feasibility.get("min_budget") or 0)
                if ref_rounded > cur_min:
                    feasibility["min_budget"] = ref_rounded
                    cur_b = int(feasibility.get("budget_vnd") or 0)
                    feasibility["shortage"] = max(0, ref_rounded - cur_b)
        advisory_output = format_infeasible_budget_advisory(feasibility, reference_build=ref_build)
        advisory_options = build_infeasible_budget_options(feasibility, original_query=query)
        try:
            from src.agents.memory import agent_memory
            agent_memory.set_pending_options(
                session_id,
                prompt_summary=f"Ngân sách {int(feasibility.get('budget_vnd') or 0):,} VND chưa đủ cho yêu cầu hiện tại",
                options=advisory_options,
            )
            agent_memory.add_message(session_id, role="assistant", content=advisory_output)
        except Exception:
            pass
        return {
            "crewai_report": advisory_output,
            "final_output": advisory_output,
            "execution_route": "budget_infeasible_advisory"
        }

    # Ưu tiên cơ chế Zero-RateLimit: Thực thi trực tiếp quy trình Multi-Agent phân tích song song, phản biện & tinh chỉnh
    # bằng LangGraph StateGraph kết hợp Neo4j (đảm bảo phản hồi tức thì trong ~2-3 giây, triệt tiêu 100% nguy cơ 429 TPM/OTPM)
    use_direct_pipeline = bool(os.getenv("GROQ_API_KEY")) or state.get("framework") != "crewai"

    if use_direct_pipeline:
        print("\n" + "="*80)
        print("🚀 [MULTI-AGENT ADVISOR] BẮT ĐẦU QUY TRÌNH TƯ VẤN CẤU HÌNH PC CHUYÊN SÂU")
        print(f"   Yêu cầu: '{query}' | Ngân sách: {budget:,} VND" if budget else f"   Yêu cầu: '{query}'")
        print("="*80)

        print("\n[BƯỚC 1/5] 📊 Phân tích Workload & Ngưỡng phần cứng cốt lõi (Adequacy Floor)...")
        s0 = {**state, **node_analyze_workload(state)}
        wp = s0.get("workload_profile", {})
        print(f"   ✓ Nhận diện tác vụ: {wp.get('workload_label')} | Trần ngân sách: {wp.get('budget_vnd', 0):,} VND")

        print("\n[BƯỚC 2/5] 🔍 Song song đề xuất 2 phương án (Performance A & Value B) từ Neo4j Knowledge Graph...")
        s1 = {**s0, **node_parallel_propose(s0)}
        proposals = s1.get("proposals", {})
        cand_a = (proposals.get("performance") or proposals.get("balanced") or {}).get("components", {})
        cand_b = (proposals.get("value") or proposals.get("balanced") or {}).get("components", {})
        print(f"   ✓ Phương án A (Hiệu năng): {cand_a.get('CPU', 'N/A')} | {cand_a.get('GPU', 'N/A')}")
        print(f"   ✓ Phương án B (Tối ưu P/P): {cand_b.get('CPU', 'N/A')} | {cand_b.get('GPU', 'N/A')}")

        print("\n[BƯỚC 3/5] ⚖️ Hội đồng Critic phản biện kỹ thuật (Socket, RAM Type, TDP, Form Factor)...")
        s2 = {**s1, **node_critic_debate(s1)}
        cr = s2.get("critique_report", {})
        crit_issues = cr.get("critical_issues", [])
        if crit_issues:
            print(f"   ⚠️ Phát hiện {len(crit_issues)} điểm rủi ro cần xử lý: {crit_issues[:2]}")
        else:
            print("   ✓ Kiểm toán tương thích vật lý hoàn tất: Không có xung đột phần cứng nghiêm trọng.")

        print("\n[BƯỚC 4/5] 🛠️ Refiner tối ưu hóa, tái phân bổ ngân sách dôi dư & khóa danh mục linh kiện...")
        s3 = {**s2, **node_refiner_adjust(s2)}
        print("   ✓ Hoàn tất chuẩn hóa danh mục 8 linh kiện từ CSDL Neo4j.")

        print("\n[BƯỚC 5/5] 🧠 Chuyên gia Trưởng (Groq LLM) thẩm định & đưa ra phán quyết chuyên môn...")
        s4 = {**s3, **node_finalize_verdict(s3)}
        verdict = s4.get("final_output", "")
        print(f"   ✓ Hoàn thành phiên tư vấn! (Kích thước báo cáo: {len(verdict)} ký tự)")
        print("="*80 + "\n")

        return {
            "crewai_report": verdict,
            "final_output": verdict,
            "execution_route": "hybrid_deep_consultation"
        }

    crew_output = None
    try:
        from src.agents.crew import run_graphrag_crew
        import asyncio

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    crew_output = pool.submit(
                        asyncio.run,
                        run_graphrag_crew(
                            user_question=query,
                            budget_vnd=budget if budget > 0 else None,
                            session_id=session_id
                        )
                    ).result(timeout=45)
            else:
                crew_output = loop.run_until_complete(
                    run_graphrag_crew(
                        user_question=query,
                        budget_vnd=budget if budget > 0 else None,
                        session_id=session_id
                    )
                )
        except Exception:
            crew_output = asyncio.run(
                run_graphrag_crew(
                    user_question=query,
                    budget_vnd=budget if budget > 0 else None,
                    session_id=session_id
                )
            )
    except Exception as e:
        print(f"[node_crewai_deep_consultation_handler] CrewAI execution fallback: {e}")

    # Fallback to internal LangGraph parallel propose, debate, refine and verdict if CrewAI is unavailable or returned empty
    if not crew_output or len(crew_output.strip()) < 20:
        s0 = {**state, **node_analyze_workload(state)}
        s1 = {**s0, **node_parallel_propose(s0)}
        s2 = {**s1, **node_critic_debate(s1)}
        s3 = {**s2, **node_refiner_adjust(s2)}
        s4 = {**s3, **node_finalize_verdict(s3)}
        return {
            "crewai_report": s4.get("final_output", ""),
            "final_output": s4.get("final_output", ""),
            "execution_route": "langgraph_deep_consultation_fallback"
        }

    return {
        "crewai_report": crew_output,
        "final_output": crew_output,
        "execution_route": "crewai_deep_consultation"
    }


def generate_single_pick_decision(comps: List[Dict[str, Any]], query: str, llm: Optional[Any] = None) -> str:
    """
    Sinh phán quyết chốt DUY NHẤT 1 linh kiện hợp lý nhất khi người dùng yêu cầu 'chọn 1 trong 3 cái',
    tránh lặp lại bảng so sánh đa cột dài dòng.
    """
    if not comps:
        return "Rất tiếc, hệ thống chưa xác định được danh sách linh kiện cần lựa chọn."
    if len(comps) == 1:
        return f"Hiện tại chỉ có duy nhất 1 lựa chọn là **{comps[0].get('name')}**. Đây chính là sản phẩm phù hợp nhất cho bạn!"

    # 1. Thử giải quyết bằng LLM Senior Arbiter để có lập luận tự nhiên và cá nhân hóa sâu sắc
    if llm:
        try:
            comps_summary = []
            for idx, c in enumerate(comps, 1):
                p = f"{c.get('price_vnd', 0):,} VND" if c.get('price_vnd') else "N/A"
                s = c.get('expert_score', 'N/A')
                pros = c.get('pros') or c.get('professional_pros') or "N/A"
                cons = c.get('cons') or c.get('technical_cons') or "N/A"
                vram = f"{c.get('vram_gb')}GB" if c.get('vram_gb') else ""
                tdp = f"{c.get('power_consumption_w') or c.get('base_tdp')}W" if (c.get('power_consumption_w') or c.get('base_tdp')) else ""
                comps_summary.append(
                    f"{idx}. {c.get('name')} | Giá: {p} | Điểm chuyên gia: {s}/10 | {vram} | TDP: {tdp}\n"
                    f"   - Ưu điểm: {pros}\n"
                    f"   - Nhược điểm: {cons}"
                )
            comps_text = "\n".join(comps_summary)

            candidate_names = [c.get("name") for c in comps if c.get("name")]
            cand_str = " | ".join([f"'{n}'" for n in candidate_names])

            prompt = (
                "Bạn là Chuyên gia Tư vấn Trưởng (Chief Hardware Arbiter & Senior PC Advisor) của hệ thống PC Advisor.\n"
                "Người dùng đã xem danh sách các linh kiện dưới đây và yêu cầu bạn CHỐT DUY NHẤT 1 LỰA CHỌN HỢP LÝ VÀ ĐÁNG TIỀN NHẤT.\n\n"
                f"[DANH SÁCH LINH KIỆN ĐANG CÂN NHẮC]:\n{comps_text}\n\n"
                f"[YÊU CẦU CỦA NGƯỜI DÙNG]: \"{query}\"\n\n"
                "QUY TẮC PHẢN HỒI BẮT BUỘC (STRICT RULES):\n"
                f"1. RÀNG BUỘC PHẠM VI TUYỆT ĐỐI (ZERO HALLUCINATION): Bạn BẮT BUỘC PHẢI CHỌN 1 TRONG CÁC SẢN PHẨM NẰM TRONG DANH SÁCH TRÊN [{cand_str}]. TUYỆT ĐỐI KHÔNG ĐƯỢC đề xuất hoặc bịa thêm bất kỳ sản phẩm nào khác ngoài danh sách này!\n"
                "2. TUYỆT ĐỐI KHÔNG xuất lại bảng so sánh Markdown đa cột dài dòng.\n"
                "3. Phải khẳng định dứt khoát 1 sản phẩm DUY NHẤT là 'Lựa chọn hợp lý nhất' ngay ở tiêu đề dòng đầu tiên bằng chính xác tên sản phẩm trong danh sách.\n"
                "4. Nêu rõ các lý do thuyết phục vì sao chọn sản phẩm này:\n"
                "   - Tương quan giữa hiệu năng thực tế và số tiền phải bỏ ra (P/P).\n"
                "   - So sánh trực tiếp: Tại sao lại chọn nó thay vì các phương án còn lại trong danh sách.\n"
                "   - Độ ổn định, tản nhiệt, công nghệ đồ họa (DLSS/FSR) và thời gian sử dụng lâu dài.\n"
                "5. Lời khuyên kỹ thuật khi mua/lắp ráp (yêu cầu bộ nguồn tối thiểu, kích thước case...).\n"
                "6. Giọng văn chuyên nghiệp, quyết đoán, tin cậy, định dạng Markdown đẹp mắt."
            )
            messages = [
                {"role": "system", "content": "Bạn là Chuyên gia Tư vấn Trưởng phần cứng máy tính PC Advisor. Luôn đưa ra quyết định dứt khoát, lập luận chặt chẽ và TUYỆT ĐỐI tuân thủ danh sách linh kiện được cung cấp."},
                {"role": "user", "content": prompt}
            ]
            resp = llm.call(messages)
            if resp and len(resp.strip()) > 50:
                # Kiểm tra xác thực: sản phẩm được chọn bắt buộc phải có tên trong danh sách ứng viên
                in_candidates = any(c.get("name", "").lower() in resp.lower() for c in comps if c.get("name"))
                if in_candidates:
                    return resp.strip()
                print(f"[generate_single_pick_decision] LLM outputted external product. Enforcing candidate from comps.")
        except Exception as e:
            print(f"[generate_single_pick_decision] LLM error: {e}")

    # 2. Rule-based Fallback: Chọn linh kiện có tỷ lệ điểm/giá tối ưu nhất
    def _rank_comp(c):
        score = float(c.get("expert_score") or 8.0)
        price = float(c.get("price_vnd") or 10_000_000)
        return (score, -price)

    sorted_comps = sorted(comps, key=_rank_comp, reverse=True)
    best = sorted_comps[0]
    others = sorted_comps[1:]

    p_str = f"{best.get('price_vnd', 0):,} VND" if best.get('price_vnd') else "Đang cập nhật"
    score_str = f"{best.get('expert_score', 'N/A')}/10"
    pros = best.get("pros") or best.get("professional_pros") or "Hiệu năng ổn định, công nghệ mới."
    cons = best.get("cons") or best.get("technical_cons") or "Cần nguồn đảm bảo công suất thực."

    alt_comparisons = []
    for other in others:
        o_price = other.get("price_vnd", 0)
        b_price = best.get("price_vnd", 0)
        diff_str = ""
        if o_price and b_price:
            diff = abs(b_price - o_price)
            if b_price < o_price:
                diff_str = f"tiết kiệm hơn khoảng {diff:,} VND mà hiệu năng tương đương"
            else:
                diff_str = f"chỉ chênh lệch khoảng {diff:,} VND nhưng nhận được hiệu năng và độ ổn định cao hơn"
        alt_comparisons.append(f"- **So với {other.get('name')}:** {best.get('name')} {diff_str or 'được đánh giá tối ưu hơn về trải nghiệm tổng thể'}.")

    alts_text = "\n".join(alt_comparisons)
    tdp = best.get("power_consumption_w") or best.get("base_tdp") or 200
    psu_rec = best.get("recommended_psu_w") or (int(tdp) + 300)

    decision_md = (
        f"### 🎯 QUYẾT ĐỊNH CHỐT: LỰA CHỌN HỢP LÝ NHẤT DÀNH CHO BẠN\n\n"
        f"Sau khi cân nhắc kỹ lưỡng giữa hiệu năng thực tế, công nghệ hỗ trợ và giá thành, tôi khuyên bạn nên chọn:\n\n"
        f"👉 **{best.get('name')}**\n\n"
        f"- 💰 **Giá bán tham chiếu:** **{p_str}**\n"
        f"- ⭐ **Điểm chuyên gia (Expert Score):** `{score_str}`\n"
        f"- ⚙️ **Công suất TDP:** `{tdp}W` (Khuyên dùng nguồn `{psu_rec}W` trở lên)\n\n"
        f"---\n\n"
        f"#### 💡 3 Lý do then chốt vì sao đây là lựa chọn hợp lý nhất:\n"
        f"1. **Tỷ lệ Hiệu năng trên Giá thành (P/P) tối ưu:** Sản phẩm sở hữu thông số vượt trội trong phân khúc, đáp ứng trọn vẹn nhu cầu chiến game độ phân giải cao và công việc mà không bị lãng phí ngân sách.\n"
        f"2. **So sánh trực tiếp với các phương án còn lại:**\n"
        f"{alts_text}\n"
        f"3. **Tính bền bỉ & Khả năng vận hành dài hạn:** {pros}. Hạn chế cần lưu ý: {cons}.\n\n"
        f"#### 🛠️ Lời khuyên kỹ thuật khi lắp đặt:\n"
        f"- Hãy chắc chắn bộ nguồn của bạn có công suất thực từ **{psu_rec}W** trở lên để đảm bảo card hoạt động hết công suất trong các pha tải nặng.\n"
        f"- Kiểm tra kích thước vỏ case để đảm bảo gắn vừa vặn và có luồng gió lưu thông tốt."
    )
    return decision_md


def node_laptop_consultation_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node Fast Lane (Laptop Consultation):
    Tư vấn máy tính xách tay (Laptop) theo ngân sách, thương hiệu và nhu cầu công việc/gaming/văn phòng.
    Truy vấn trực tiếp danh mục Laptop có sẵn trong Neo4j với đầy đủ thông số kỹ thuật, giá niêm yết, mã SKU,
    và hệ thống đánh giá chuyên gia (Expert Score, Ưu điểm, Nhược điểm) để đảm bảo 100% chính xác và không ảo giác.
    """
    query = state.get("user_query", "")
    session_id = state.get("session_id", "default_user")
    q_lower = query.lower()

    # 1. Trích xuất ngân sách
    budget = state.get("budget_vnd", 0)
    if not budget or budget == 0:
        extracted_b = parse_vietnamese_budget(query)
        if extracted_b and extracted_b > 0:
            budget = extracted_b

    # 2. Nhận diện thương hiệu (nếu có)
    brands = ["asus", "acer", "dell", "hp", "lenovo", "msi", "lg", "apple", "macbook", "gigabyte"]
    detected_brand = None
    for b in brands:
        if b in q_lower:
            detected_brand = "Apple" if b == "macbook" else b.capitalize()
            break

    # 3. Nhận diện nhu cầu sử dụng (Usage / Workload)
    detected_usage = None
    if any(k in q_lower for k in ["game", "gaming", "chơi game", "cày game", "esport", "aaa", "cs2", "valorant", "lol"]):
        detected_usage = "gaming"
    elif any(k in q_lower for k in ["văn phòng", "sinh viên", "học tập", "kinh tế", "mỏng nhẹ", "di chuyển", "nhẹ"]):
        detected_usage = "office"
    elif any(k in q_lower for k in ["đồ họa", "render", "thiết kế", "kiến trúc", "3d", "video", "premiere", "photoshop"]):
        detected_usage = "graphic"

    # 4. Truy vấn danh mục Laptop từ Neo4j
    is_cheapest_laptop = any(kw in q_lower for kw in ["rẻ nhất", "re nhat", "giá rẻ nhất", "gia re nhat", "thấp nhất", "thap nhat", "tiết kiệm nhất"])
    is_plural_lap = any(w in q_lower for w in ["top", "danh sách", "các", "những", "liệt kê"])
    laptop_limit = 1 if (is_cheapest_laptop and not is_plural_lap) else 3
    laptops = search_laptops_catalog(
        query_text=query,
        budget_vnd=budget if budget > 0 else None,
        brand=detected_brand,
        usage=detected_usage,
        limit=laptop_limit,
        sort_by="price_asc" if is_cheapest_laptop else "price_desc"
    )

    # 5. Nếu có LLM, tổng hợp lời khuyên chuyên gia ngắn gọn (dùng get_fast_llm nhanh & không icon)
    from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
    llm = get_direct_fast_llm()
    expert_advice = ""
    if llm and laptops:
        try:
            laptop_summaries = []
            for idx, lp in enumerate(laptops, 1):
                laptop_summaries.append(
                    f"{idx}. {lp.get('name')} | Giá: {lp.get('price_vnd', 0):,} VND | "
                    f"CPU: {lp.get('cpu')} | GPU: {lp.get('gpu')} | RAM: {lp.get('ram')} | SSD: {lp.get('storage')} | Màn hình: {lp.get('display')} | Trọng lượng: {lp.get('weight')}"
                )
            prompt = (
                f"Khách hàng cần tư vấn: '{query}'\n"
                f"Ngân sách: {budget:,} VND\n\n"
                f"Các mẫu Laptop sẵn hàng tại AI Build:\n"
                + "\n".join(laptop_summaries) + "\n\n"
                f"Viết 3 gạch đầu dòng nhận xét ngắn gọn, sắc sảo (không dùng icon/emoji, không tự vẽ lại bảng): "
                f"so sánh điểm mạnh từng máy theo đúng nhu cầu khách, gợi ý chốt mẫu tối ưu nhất và kết bằng 1 câu hỏi mở tự nhiên."
            )
            resp = llm.call([{"role": "user", "content": prompt}])
            if resp:
                expert_advice = resp.strip()
        except Exception as e:
            print(f"[node_laptop_consultation_handler] LLM reasoning error: {e}")

    return {
        "laptop_result": {
            "laptops": laptops,
            "budget": budget,
            "brand": detected_brand,
            "usage": detected_usage,
            "expert_advice": expert_advice
        },
        "execution_route": "fast_lane_laptop"
    }


def node_desktop_consultation_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Node Fast Lane (Desktop PC Consultation):
    Tư vấn máy tính để bàn (Desktop PC) lắp sẵn / đồng bộ theo ngân sách, thương hiệu và nhu cầu công việc/gaming/văn phòng.
    Truy vấn trực tiếp danh mục Desktop PC có sẵn trong Neo4j (:Desktop) với đầy đủ thông số kỹ thuật (CPU, GPU, RAM, Storage, OS, Warranty),
    giá niêm yết, mã SKU, và hệ thống đánh giá chuyên gia (Expert Score, Ưu điểm, Nhược điểm) để đảm bảo 100% chính xác và không ảo giác.
    """
    query = state.get("user_query", "")
    session_id = state.get("session_id", "default_user")
    q_lower = query.lower()

    # 1. Trích xuất ngân sách
    budget = state.get("budget_vnd", 0)
    if not budget or budget == 0:
        extracted_b = parse_vietnamese_budget(query)
        if extracted_b and extracted_b > 0:
            budget = extracted_b

    # 2. Nhận diện thương hiệu (nếu có)
    brands = ["hp", "msi", "asus", "dell", "lenovo", "acer", "phong vũ", "pv"]
    detected_brand = None
    for b in brands:
        if b in q_lower:
            detected_brand = "Phong Vũ" if b in ["phong vũ", "pv"] else b.upper() if b in ["hp", "msi"] else b.capitalize()
            break

    # 3. Nhận diện nhu cầu sử dụng (Usage / Workload)
    detected_usage = None
    if any(k in q_lower for k in ["game", "gaming", "chơi game", "cày game", "esport", "aaa", "cs2", "valorant", "lol", "apollo"]):
        detected_usage = "gaming"
    elif any(k in q_lower for k in ["văn phòng", "sinh viên", "học tập", "kinh tế", "kế toán", "làm việc"]):
        detected_usage = "office"
    elif any(k in q_lower for k in ["đồ họa", "render", "thiết kế", "kiến trúc", "3d", "video", "premiere", "photoshop", "workstation"]):
        detected_usage = "graphic"

    # 4. Truy vấn danh mục Desktop PC từ Neo4j
    desktops = search_desktop_catalog(
        query_text=query,
        budget_vnd=budget if budget > 0 else None,
        brand=detected_brand,
        usage=detected_usage,
        limit=3
    )

    # 5. Nếu có LLM, tổng hợp lời khuyên chuyên gia ngắn gọn (dùng get_fast_llm nhanh & không icon)
    from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
    llm = get_direct_fast_llm()
    expert_advice = ""
    if llm and desktops:
        try:
            desktop_summaries = []
            for idx, dt in enumerate(desktops, 1):
                desktop_summaries.append(
                    f"{idx}. {dt.get('name')} | Giá: {dt.get('price_vnd', 0):,} VND | "
                    f"CPU: {dt.get('cpu')} | GPU: {dt.get('gpu')} | RAM: {dt.get('ram')} | SSD: {dt.get('storage')}"
                )
            prompt = (
                f"Khách hàng cần tư vấn: '{query}'\n"
                f"Ngân sách: {budget:,} VND\n\n"
                f"Các bộ PC lắp sẵn/đồng bộ sẵn hàng tại AI Build:\n"
                + "\n".join(desktop_summaries) + "\n\n"
                f"Viết 3 gạch đầu dòng nhận xét ngắn gọn, sắc sảo (không dùng icon/emoji, không tự vẽ lại bảng): "
                f"so sánh điểm mạnh từng bộ theo đúng nhu cầu khách, gợi ý chốt bộ phù hợp nhất và kết bằng 1 câu hỏi mở tự nhiên."
            )
            resp = llm.call([{"role": "user", "content": prompt}])
            if resp:
                expert_advice = resp.strip()
        except Exception as e:
            print(f"[node_desktop_consultation_handler] LLM reasoning error: {e}")

    return {
        "desktop_result": {
            "desktops": desktops,
            "budget": budget,
            "brand": detected_brand,
            "usage": detected_usage,
            "expert_advice": expert_advice
        },
        "execution_route": "fast_lane_desktop"
    }


def node_email_quote_handler(state: PCBuildState) -> Dict[str, Any]:
    """Xử lý yêu cầu gửi bảng báo giá cấu hình PC qua email cho khách hàng."""
    query = state.get("user_query", "")
    session_id = state.get("session_id", "default_user")

    # 1. Trích xuất địa chỉ email từ query
    import re
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", query)
    
    from src.agents.memory import agent_memory
    from src.tools.email_tool import send_quote_email
    from src.agents.nodes.helpers import get_component_price, _get_comp_price
    from src.database.cypher_queries import get_component_by_name

    build_ctx = agent_memory.get_build_context(session_id)
    recent_comps = (build_ctx.get("components") if build_ctx and isinstance(build_ctx.get("components"), list) and len(build_ctx["components"]) > 0 else None)
    if not recent_comps:
        recent_comps = agent_memory.get_recent_components(session_id=session_id)

    if not email_match:
        msg = (
            "Dạ em rất sẵn lòng gửi bản báo giá chi tiết trọn bộ linh kiện qua email cho bạn ạ! 💌\n\n"
            "Bạn vui lòng cung cấp địa chỉ email nhận (ví dụ: *'gửi về mail khachhang@gmail.com cho tôi'*) "
            "để em xuất bản báo giá và gửi ngay cho bạn nhé!"
        )
        return {
            "final_output": msg,
            "intent": "email_quote",
            "execution_route": "fast_lane_email_missing_address"
        }

    recipient_email = email_match.group(0)

    # 1.5. Phát hiện yêu cầu spam gửi lặp nhiều lần (VD: "gửi tôi hai chục lần", "gửi 20 lần", "spam")
    q_low = query.lower()
    spam_phrases = [
        "hai chục lần", "chục lần", "trăm lần", "nghìn lần", "ngàn lần",
        "nhiều lần", "liên tục", "gửi đi gửi lại", "spam", "bom mail", "dội bom",
    ]
    num_repeat_match = re.search(r"\b(\d+)\s*(?:lần|lan|email|mail|bản)\b", q_low)
    requested_multi_send = (
        any(p in q_low for p in spam_phrases)
        or (num_repeat_match is not None and int(num_repeat_match.group(1)) > 1)
    )

    # 2. Kiểm tra xem trong phiên đã có cấu hình nào được tư vấn chưa
    if not recent_comps:
        msg = (
            f"Dạ em đã ghi nhận email `{recipient_email}` của bạn rồi ạ!\n\n"
            "Tuy nhiên, hiện tại trong cuộc trò chuyện chưa có cấu hình PC hoặc sản phẩm có sẵn giá niêm yết nào được chốt để lập báo giá. "
            "Bạn có thể chia sẻ thêm **mức ngân sách** và **nhu cầu sử dụng chính** (chơi game, đồ họa, văn phòng...) "
            "để em lên cấu hình sẵn hàng tại AI Build kèm giá chính xác rồi gửi báo giá ngay cho bạn nhé!"
        )
        return {
            "final_output": msg,
            "intent": "email_quote",
            "execution_route": "fast_lane_email_empty_components"
        }

    # 3. Định dạng và tính toán chính xác đơn giá từng linh kiện từ Neo4j Knowledge Graph
    invalid_heading_names = {
        "hiệu năng", "lưu ý", "lưu ý quan trọng", "kết luận", "tổng quan", "nhận xét",
        "gợi ý", "khuyến nghị", "đánh giá", "tương thích", "hỗ trợ", "ưu điểm", "nhược điểm",
        "thông số", "đặc điểm", "giá bán", "bảo hành", "nhiệt độ", "linh kiện", "phần cứng",
    }
    total_price = 0
    formatted_comps = []
    unpriced_names = []
    for c in recent_comps:
        if isinstance(c, dict):
            price = int(round(float(c.get("price_vnd") or c.get("price") or 0)))
            name = str(c.get("name") or c.get("ten_san_pham") or "").strip()
            category = c.get("category") or "Phần cứng"
        else:
            name = str(c).strip()
            price = 0
            category = "Phần cứng"

        if not name or name.lower() in invalid_heading_names:
            continue

        # Tra cứu giá số học thực tế nếu giá đang bằng 0 hoặc chưa có giá
        if price <= 0:
            clean_n = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', str(name)).strip()
            multiplier = 2 if str(name).strip().lower().startswith(('2 x ', '2x ', '2*')) else 1
            comp_obj = get_component_by_name(clean_n)
            if comp_obj:
                raw_p = comp_obj.get("price_vnd") or comp_obj.get("price") or 0
                price = int(raw_p) * multiplier
                if not category or category == "Phần cứng":
                    category = comp_obj.get("category") or comp_obj.get("loai_linh_kien") or "Phần cứng"
            if price <= 0:
                price = int(get_component_price(name, category=category) or 0)
            if price <= 0:
                price = int(_get_comp_price(name) or 0)

        if price > 0:
            total_price += price
            formatted_comps.append({
                "name": name,
                "category": category,
                "price_vnd": price
            })
        else:
            unpriced_names.append(name)

    # Nếu không có linh kiện thực tế nào có giá niêm yết trong kho -> TUYỆT ĐỐI KHÔNG gửi báo giá rác 0đ
    if not formatted_comps or total_price <= 0:
        unpriced_hint = ""
        if unpriced_names:
            sample_missing = ", ".join(f"**{n}**" for n in unpriced_names[:3])
            unpriced_hint = f"Các linh kiện/thông số bạn vừa trao đổi ({sample_missing}) hiện **chưa có sẵn giá niêm yết trong kho AI Build**"
        else:
            unpriced_hint = "Hệ thống hiện **chưa ghi nhận linh kiện/cấu hình cụ thể nào có sẵn giá niêm yết trong kho AI Build**"

        msg = (
            f"Dạ em đã ghi nhận email `{recipient_email}` của bạn rồi ạ!\n\n"
            f"Tuy nhiên, {unpriced_hint}, nên em không thể xuất bản báo giá chính thức (để tránh gửi email báo giá trống 0 ₫ hoặc sai thông tin sản phẩm).\n\n"
            "Bạn có thể cho em biết **ngân sách dự kiến** hoặc tên sản phẩm có sẵn trong danh mục AI Build để em lên bảng cấu hình + giá niêm yết chính xác rồi gửi ngay về hộp thư cho bạn nhé!"
        )
        return {
            "final_output": msg,
            "intent": "email_quote",
            "execution_route": "fast_lane_email_unpriced_blocked"
        }

    # 4. Chuẩn bị phân tích kỹ thuật chuyên sâu (loại bỏ từ ngữ nội bộ kỹ thuật số)
    ai_tech_notes = ""
    if build_ctx and build_ctx.get("technical_notes"):
        raw_tech = str(build_ctx["technical_notes"]).strip()
        clean_tech = re.sub(r'\[.*?\]', '', raw_tech)
        clean_tech = re.sub(r'(?:Neo4j|Knowledge Graph|Cypher)', 'hệ thống kiểm định phần cứng', clean_tech, flags=re.IGNORECASE)
        sents = [s.strip() for s in clean_tech.split(".") if len(s.strip()) > 15]
        if sents:
            ai_tech_notes = ". ".join(sents[:2]) + "."
        else:
            ai_tech_notes = clean_tech[:250]
    elif build_ctx and build_ctx.get("workload_label"):
        w_lbl = build_ctx["workload_label"]
        ai_tech_notes = (
            f"Dàn máy được tối ưu chuyên sâu cho tác vụ **{w_lbl}**. "
            "Toàn bộ cấu hình đã được kiểm tra khớp 100% về chuẩn khe cắm, khả năng tản nhiệt và công suất nguồn an toàn tải đỉnh."
        )
    else:
        ai_tech_notes = (
            "Dàn máy được tính toán tối ưu cân bằng giữa CPU và GPU, "
            "luồng gió thùng máy đối lưu thông thoáng và nguồn cấp điện đạt chuẩn ổn định lâu dài."
        )

    # 5. Gửi email báo giá (kèm chống spam rate-limit theo email & session)
    send_res = send_quote_email(
        to_email=recipient_email,
        components=formatted_comps,
        total_price=total_price,
        notes=ai_tech_notes,
        session_id=session_id,
    )

    if send_res.get("rate_limited"):
        retry_after = send_res.get("retry_after", 60)
        msg = (
            f"Để bảo vệ hộp thư của bạn khỏi tình trạng spam, hệ thống **AI Build** giới hạn mỗi địa chỉ email chỉ nhận tối đa **1 bản báo giá / phút** (và tối đa 3 bản / 10 phút).\n\n"
            f"Bạn vui lòng kiểm tra lại hộp thư `{recipient_email}` (bao gồm mục Quảng cáo/Spam) hoặc thử lại sau **{retry_after} giây** nhé!"
        )
        return {
            "final_output": msg,
            "intent": "email_quote",
            "execution_route": "fast_lane_email_rate_limited"
        }

    total_str = f"{int(total_price):,} ₫".replace(",", ".")
    anti_spam_note = (
        "\n\n*Lưu ý chống spam:* Hệ thống AI Build chỉ gửi **duy nhất 1 bản báo giá** cho mỗi yêu cầu để tránh làm phiền hộp thư của bạn."
        if requested_multi_send else ""
    )
    msg = (
        f"Dạ em đã gửi bản báo giá chi tiết cấu hình máy qua email cho bạn rồi nhé!\n\n"
        f"**Thông tin báo giá:**\n"
        f"- **Email nhận:** `{recipient_email}`\n"
        f"- **Tổng ngân sách:** **{total_str}** *(Trọn bộ {len(formatted_comps)} linh kiện chính hãng)*\n\n"
        f"Bản báo giá gồm bảng chi tiết từng linh kiện, đơn giá niêm yết và đánh giá tương thích phần cứng đã được gửi tới hộp thư của bạn. "
        f"Bạn kiểm tra hộp thư đến (hoặc hòm thư Quảng cáo/Spam) nhé!{anti_spam_note}\n\n"
        f"**Hỗ trợ từ AI Build:** Nếu bạn muốn tùy chỉnh bất kỳ linh kiện nào (ví dụ: đổi mẫu vỏ case, nâng thêm RAM hay tăng dung lượng ổ cứng), "
        f"bạn cứ nhắn cho em để được điều chỉnh ngay nhé!"
    )

    return {
        "final_output": msg,
        "intent": "email_quote",
        "execution_route": "fast_lane_email_sent"
    }


def node_hybrid_finalize(state: PCBuildState) -> Dict[str, Any]:
    """
    Node 3 (Format & Final Response Synthesizer):
    Đóng gói toàn bộ báo cáo phân tích hoặc kết quả tra cứu từ các nhánh,
    định dạng Markdown chuẩn, chuyên nghiệp để gửi cho người dùng.
    """
    if state.get("final_output"):
        return {"final_output": state.get("final_output")}

    intent = state.get("intent", "deep_consultation")

    if intent == "email_quote":
        return {"final_output": state.get("final_output", "")}

    if intent == "greeting":
        greeting = state.get("greeting_result") or "Xin chào! Mình có thể giúp gì cho bạn về phần cứng máy tính và PC?"
        return {"final_output": greeting}

    elif intent == "component_inquiry":
        cat_res = state.get("catalog_result")
        if cat_res and cat_res.get("components"):
            comps = cat_res.get("components", [])
            cat = cat_res.get("category", "Linh kiện")
            kw = cat_res.get("keyword")
            max_p = cat_res.get("max_price")
            is_list = cat_res.get("is_listing", True)
            output = format_catalog_markdown(comps, category=cat, keyword=kw, budget=max_p, is_listing=is_list)
            try:
                from src.agents.memory import agent_memory
                session_id = state.get("session_id", "default_user")
                c_names = [c["name"] for c in comps if c.get("name")]
                agent_memory.update_comparison_context(
                    session_id=session_id,
                    base_component=c_names[0] if c_names else None,
                    target_component=c_names[1] if len(c_names) > 1 else None,
                    candidate_pool=c_names[:10]
                )
                agent_memory.update_build_context(session_id, {"recent_components": c_names[:10]})
            except Exception:
                pass
            return {"final_output": output}

        def _format_component_inquiry_card(comp: Dict[str, Any], index: Optional[int] = None) -> str:
            name = comp.get("name", "Linh kiện")
            cat = comp.get("category", "Hardware")
            if cat in ("Product", "Hardware", "Linh kiện"):
                try:
                    from src.tools.sync_service import infer_neo4j_label
                    cat = infer_neo4j_label(comp.get("category", ""), comp.get("component_type", ""), name)
                except Exception:
                    pass
            price = comp.get("price_vnd", 0)
            price_str = f"{price:,} VND" if price else "Đang cập nhật"
            score = comp.get("expert_score") or "N/A"
            review = comp.get("review_summary") or comp.get("expert_verdict") or "Linh kiện đạt chuẩn đánh giá hiệu năng cao trong phân khúc."
            pros = comp.get("pros") or comp.get("professional_pros") or "Hiệu năng ổn định, giá thành cạnh tranh."
            cons = comp.get("cons") or comp.get("technical_cons") or "Cần lưu ý kiểm tra khả năng tương thích nguồn và tản nhiệt."

            sku_val = comp.get("sku") or comp.get("code") or comp.get("id") or ""
            details_lines = [
                f"- **Loại linh kiện:** `{cat}`",
            ]
            if comp.get("sku"):
                details_lines.append(f"- **Mã sản phẩm (SKU):** `{comp['sku']}`")
            elif comp.get("code"):
                details_lines.append(f"- **Mã sản phẩm:** `{comp['code']}`")
            elif sku_val and not any(str(sku_val).lower().startswith(p) for p in ["cpu_", "gpu_", "ram_", "psu_", "case_", "cooler_", "storage_"]):
                details_lines.append(f"- **Mã sản phẩm:** `{sku_val}`")

            # Hiển thị trạng thái tồn kho thực tế
            stock_val = comp.get("stock")
            stock_st = comp.get("stock_status")
            if stock_val is not None:
                if int(stock_val) > 0:
                    details_lines.append(f"- **Tình trạng:** 🟢 **Còn hàng** *(Sẵn kho {stock_val} sản phẩm)*")
                else:
                    details_lines.append("- **Tình trạng:** 🔴 **Tạm hết hàng** *(Đang chờ nhập thêm)*")
            elif stock_st:
                st_icon = "🟢" if stock_st == "Còn hàng" else "🔴"
                details_lines.append(f"- **Tình trạng:** {st_icon} **{stock_st}**")
            else:
                details_lines.append("- **Tình trạng:** 🟢 **Còn hàng** *(Sẵn sàng phục vụ)*")

            details_lines.extend([
                f"- **Giá niêm yết tham chiếu:** **{price_str}**",
                f"- **Điểm chuyên gia (Expert Score):** `{score}/10`"
            ])
            if comp.get("vram_gb"):
                details_lines.append(f"- **Dung lượng VRAM:** `{comp['vram_gb']} GB {comp.get('vram_type', '')}`")
            if comp.get("recommended_psu_w"):
                details_lines.append(f"- **Nguồn khuyến nghị (PSU):** `{comp['recommended_psu_w']}W trở lên`")

            if comp.get("cores"):
                details_lines.append(f"- **Số nhân / Số luồng:** `{comp['cores']} Cores / {comp.get('threads', comp['cores'])} Threads`")
            if comp.get("base_clock_mhz") or comp.get("boost_clock_mhz"):
                details_lines.append(f"- **Xung nhịp:** `{comp.get('base_clock_mhz', '')} MHz Base / {comp.get('boost_clock_mhz', '')} MHz Boost`")
            if comp.get("tdp_w") or comp.get("power_consumption_w") or comp.get("base_tdp"):
                tdp_val = comp.get("tdp_w") or comp.get("power_consumption_w") or comp.get("base_tdp")
                details_lines.append(f"- **Công suất tiêu thụ (TDP):** `{tdp_val}W`")

            if comp.get("cooler_type"):
                details_lines.append(f"- **Loại tản nhiệt:** `{comp['cooler_type']}`")
            if comp.get("max_tdp_w"):
                details_lines.append(f"- **Công suất tản tối đa (TDP):** `{comp['max_tdp_w']}W`")
            if comp.get("fan_size_mm"):
                details_lines.append(f"- **Kích thước quạt:** `{comp['fan_size_mm']} mm`")
            if comp.get("radiator_size_mm"):
                details_lines.append(f"- **Kích thước Két nước (Radiator):** `{comp['radiator_size_mm']} mm`")
            if comp.get("socket_support"):
                details_lines.append(f"- **Socket hỗ trợ:** `{comp['socket_support']}`")
            if comp.get("noise_level_dba"):
                details_lines.append(f"- **Độ ồn tối đa:** `{comp['noise_level_dba']} dBA`")

            if comp.get("form_factor") and cat == "Case":
                details_lines.append(f"- **Chuẩn Mainboard hỗ trợ:** `{comp['form_factor']}`")
            if comp.get("max_gpu_length_mm"):
                details_lines.append(f"- **Chiều dài VGA tối đa:** `{comp['max_gpu_length_mm']} mm`")
            if comp.get("max_cooler_height_mm"):
                details_lines.append(f"- **Chiều cao tản CPU tối đa:** `{comp['max_cooler_height_mm']} mm`")

            if comp.get("wattage_w"):
                details_lines.append(f"- **Công suất danh định:** `{comp['wattage_w']}W`")
            if comp.get("efficiency_rating"):
                details_lines.append(f"- **Chuẩn hiệu suất:** `{comp['efficiency_rating']}`")
            if comp.get("modularity"):
                details_lines.append(f"- **Kiểu dây nguồn:** `{comp['modularity']}`")

            if comp.get("capacity_gb") and cat == "Storage":
                cap_str = f"{comp['capacity_gb'] // 1000} TB" if comp['capacity_gb'] >= 1000 else f"{comp['capacity_gb']} GB"
                details_lines.append(f"- **Dung lượng lưu trữ:** `{cap_str}`")
            if comp.get("read_speed_mb_s"):
                details_lines.append(f"- **Tốc độ đọc tuần tự:** `{comp['read_speed_mb_s']} MB/s`")
            if comp.get("write_speed_mb_s"):
                details_lines.append(f"- **Tốc độ ghi tuần tự:** `{comp['write_speed_mb_s']} MB/s`")

            if comp.get("capacity_gb") and cat == "RAM":
                details_lines.append(f"- **Dung lượng RAM:** `{comp['capacity_gb']} GB`")
            if comp.get("speed_mhz"):
                details_lines.append(f"- **Bus RAM:** `{comp['speed_mhz']} MHz`")
            if comp.get("ram_type"):
                details_lines.append(f"- **Chuẩn RAM:** `{comp['ram_type']}`")

            if comp.get("socket") and cat == "Mainboard":
                details_lines.append(f"- **Socket CPU:** `{comp['socket']}`")
            if comp.get("chipset"):
                details_lines.append(f"- **Chipset:** `{comp['chipset']}`")
            if comp.get("ram_standard"):
                details_lines.append(f"- **Chuẩn RAM hỗ trợ:** `{comp['ram_standard']}`")

            if cat == "Keyboard":
                if comp.get("keyboard_type"):
                    details_lines.append(f"- **Loại phím:** `{comp['keyboard_type']}`")
                if comp.get("switch"):
                    details_lines.append(f"- **Switch:** `{comp['switch']}`")
                if comp.get("connectivity"):
                    details_lines.append(f"- **Kết nối:** `{comp['connectivity']}`")
                if comp.get("warranty"):
                    details_lines.append(f"- **Bảo hành:** `{comp['warranty']}`")

            if cat == "Audio":
                if comp.get("audio_type"):
                    details_lines.append(f"- **Loại thiết bị:** `{comp['audio_type']}`")
                if comp.get("connectivity"):
                    details_lines.append(f"- **Kết nối:** `{comp['connectivity']}`")
                if comp.get("chip"):
                    details_lines.append(f"- **Chip âm thanh:** `{comp['chip']}`")
                if comp.get("warranty"):
                    details_lines.append(f"- **Bảo hành:** `{comp['warranty']}`")

            title_idx = f" #{index}" if index else ""
            import urllib.parse
            encoded_name = urllib.parse.quote(name)
            if comp.get("sku"):
                p_link = f"/products/{comp['sku']}"
            elif sku_val and str(sku_val).isdigit():
                p_link = f"/products/{sku_val}"
            else:
                p_link = f"/products?q={encoded_name}"
            return (
                f"### 📋 THÔNG TIN CHI TIẾT LINH KIỆN{title_idx}: {name}\n\n"
                f"#### ⚙️ Thông số kỹ thuật chính:\n"
                + "\n".join(details_lines) + "\n\n"
                f"#### 🌟 Đánh giá tổng quan:\n"
                f"{review}\n\n"
                f"#### ✅ Ưu điểm:\n- {pros}\n\n"
                f"#### ⚠️ Nhược điểm & Lưu ý:\n- {cons}\n\n"
                f"🔗 **Liên kết thao tác nhanh:**\n"
                f"- 👉 [**Xem chi tiết & Đặt mua sản phẩm**]({p_link})\n"
                f"- 🛒 [**Đi đến Giỏ hàng & Trang Đặt hàng**](/cart)"
            )

        inq_comps = state.get("inquiry_results") or ([state.get("inquiry_result")] if state.get("inquiry_result") else [])
        if not inq_comps:
            query = state.get("user_query", "")
            extracted_kw = extract_component_keyword(query)
            target_name = f"'{extracted_kw}'" if extracted_kw else f"'{query}'"
            return {
                "final_output": (
                    f"Dạ chào bạn, hiện tại hệ thống cửa hàng TechShop **chưa tìm thấy sản phẩm nào có tên hoặc mã {target_name}** (hoặc sản phẩm này hiện chưa kinh doanh tại shop ạ).\n\n"
                    f"💡 **Gợi ý cho bạn:**\n"
                    f"- Bạn vui lòng kiểm tra lại chính xác tên thương hiệu hoặc mã model sản phẩm (ví dụ: *Chuột Logitech G102, Bàn phím Akko, CPU Ryzen 5 7600, Card RTX 4060...*).\n"
                    f"- Hoặc bạn có thể cho mình biết **nhu cầu sử dụng** và **ngân sách dự kiến** để mình gợi ý các sản phẩm phù hợp đang có sẵn hàng tại shop nhé!"
                )
            }

        if len(inq_comps) == 1:
            comp = inq_comps[0]
            output = (
                f"Dạ chào bạn, dưới đây là thông tin chi tiết, thông số kỹ thuật và liên kết đặt hàng cho **{comp.get('name', 'Linh kiện')}** tại cửa hàng LaptopAI:\n\n"
                + _format_component_inquiry_card(comp)
                + "\n\n💡 Bạn có thể bấm vào liên kết ở trên hoặc dùng các nút **'Thêm giỏ'** / **'Đặt mua ngay'** ngay bên dưới để vào thẳng trang đặt hàng nhé!"
            )
        else:
            comp_names_str = ", ".join([f"**{c.get('name', '')}**" for c in inq_comps])
            blocks = [
                f"Dạ chào bạn, dưới đây là bảng thông số kỹ thuật chi tiết và đánh giá chuyên môn cho các linh kiện bạn yêu cầu ({comp_names_str}):\n"
            ]
            for idx, c in enumerate(inq_comps, 1):
                blocks.append(_format_component_inquiry_card(c, index=idx))
            blocks.append(
                "> 💡 **Gợi ý tiếp theo:** Bạn có thể nhắn tiếp:\n"
                "> - *'So sánh các linh kiện trên'* để xem bảng so sánh đối đầu trực diện.\n"
                "> - Hoặc hỏi kiểm tra tương thích (ví dụ: *'CPU và Mainboard ở trên có lắp vừa nhau không?'*)."
            )
            output = "\n\n---\n\n".join(blocks)

        try:
            from src.agents.memory import agent_memory
            session_id = state.get("session_id", "default_user")
            all_names = [c["name"] for c in inq_comps if c.get("name")]
            if all_names:
                agent_memory.update_build_context(session_id, {"recent_components": all_names})
        except Exception:
            pass

        return {"final_output": output}

    elif intent == "component_comparison":
        res = state.get("comparison_result") or {}
        comps = res.get("components", [])
        q_user = (state.get("user_query") or "").lower()

        if len(comps) < 2:
            if len(comps) == 1:
                single_comp = comps[0]
                s_name = single_comp.get("name", "Linh kiện")
                s_price = f"{single_comp.get('price_vnd', 0):,} VND" if single_comp.get('price_vnd') else "Đang cập nhật"
                s_score = single_comp.get('expert_score', '8.5')
                s_pros = single_comp.get('pros') or single_comp.get('professional_pros') or "Hiệu năng tốt, vận hành ổn định."
                s_cons = single_comp.get('cons') or single_comp.get('technical_cons') or "Cần lưu ý kiểm tra tương thích hệ thống."
                return {
                    "final_output": (
                        f"### 🎯 ĐÁNH GIÁ LINH KIỆN: **{s_name}**\n\n"
                        f"Hiện tại trong phân tích chỉ có 1 sản phẩm là **{s_name}**.\n\n"
                        f"- 💰 **Giá bán tham chiếu:** **{s_price}**\n"
                        f"- ⭐ **Điểm chuyên gia:** `{s_score}/10`\n"
                        f"- ✅ **Ưu điểm:** {s_pros}\n"
                        f"- ⚠️ **Nhược điểm & Lưu ý:** {s_cons}\n\n"
                        f"💡 Nếu bạn muốn so sánh với một sản phẩm khác hoặc tìm linh kiện đối trọng trong cùng tầm giá, bạn vui lòng nhắn tên linh kiện đó nhé!"
                    )
                }
            else:
                return {
                    "final_output": (
                        f"### ⚖️ SO SÁNH & LỰA CHỌN LINH KIỆN\n\n"
                        f"Hệ thống chưa xác định được danh sách linh kiện cần so sánh hoặc lựa chọn trong ngữ cảnh của bạn.\n\n"
                        f"💡 Bạn vui lòng nêu rõ các linh kiện (ví dụ: *'So sánh RTX 4060 và RX 7600'*, hoặc *'Trong 3 tản nhiệt vừa tư vấn thì con nào êm nhất'*)."
                    )
                }

        # Lưu lại danh sách linh kiện vào memory build context & comparison_context
        if comps:
            try:
                from src.agents.memory import agent_memory
                session_id = state.get("session_id", "default_user")
                c_names = [c["name"] for c in comps if c.get("name")]
                comp_ctx = agent_memory.get_comparison_context(session_id)
                base = comp_ctx.get("base_component") or (c_names[0] if c_names else None)
                target = c_names[-1] if len(c_names) > 1 else (c_names[0] if c_names else None)
                agent_memory.update_comparison_context(
                    session_id=session_id,
                    base_component=base,
                    target_component=target,
                    candidate_pool=c_names,
                    pair=(base, target) if base and target and base != target else None
                )
            except Exception as e:
                pass

        # Kiểm tra xem người dùng có yêu cầu CHỐT 1 LỰA CHỌN DUY NHẤT hay không
        pick_keywords = [
            # Từ khóa chọn / chốt
            "chọn cho tôi 1", "chọn 1 trong", "chọn giúp tôi 1", "chọn 1 con", "chọn 1 cái",
            "chốt 1 con", "chốt cho tôi", "chốt cái nào", "chốt con nào", "chốt giúp", "chốt hộ",
            "nên lấy con nào", "nên mua con nào", "chọn cái hợp lý", "chọn con hợp lý",
            "hợp lý nhất", "lấy cái nào", "lấy con nào", "mua con nào", "chốt hạ",
            "chốt đơn", "tóm lại nên mua", "tóm lại chọn", "quyết định chọn",
            "chọn giúp", "chọn hộ", "chốt đi", "chọn đi", "lấy 1 trong", "chọn 1",
            "chọn cái nào", "chọn con nào", "nên chọn cái nào", "nên chọn con nào",
            "nên chọn", "nên lấy cái nào", "nên mua cái nào",
            # Từ khóa tốt nhất / ngon nhất / tối ưu nhất / so sánh tìm con nhất
            "cái nào tốt nhất", "con nào tốt nhất", "nào tốt nhất", "tốt nhất",
            "ngon nhất", "đáng mua nhất", "đáng tiền nhất", "tối ưu nhất", "phù hợp nhất",
            "cái nào tốt hơn", "con nào tốt hơn", "nào tốt hơn", "cái nào hơn", "con nào hơn",
            "trong 3 cái trên", "trong các cái trên", "trong những cái trên",
            "trong 3 con trên", "trong các con trên", "trong số trên",
            "khuyên dùng con nào", "khuyên dùng cái nào", "ưu tiên con nào", "ưu tiên cái nào"
        ]
        orig_q = str(state.get("metadata", {}).get("original_query") or "").lower()
        q_check_pick = f"{q_user} {orig_q}"
        import re as _re_pick_f
        is_pick_single = any(kw in q_check_pick for kw in pick_keywords) or bool(
            _re_pick_f.search(
                r"(?:cái|con|card|cpu|gpu|vga|mẫu|chiếc|em)\s+nào\b.{0,40}\b(?:tốt\s*hơn|mạnh\s*hơn|ngon\s*hơn|ổn\s*hơn|hợp\s*hơn|đáng\s*(?:mua|tiền)|tốt\s*nhất|mạnh\s*nhất|nên\s*(?:chọn|mua|lấy))\b",
                q_check_pick,
            )
        )

        if is_pick_single:
            from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
            pick_q = str(state.get("metadata", {}).get("original_query") or state.get("user_query", ""))
            decision_output = generate_single_pick_decision(comps, query=pick_q, llm=get_direct_fast_llm())
            # Xác định và khóa linh kiện thắng cuộc (recommended_winner) vào memory để lượt sau "build theo con tốt hơn đó" không bị dính con thua cuộc
            try:
                from src.agents.memory import agent_memory
                session_id = state.get("session_id", "default_user")
                dec_first_lines = "\n".join(decision_output.splitlines()[:6]).lower()
                picked_winner = None
                for c in comps:
                    cname = (c.get("name") or "").strip()
                    if cname and cname.lower() in dec_first_lines:
                        picked_winner = cname
                        break
                if not picked_winner:
                    best_by_score = sorted(comps, key=lambda x: (x.get("expert_score") or 0), reverse=True)
                    picked_winner = best_by_score[0].get("name") if best_by_score else None
                if picked_winner:
                    agent_memory.update_comparison_context(
                        session_id=session_id,
                        recommended_winner=picked_winner,
                    )
                    agent_memory.update_build_context(session_id, {"recent_components": [picked_winner]})
            except Exception:
                pass
            return {"final_output": decision_output}

        # Header bảng so sánh đa cột linh hoạt
        header_row = "| Tiêu chí so sánh | " + " | ".join([f"**{c.get('name', 'Linh kiện')}**" for c in comps]) + " |\n"
        sep_row = "| :--- | " + " | ".join([":---" for _ in comps]) + " |\n"

        cat_row = "| **Phân loại** | " + " | ".join([f"`{c.get('category', 'Hardware')}`" for c in comps]) + " |\n"
        price_row = "| **Giá bán tham chiếu** | " + " | ".join([f"**{c.get('price_vnd', 0):,} VND**" if c.get('price_vnd') else "N/A" for c in comps]) + " |\n"
        score_row = "| **Điểm chuyên gia** | " + " | ".join([f"`{c.get('expert_score', 'N/A')}/10`" for c in comps]) + " |\n"

        rows = [header_row, sep_row, cat_row, price_row, score_row]

        # Kiểm tra các thông số đặc thù nếu có
        if any(c.get("vram_gb") for c in comps):
            vram_row = "| **Dung lượng VRAM** | " + " | ".join([f"{c.get('vram_gb', 'N/A')} GB {c.get('vram_type', '')}" if c.get('vram_gb') else "N/A" for c in comps]) + " |\n"
            rows.append(vram_row)
        if any(c.get("cores") for c in comps):
            core_row = "| **Số nhân / Luồng** | " + " | ".join([f"{c.get('cores', 'N/A')}C / {c.get('threads', 'N/A')}T" if c.get('cores') else "N/A" for c in comps]) + " |\n"
            rows.append(core_row)
        if any(c.get("base_clock_mhz") or c.get("boost_clock_mhz") for c in comps):
            clock_row = "| **Xung nhịp Boost** | " + " | ".join([f"{c.get('boost_clock_mhz', 'N/A')} MHz" if c.get('boost_clock_mhz') else "N/A" for c in comps]) + " |\n"
            rows.append(clock_row)
        if any(c.get("power_consumption_w") or c.get("base_tdp") or c.get("tdp_w") for c in comps):
            tdp_vals = []
            for c in comps:
                val = c.get("power_consumption_w") or c.get("base_tdp") or c.get("tdp_w")
                tdp_vals.append(f"{val}W" if val else "N/A")
            tdp_row = "| **Công suất TDP** | " + " | ".join(tdp_vals) + " |\n"
            rows.append(tdp_row)

        comp_names_str = " vs ".join([c.get("name", "") for c in comps])
        intro_text = f"Dưới đây là bảng so sánh trực diện giữa **{comp_names_str}** tại AI Build:\n\n"
        output = intro_text + "".join(rows)

        # Tìm linh kiện có điểm chuyên gia cao nhất để lưu ngữ cảnh cho lượt sau
        sorted_by_score = sorted(comps, key=lambda x: (x.get("expert_score") or 0), reverse=True)
        best_comp = sorted_by_score[0]
        runner_up = sorted_by_score[1] if len(sorted_by_score) > 1 else None

        # Dùng get_fast_llm() viết phần giải thích ưu/nhược điểm và điểm khác biệt bằng ngôn ngữ đời thường, dễ hiểu
        # cho người dùng phổ thông (thay vì in nguyên chuỗi thông số thô PL2 253W / 24C/32T / UHD 770).
        plain_analysis = ""
        try:
            from src.agents.nodes.conversational_rag_agent import get_direct_fast_llm
            llm = get_direct_fast_llm()
            if llm:
                comp_facts = []
                for c in comps:
                    comp_facts.append(
                        f"- {c.get('name')} | Giá: {int(c.get('price_vnd') or 0):,} VND | "
                        f"Cores/Threads: {c.get('cores')}/{c.get('threads')} | Boost: {c.get('boost_clock_ghz') or c.get('boost_clock_mhz')} | "
                        f"VRAM: {c.get('vram_gb')} | TDP: {c.get('tdp_w') or c.get('base_tdp')} | "
                        f"Ghi chú kỹ thuật kho: {c.get('pros') or c.get('professional_pros') or ''} / {c.get('cons') or c.get('technical_cons') or ''}"
                    )
                cmp_msgs = [
                    {
                        "role": "system",
                        "content": (
                            "Bạn là chuyên viên tư vấn phần cứng của AI Build — giải thích DỄ HIỂU cho người dùng phổ thông, không hàn lâm.\n"
                            "NHIỆM VỤ: Từ bảng thông số thật của các sản phẩm đang so sánh, hãy viết ngắn gọn (~120-160 từ) theo đúng 3 phần:\n"
                            "1. **Điểm khác biệt chính:** Nêu thẳng 1-2 điểm khác nhau thực tế nhất (VD: bản đuôi F không có đồ họa tích hợp nên bắt buộc gắn card rời, còn bản thường có sẵn để xuất hình khi chưa có card rời hoặc dùng dự phòng khi card lỗi; chênh lệch giá và sức mạnh thực tế).\n"
                            "2. **Ưu & nhược điểm dễ hiểu:** Tóm tắt theo trải nghiệm sử dụng thật (mượt tác vụ nào, có nóng không, cần tản nhiệt/nguồn loại gì) — TUYỆT ĐỐI KHÔNG chép nguyên thuật ngữ khó hiểu kiểu 'PL2 253W', '24C/32T Raptor Lake', 'UHD 770', 'Cache 36MB' mà phải diễn giải ra ý nghĩa thực tế.\n"
                            "3. **Nên chọn con nào:** Gợi ý rõ ràng ai nên chọn mẫu 1, ai nên chọn mẫu 2, kết bằng 1 câu hỏi mở ngắn.\n"
                            "QUY TẮC: Không dùng icon/emoji, không vẽ lại bảng."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Câu hỏi của khách: \"{state.get('user_query', '')}\"\n"
                            f"Dữ liệu thật từ kho Neo4j:\n" + "\n".join(comp_facts)
                        ),
                    },
                ]
                resp = llm.call(cmp_msgs)
                if resp and resp.strip():
                    plain_analysis = resp.strip()
        except Exception as _cmp_err:
            print(f"[component_comparison] LLM plain analysis notice: {_cmp_err}")

        if plain_analysis:
            output += "\n" + plain_analysis + "\n"
        else:
            output += "\n**Nhận xét nhanh:**\n"
            output += f"- **{best_comp.get('name')}** đang là lựa chọn nhỉnh hơn về hiệu năng tổng thể."
            if runner_up:
                output += f" Nếu muốn tối ưu chi phí hơn, bạn có thể cân nhắc **{runner_up.get('name')}**."
            output += "\n"

        if comps:
            try:
                from src.agents.memory import agent_memory
                session_id = state.get("session_id", "default_user")
                win_name = best_comp.get("name")
                c_names = [c["name"] for c in comps if c.get("name")]
                # Đưa linh kiện thắng cuộc lên đầu danh sách và lưu tường minh recommended_winner
                ordered_names = ([win_name] if win_name else []) + [n for n in c_names if n != win_name]
                agent_memory.update_comparison_context(
                    session_id=session_id,
                    recommended_winner=win_name,
                )
                agent_memory.update_build_context(session_id, {"recent_components": ordered_names})
            except Exception as e:
                pass

        return {"final_output": output}

    elif intent == "upgrade_consultation":
        up_res = state.get("upgrade_result") or {}
        if up_res.get("llm_analysis"):
            try:
                from src.agents.memory import agent_memory
                session_id = state.get("session_id", "default_user")
                cands = up_res.get("candidates", [])
                c_names = [c["name"] for c in cands if c.get("name")]
                if c_names:
                    agent_memory.update_build_context(session_id, {"recent_components": c_names})
            except Exception:
                pass
            ans_text = up_res["llm_analysis"]
            if "TƯ VẤN NÂNG CẤP" not in ans_text.upper():
                cat_lbl = (up_res.get("target_category") or "LINH KIỆN").upper()
                ans_text = f"### 🚀 TƯ VẤN NÂNG CẤP {cat_lbl}\n\n" + ans_text
            return {"final_output": ans_text}

        cat = up_res.get("target_category", "Linh kiện")
        budget = up_res.get("budget_vnd", 0)
        cands = up_res.get("candidates", [])
        is_catalog = up_res.get("is_catalog_list", False)

        if is_catalog and cands:
            output = format_catalog_markdown(cands, category=cat, budget=budget)
            try:
                from src.agents.memory import agent_memory
                session_id = state.get("session_id", "default_user")
                c_names = [c["name"] for c in cands if c.get("name")]
                agent_memory.update_comparison_context(
                    session_id=session_id,
                    base_component=c_names[0] if c_names else None,
                    target_component=c_names[1] if len(c_names) > 1 else None,
                    candidate_pool=c_names[:10]
                )
                agent_memory.update_build_context(session_id, {"recent_components": c_names[:10]})
            except Exception:
                pass
            return {"final_output": output}

        budget_str = f"ngân sách ~{budget:,} VND" if budget and budget > 0 else "phân khúc tối ưu P/P"
        action_verb = "chọn mua" if cat in ["Keyboard", "Audio"] else "nâng cấp linh kiện"
        output = (
            f"Dạ chào bạn, để {action_verb} **{cat.upper()}** trong tầm {budget_str}, mình đã tổng hợp các phương án sáng giá và tối ưu nhất có sẵn tại cửa hàng:\n\n"
            f"### 🚀 TƯ VẤN NÂNG CẤP {cat.upper()} ({budget_str.upper()})\n\n"
        )
        if not cands:
            output += (
                f"- Hiện tại hệ thống chưa tìm thấy sản phẩm **{cat}** nào khớp với mức ngân sách này trong kho hàng.\n"
                f"- **Gợi ý từ PC Advisor:** Bạn có thể cân nhắc tăng ngân sách một chút để tiếp cận các dòng sản phẩm chất lượng hơn, hoặc chia sẻ thêm nhu cầu cụ thể để mình hỗ trợ tìm kiếm linh hoạt nhất nhé!"
            )
        else:
            for idx, c in enumerate(cands, 1):
                p = f"{c.get('price_vnd', 0):,} VND" if c.get('price_vnd') else "Liên hệ"
                score = c.get('expert_score') or "8.5"
                rev = c.get('review_summary') or c.get('danh_gia_chuyen_gia') or c.get('expert_verdict') or ""
                sim = c.get('similarity_score')
                sim_str = f" | **Độ phù hợp ngữ nghĩa:** `{sim*100:.1f}%`" if sim else ""
                
                output += (
                    f"#### {idx}. {c.get('name')}\n"
                    f"- **Mã SKU:** `{c.get('sku', 'N/A')}` | **Giá tham chiếu:** **{p}** | **Điểm chuyên gia:** `{score}/10`{sim_str}\n"
                )
                # Thông số đặc thù từng danh mục
                if c.get("switch"):
                    output += f"- **Loại Switch:** `{c['switch']}`\n"
                if c.get("connectivity"):
                    output += f"- **Kết nối:** `{c['connectivity']}`\n"
                if c.get("keyboard_type"):
                    output += f"- **Layout/Loại phím:** `{c['keyboard_type']}`\n"
                if c.get("audio_type"):
                    output += f"- **Dòng tai nghe/loa:** `{c['audio_type']}`\n"
                if c.get("vram_gb"):
                    output += f"- **VRAM:** `{c['vram_gb']} GB {c.get('vram_type', '')}`\n"
                if c.get("cores"):
                    output += f"- **Nhân/Luồng:** `{c['cores']} Cores / {c.get('threads', c['cores'])} Threads`\n"
                if c.get("cooler_type"):
                    output += f"- **Loại tản nhiệt:** `{c['cooler_type']}`\n"
                if c.get("max_tdp_w"):
                    output += f"- **Khả năng tản nhiệt (TDP):** `{c['max_tdp_w']}W`\n"
                if c.get("fan_size_mm"):
                    output += f"- **Kích thước quạt:** `{c['fan_size_mm']} mm`\n"
                if c.get("radiator_size_mm"):
                    output += f"- **Kích thước Radiator:** `{c['radiator_size_mm']} mm`\n"
                if c.get("socket_support"):
                    output += f"- **Socket hỗ trợ:** `{c['socket_support']}`\n"
                if c.get("form_factor") and cat == "Case":
                    output += f"- **Chuẩn bo mạch hỗ trợ:** `{c['form_factor']}`\n"
                if c.get("max_gpu_length_mm"):
                    output += f"- **Chiều dài VGA tối đa:** `{c['max_gpu_length_mm']} mm`\n"
                if c.get("wattage_w"):
                    output += f"- **Công suất nguồn:** `{c['wattage_w']}W` ({c.get('efficiency_rating', 'Chuẩn 80 Plus')})\n"
                if c.get("capacity_gb") and cat in ["Storage", "RAM"]:
                    cap = f"{c['capacity_gb'] // 1000} TB" if c['capacity_gb'] >= 1000 else f"{c['capacity_gb']} GB"
                    output += f"- **Dung lượng:** `{cap}`\n"
                if c.get("read_speed_mb_s"):
                    output += f"- **Tốc độ đọc/ghi:** `{c['read_speed_mb_s']} MB/s` / `{c.get('write_speed_mb_s', 'N/A')} MB/s`\n"
                if c.get("recommended_psu_w"):
                    output += f"- **Yêu cầu nguồn tối thiểu:** `{c['recommended_psu_w']}W`\n"

                # Trích xuất đánh giá thực tế từ Vector Review Index
                pros_val = c.get("uu_diem") or c.get("pros") or c.get("professional_pros")
                cons_val = c.get("nhuoc_diem") or c.get("cons") or c.get("technical_cons")
                if pros_val:
                    output += f"- **Ưu điểm thực tế:** {pros_val}\n"
                if cons_val:
                    output += f"- **Nhược điểm cần lưu ý:** {cons_val}\n"
                if c.get("do_on_nhiet_do"):
                    output += f"- **Độ ồn & Nhiệt độ:** {c['do_on_nhiet_do']}\n"
                elif rev:
                    output += f"- **Đánh giá chuyên gia:** {rev}\n"
                output += "\n"

        # Lời khuyên kỹ thuật chuyên sâu theo danh mục
        if cat == "Cooler":
            tech_notes = (
                f"1. **Chiều cao tản nhiệt:** Đảm bảo chiều cao tản (đặc biệt tản khí tháp đôi) không vượt quá bề ngang cho phép của vỏ case hiện tại.\n"
                f"2. **Khả năng gắn Radiator:** Nếu chọn tản nước AIO (240mm/360mm), hãy kiểm tra nóc hoặc mặt trước vỏ case có đủ vị trí gắn không.\n"
                f"3. **Ngàm gắn Socket:** Kiểm tra tản nhiệt có sẵn ngàm tương thích với CPU của bạn (ví dụ Intel LGA1700 hoặc AMD AM4/AM5).\n"
            )
        elif cat == "Case":
            tech_notes = (
                f"1. **Chuẩn bo mạch (Form Factor):** Đảm bảo case hỗ trợ đúng chuẩn Mainboard của bạn (ATX, Micro-ATX hay Mini-ITX).\n"
                f"2. **Chiều dài card đồ họa (VGA):** Đảm bảo khoang chứa VGA đủ dài để cắm vừa chiếc card hiện tại hoặc dự định nâng cấp.\n"
                f"3. **Luồng gió tản nhiệt (Airflow):** Ưu tiên case có mặt trước dạng lưới (Mesh) để hút gió mát làm mát linh kiện bên trong.\n"
            )
        elif cat == "PSU":
            tech_notes = (
                f"1. **Công suất thực:** Đảm bảo nguồn dư ít nhất 100W - 150W so với tổng tiêu thụ TDP của toàn bộ linh kiện.\n"
                f"2. **Cáp cấp nguồn phụ:** Kiểm tra nguồn có đủ số đầu cắm PCIe 8-pin hoặc chuẩn 12VHPWR cho card màn hình.\n"
                f"3. **Chứng nhận hiệu suất:** Ưu tiên chọn nguồn đạt chuẩn 80 Plus Bronze hoặc Gold trở lên để tiết kiệm điện và bền bỉ.\n"
            )
        elif cat == "Storage":
            tech_notes = (
                f"1. **Chuẩn khe cắm M.2:** Kiểm tra bo mạch chủ hỗ trợ chuẩn PCIe 4.0 x4 hay PCIe 3.0 x4 để tận dụng tối đa tốc độ đọc ghi.\n"
                f"2. **Tản nhiệt ổ cứng:** Ổ SSD NVMe tốc độ cao nên được lắp kèm giáp tản nhiệt (Heatsink) trên Mainboard để tránh bị nghẽn nhiệt độ.\n"
            )
        elif cat == "RAM":
            tech_notes = (
                f"1. **Chuẩn RAM DDR4 vs DDR5:** Bo mạch chủ dùng chuẩn RAM nào thì bắt buộc phải mua đúng chuẩn RAM đó.\n"
                f"2. **Kênh đôi (Dual Channel):** Nên ưu tiên cắm theo cặp (2 thanh 8GB hoặc 2 thanh 16GB) để băng thông bộ nhớ đạt mức cao nhất.\n"
            )
        elif cat == "Mainboard":
            tech_notes = (
                f"1. **Socket & Chipset:** Đảm bảo Socket khớp với CPU bạn đang dùng (LGA1700 cho Intel Gen 12-14, AM5 cho AMD Ryzen 7000-9000).\n"
                f"2. **Dàn cấp nguồn VRM:** Nếu đi kèm CPU ăn điện cao, hãy chọn Mainboard có giáp tản nhiệt VRM dày dặn.\n"
            )
        elif cat == "Keyboard":
            tech_notes = (
                f"1. **Cảm giác gõ (Switch):** Switch Linear (Red/Pink/Jelly Pink) gõ êm mượt thích hợp văn phòng, ban đêm; Tactile (Brown) có khấc phản hồi êm; Clicky (Blue) tiếng gõ giòn đanh.\n"
                f"2. **Chế độ kết nối:** Bàn phím 3 Mode (Không dây 2.4Ghz / Bluetooth / Cáp Type-C) linh hoạt kết nối cùng lúc cả PC, Laptop và điện thoại.\n"
                f"3. **Tính năng Hot-swap:** Mạch hotswap giúp bạn dễ dàng tự thay switch hoặc custom foam tiêu âm mà không cần hàn mạch phức tạp.\n"
            )
        elif cat == "Audio":
            tech_notes = (
                f"1. **Kiểu kết nối:** Kết nối Bluetooth tiện di chuyển; Kết nối có dây 3.5mm/Type-C cho độ trễ âm thanh siêu thấp khi chiến game FPS.\n"
                f"2. **Khả năng cách âm:** Tai nghe có chống ồn chủ động (ANC) giúp bạn tập trung tối đa khi làm việc ở không gian ồn ào.\n"
                f"3. **Đệm tai & Headband:** Chọn đệm tai thoáng khí để đeo nhiều giờ liên tục không bị nóng hoặc đau vành tai.\n"
            )
        else:
            tech_notes = (
                f"1. **Kiểm tra công suất nguồn (PSU):** Đảm bảo bộ nguồn hiện tại có công suất thực và đầu cấp nguồn phụ đáp ứng đủ cho linh kiện mới.\n"
                f"2. **Kích thước thùng case:** Đảm bảo kích thước linh kiện vừa vặn với vỏ case bạn đang dùng.\n"
                f"3. **Chuẩn giao tiếp:** Đảm bảo bo mạch chủ tương thích Socket và chuẩn giao tiếp PCIe/DDR.\n"
            )

        action_label = "chọn mua" if cat in ["Keyboard", "Audio"] else "nâng cấp"
        output += (
            f"#### ⚙️ Lưu ý kỹ thuật khi {action_label} {cat.upper()}:\n"
            + tech_notes + "\n"
            f"> 💡 *Toàn bộ sản phẩm đều sẵn hàng tại shop, được bảo hành chính hãng và hỗ trợ đổi mới trong 30 ngày. Bạn cần hỗ trợ thêm thông tin gì không ạ?*"
        )
        if cands:
            try:
                from src.agents.memory import agent_memory
                session_id = state.get("session_id", "default_user")
                c_names = [c["name"] for c in cands if c.get("name")]
                agent_memory.update_comparison_context(
                    session_id=session_id,
                    base_component=c_names[0] if c_names else None,
                    target_component=c_names[1] if len(c_names) > 1 else None,
                    candidate_pool=c_names
                )
            except Exception as e:
                pass

        return {"final_output": output}

    elif intent == "troubleshoot":
        diag = state.get("diagnostic_result") or {}
        if isinstance(diag, dict) and diag.get("llm_analysis"):
            return {"final_output": diag["llm_analysis"]}
        if isinstance(diag, str) and len(diag.strip()) > 20:
            return {"final_output": diag.strip()}

        symptom = diag.get("symptom", "Sự cố phần cứng / phần mềm")
        causes = diag.get("causes", [])
        steps = diag.get("diagnostic_steps", [])
        severity = diag.get("severity", "Medium")

        causes_text = "\n".join(f"- {c}" for c in causes)
        steps_text = "\n".join(steps) if steps else "- Vui lòng liên hệ kỹ thuật viên để được kiểm tra trực tiếp."

        output = (
            f"### 🛠️ CHẨN ĐOÁN SỰ CỐ & HƯỚNG DẪN XỬ LÝ\n\n"
            f"**Mức độ nghiêm trọng:** `{severity}`\n\n"
            f"#### 🔍 1. Các nguyên nhân có khả năng cao nhất:\n"
            f"{causes_text}\n\n"
            f"#### 📋 2. Các bước cô lập & xử lý sự cố (Step-by-Step):\n"
            f"{steps_text}\n\n"
            f"> 💡 **Lưu ý an toàn:** Luôn rút phích cắm điện nguồn trước khi thao tác cắm lại linh kiện hoặc vệ sinh máy. "
            f"Nếu sau các bước trên máy vẫn chưa hoạt động bình thường, bạn có thể mang máy đến showroom để được kỹ thuật viên đo dòng miễn phí!"
        )
        return {"final_output": output}

    elif intent == "basic_compatibility":
        compat = state.get("compatibility_result") or {}
        if isinstance(compat, dict) and compat.get("llm_analysis"):
            return {"final_output": compat["llm_analysis"]}
        details = compat.get("details", {})
        sock_detail = details.get("socket_check")
        failed = compat.get("failed_rules", [])
        warnings = compat.get("warnings", [])
        passed = compat.get("passed_rules", [])
        is_ok = compat.get("is_compatible", False)
        status_raw = compat.get("status", "")

        # KHÓA CHẶT TRẠNG THÁI TỔNG THỂ (ZERO CONTRADICTION RULE):
        # Nếu có BẤT KỲ quy tắc cứng nào thất bại (failed_rules) hoặc is_compatible = False -> TUYỆT ĐỐI không thể "TƯƠNG THÍCH HOÀN TOÀN"
        if len(failed) > 0 or not is_ok:
            if status_raw in ("UNVERIFIED", "MISSING_DATA") and len(failed) == 0:
                overall_status = "⚠️ CHƯA ĐỦ THÔNG SỐ XÁC MINH"
            else:
                overall_status = "❌ KHÔNG TƯƠNG THÍCH"
        elif len(passed) > 0:
            overall_status = "✅ TƯƠNG THÍCH HOÀN TOÀN"
        else:
            overall_status = "⚠️ CHƯA ĐỦ THÔNG SỐ XÁC MINH"

        if sock_detail:
            cpu_disp = sock_detail.get("cpu_name", "Chưa xác định")
            cpu_sock = sock_detail.get("cpu_socket")
            mb_disp = sock_detail.get("mainboard_name", "Chưa xác định")
            mb_sock = sock_detail.get("main_socket")
            conclusion = sock_detail.get("conclusion", "")

            output = (
                f"Dạ chào bạn, dưới đây là kết quả kiểm tra tương thích kỹ thuật chi tiết giữa các linh kiện bạn yêu cầu:\n\n"
                f"### ⚙️ KẾT QUẢ KIỂM TRA TƯƠNG THÍCH PHẦN CỨNG\n"
                f"- **Trạng thái tổng quan:** **{overall_status}**\n"
                f"- **CPU:** {cpu_disp} (Socket: {cpu_sock or 'Chưa có dữ liệu'})\n"
                f"- **Mainboard:** {mb_disp} (Socket: {mb_sock or 'Chưa có dữ liệu'})\n"
                f"- **Đánh giá Socket:** {conclusion}\n"
            )

            other_failed = [f for f in failed if f != conclusion]
            other_warn = [w for w in warnings if w != conclusion]
            other_passed = [p for p in passed if not p.startswith("Socket tương thích")]

            if other_failed:
                output += f"\n#### 🔍 Lưu ý kỹ thuật & Xung đột phát hiện:\n" + "\n".join(f"- {f}" for f in other_failed) + "\n"
            if other_warn:
                output += f"\n#### 💡 Khuyến nghị tối ưu thêm:\n" + "\n".join(f"- {w}" for w in other_warn) + "\n"
            if other_passed:
                output += f"\n#### ✅ Các tiêu chí tương thích đạt chuẩn:\n" + "\n".join(f"- {p}" for p in other_passed) + "\n"

            return {"final_output": output}
        else:
            passed_text = "\n".join(f"- {p}" for p in passed) if passed else ""
            failed_text = "\n".join(f"- {f}" for f in failed) if failed else ""
            warn_text = "\n".join(f"- 💡 {w}" for w in warnings) if warnings else ""

            conclusion_text = failed_text if failed_text else (passed_text if passed_text else (warn_text if warn_text else "- Chưa đủ thông số kỹ thuật để kết luận."))

            output = (
                f"Dạ chào bạn, dưới đây là kết quả kiểm tra tương thích kỹ thuật chi tiết giữa các linh kiện bạn yêu cầu:\n\n"
                f"### ⚙️ KẾT QUẢ KIỂM TRA TƯƠNG THÍCH PHẦN CỨNG\n"
                f"- **Trạng thái tổng quan:** **{overall_status}**\n\n"
                f"#### 🔍 Chi tiết đánh giá kỹ thuật:\n" + conclusion_text + "\n"
            )
            if warn_text and warn_text not in conclusion_text:
                output += f"\n#### 💡 Khuyến nghị tối ưu thêm:\n{warn_text}\n"
            return {"final_output": output}

    elif intent == "store_policy":
        ans_policy = state.get("final_output")
        if not ans_policy:
            policy = state.get("policy_result") or {}
            ans_policy = policy.get("content", "")
        if "THÔNG TIN CỬA HÀNG" not in ans_policy.upper():
            ans_policy = "### 🏢 THÔNG TIN CỬA HÀNG & CHÍNH SÁCH HỖ TRỢ (Bảo hành & Trả góp 0%)\n\n" + ans_policy
        elif "Trả góp" not in ans_policy and "trả góp" in ans_policy.lower():
            ans_policy = ans_policy + "\n\n> 💡 *Hỗ trợ chương trình Trả góp 0% lãi suất & Bảo hành chính hãng tại hệ thống.*"
        return {"final_output": ans_policy}

    elif intent == "out_of_scope":
        oos = state.get("out_of_scope_result") or (
            "Dạ chào bạn, tôi là **PC Advisor** – trợ lý ảo chuyên sâu về tư vấn cấu hình, phần cứng và giải pháp kỹ thuật máy tính PC.\n\n"
            "Câu hỏi của bạn hiện nằm ngoài phạm vi chuyên môn của tôi (tôi không hỗ trợ thông tin về các chủ đề đời sống, du lịch, thời trang, ẩm thực, xe cộ, v.v.).\n\n"
            "💡 Nếu bạn cần tư vấn linh kiện, kiểm tra tương thích, nâng cấp máy hoặc xây dựng một cấu hình PC phục vụ cho công việc hay giải trí, hãy cho tôi biết nhé! Tôi luôn sẵn sàng hỗ trợ bạn."
        )
        return {"final_output": oos}

    elif intent == "clarification_needed":
        clf = state.get("clarification_result")
        if not clf:
            from src.services.workload_analyzer import format_clarification_advisory
            clf = format_clarification_advisory()
        return {"final_output": clf}

    elif intent == "general_qa":
        qa = state.get("general_qa_result") or "Tôi đã ghi nhận câu hỏi của bạn. Hãy cho tôi biết thêm chi tiết để hỗ trợ tốt nhất nhé!"
        return {"final_output": qa}

    elif intent == "laptop_consultation":
        lp_res = state.get("laptop_result") or {}
        laptops = lp_res.get("laptops", [])
        budget = lp_res.get("budget", 0)
        advice = lp_res.get("expert_advice", "")

        if not laptops:
            query = state.get("user_query", "")
            return {
                "final_output": (
                    f"Hiện tại AI Build chưa tìm thấy mẫu Laptop nào còn hàng khớp hoàn toàn với yêu cầu **\"{query}\"**.\n\n"
                    f"Bạn có thể cho mình biết thêm khoảng ngân sách linh hoạt hơn hoặc thương hiệu ưa thích (Asus, Acer, Dell, HP, Lenovo, MSI, MacBook...) để mình lọc các mẫu gần nhất nhé!"
                )
            }

        budget_str = f" trong tầm **{budget:,} VND**" if budget > 0 else ""
        table_lines = [
            "| STT | Loại | Tên sản phẩm | Đơn giá |",
            "| :---: | :--- | :--- | ---: |",
        ]
        spec_lines = []
        for idx, lp in enumerate(laptops, 1):
            p_vnd = int(lp.get("price_vnd") or 0)
            p_str = f"{p_vnd:,} VND" if p_vnd > 0 else "Liên hệ"
            table_lines.append(f"| {idx} | Laptop | {lp.get('name')} | {p_str} |")
            specs_brief = " | ".join(
                s for s in [
                    f"CPU: {lp.get('cpu')}" if lp.get("cpu") else "",
                    f"GPU: {lp.get('gpu')}" if lp.get("gpu") else "",
                    f"RAM: {lp.get('ram')}" if lp.get("ram") else "",
                    f"SSD: {lp.get('storage')}" if lp.get("storage") else "",
                    f"Màn: {lp.get('display')}" if lp.get("display") else "",
                    f"Nặng: {lp.get('weight')}" if lp.get("weight") else "",
                ] if s
            )
            spec_lines.append(f"- **{lp.get('name')}:** {specs_brief}")

        parts = [
            f"Dưới đây là các mẫu **Laptop chính hãng sẵn hàng** tại AI Build phù hợp nhất với nhu cầu của bạn{budget_str}:",
            "\n".join(table_lines),
            "**Thông số nhanh:**\n" + "\n".join(spec_lines),
        ]
        if advice:
            parts.append(f"**Nhận xét chi tiết:**\n{advice}")
        else:
            parts.append("Bạn muốn mình so sánh sâu hơn mẫu nào hoặc thêm vào giỏ hàng giúp bạn không?")

        output = "\n\n".join(parts)

        try:
            from src.agents.memory import agent_memory
            session_id = state.get("session_id", "default_user")
            l_names = [lp["name"] for lp in laptops if lp.get("name")]
            if l_names:
                agent_memory.set_recent_components(session_id, l_names)
                agent_memory.update_build_context(session_id, {"last_cart_items": l_names})
        except Exception:
            pass

        return {"final_output": output}

    elif intent == "desktop_consultation":
        dt_res = state.get("desktop_result") or {}
        desktops = dt_res.get("desktops", [])
        budget = dt_res.get("budget", 0)
        advice = dt_res.get("expert_advice", "")

        if not desktops:
            query = state.get("user_query", "")
            return {
                "final_output": (
                    f"Hiện tại AI Build chưa tìm thấy bộ PC lắp sẵn/đồng bộ nào khớp hoàn toàn với yêu cầu **\"{query}\"**.\n\n"
                    f"Bạn có thể mở rộng khoảng ngân sách hoặc chuyển sang **build PC tùy chỉnh theo linh kiện** để mình tối ưu sát nhu cầu nhất nhé!"
                )
            }

        budget_str = f" trong tầm **{budget:,} VND**" if budget > 0 else ""
        table_lines = [
            "| STT | Loại | Tên sản phẩm | Đơn giá |",
            "| :---: | :--- | :--- | ---: |",
        ]
        spec_lines = []
        for idx, dt in enumerate(desktops, 1):
            p_vnd = int(dt.get("price_vnd") or 0)
            p_str = f"{p_vnd:,} VND" if p_vnd > 0 else "Liên hệ"
            table_lines.append(f"| {idx} | Desktop PC | {dt.get('name')} | {p_str} |")
            specs_brief = " | ".join(
                s for s in [
                    f"CPU: {dt.get('cpu')}" if dt.get("cpu") else "",
                    f"GPU: {dt.get('gpu')}" if dt.get("gpu") else "",
                    f"RAM: {dt.get('ram')}" if dt.get("ram") else "",
                    f"SSD: {dt.get('storage')}" if dt.get("storage") else "",
                ] if s
            )
            spec_lines.append(f"- **{dt.get('name')}:** {specs_brief}")

        parts = [
            f"Dưới đây là các bộ **PC lắp sẵn / đồng bộ chính hãng** tại AI Build phù hợp nhất với nhu cầu của bạn{budget_str}:",
            "\n".join(table_lines),
            "**Thông số nhanh:**\n" + "\n".join(spec_lines),
        ]
        if advice:
            parts.append(f"**Nhận xét chi tiết:**\n{advice}")
        else:
            parts.append("Bạn muốn mình so sánh sâu hơn bộ nào, chuyển sang tự build linh kiện hay thêm vào giỏ hàng giúp bạn không?")

        output = "\n\n".join(parts)

        try:
            from src.agents.memory import agent_memory
            session_id = state.get("session_id", "default_user")
            dt_names = [dt["name"] for dt in desktops if dt.get("name")]
            if dt_names:
                agent_memory.set_recent_components(session_id, dt_names)
                agent_memory.update_build_context(session_id, {"last_cart_items": dt_names})
        except Exception:
            pass

        return {"final_output": output}

    else:
        # deep_consultation: lấy từ crewai_report hoặc state["final_output"]
        crew_report = state.get("crewai_report")
        if crew_report and len(crew_report.strip()) > 20:
            final_ans = crew_report
        else:
            final_ans = state.get("final_output", "Đã hoàn thành tư vấn cấu hình.")
        output = final_ans

    # Tự động cập nhật các linh kiện vừa được tư vấn vào bộ nhớ phiên agent_memory
    try:
        from src.agents.memory import agent_memory
        session_id = state.get("session_id", "default_user")
        mentioned_comps = []
        if intent == "upgrade_consultation":
            up_res = state.get("upgrade_result") or {}
            cands = up_res.get("candidates", [])
            mentioned_comps = [c["name"] for c in cands if c.get("name")]
        elif intent == "component_comparison":
            comp_res = state.get("comparison_result") or {}
            comps = comp_res.get("components", [])
            mentioned_comps = [c["name"] for c in comps if c.get("name")]
        elif intent == "component_inquiry":
            inq = state.get("inquiry_result")
            if inq and inq.get("name"):
                mentioned_comps = [inq["name"]]

        if mentioned_comps:
            agent_memory.update_build_context(session_id, {"recent_components": mentioned_comps})
    except Exception as mem_err:
        print(f"[node_hybrid_finalize] Warning updating memory context: {mem_err}")

    # Khử rò rỉ thuật ngữ kỹ thuật cơ sở dữ liệu nội bộ
    def _clean_internal_tech_jargon(text: str) -> str:
        if not text:
            return text
        patterns = [
            (r"(?i)trong danh sách Neo4j", "trong danh sách sản phẩm gợi ý"),
            (r"(?i)từ danh sách Neo4j", "từ danh sách sản phẩm tại shop"),
            (r"(?i)danh sách Neo4j", "danh sách sản phẩm chính hãng"),
            (r"(?i)kho hàng Neo4j", "kho hàng TechShop"),
            (r"(?i)kho Neo4j", "kho hàng TechShop"),
            (r"(?i)cơ sở tri thức Neo4j", "hệ sinh thái sản phẩm chính hãng"),
            (r"(?i)trong cơ sở dữ liệu Neo4j", "tại kho hàng TechShop"),
            (r"(?i)cơ sở dữ liệu Neo4j", "kho hàng TechShop"),
            (r"(?i)trong cơ sở dữ liệu", "tại cửa hàng TechShop"),
            (r"(?i)từ cơ sở dữ liệu", "từ kho hàng TechShop"),
            (r"(?i)cơ sở dữ liệu", "kho hàng TechShop"),
            (r"(?i)trong CSDL", "tại kho hàng TechShop"),
            (r"(?i)\bCSDL\b", "kho hàng TechShop"),
            (r"(?i)Neo4j Knowledge Graph", "tiêu chuẩn kỹ thuật phần cứng"),
            (r"(?i)Knowledge Graph", "kho dữ liệu phần cứng"),
            (r"(?i)\bNeo4j\b", "TechShop"),
        ]
        res = text
        for pat, repl in patterns:
            res = re.sub(pat, repl, res)
        return res

    output = _clean_internal_tech_jargon(output)
    return {"final_output": output}
