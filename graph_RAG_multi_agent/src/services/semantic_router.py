"""
Contextual Query Rewriter & Semantic Structured Router (Agentic GraphRAG Tier-2 Router).

Thay thế cơ chế bắt keyword cứng dễ sai route bằng 1 lần gọi LLM Structured JSON (~200-350ms trên Groq):
1. Contextual Query Rewriting: Tự động sửa lỗi chính tả tiếng Việt ("nguốn" -> "nguồn", "còn này" -> tên linh kiện thật)
   và giải quyết đại từ dựa trên lịch sử 4 lượt gần nhất + cấu hình đang bàn.
2. Semantic Intent Classification: Phân loại chính xác vào 14 nhánh LangGraph bất kể cách diễn đạt tự nhiên.
3. Clean Entity Extraction: Trích xuất chuẩn category, components, keyword (chỉ mã model/spec, không dính cả câu), budget_vnd.
4. Graceful Fallback: Tự động fallback về rule-based `classify_user_intent` nếu không có API key hoặc lỗi mạng.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional

VALID_INTENTS = {
    "greeting",
    "general_qa",
    "component_inquiry",
    "component_comparison",
    "upgrade_consultation",
    "troubleshoot",
    "basic_compatibility",
    "store_policy",
    "laptop_consultation",
    "desktop_consultation",
    "deep_consultation",
    "out_of_scope",
    "clarification_needed",
    "email_quote",
}

VALID_CATEGORIES = {
    "CPU", "GPU", "Mainboard", "RAM", "Storage", "PSU", "Cooler", "Case",
    "Monitor", "Mouse", "Keyboard", "Audio", "Networking", "Software",
    "Laptop", "Desktop"
}

_ROUTER_SYSTEM_PROMPT = """Bạn là bộ định tuyến ngữ nghĩa (Semantic Router & Query Rewriter) của trợ lý phần cứng PC AI Build.
Nhiệm vụ: Đọc NGỮ CẢNH HỘI THOẠI và CÂU HỎI MỚI của khách hàng, sau đó trả về DUY NHẤT 1 JSON hợp lệ (không giải thích thêm, không markdown ngoài JSON).

DANH SÁCH 14 INTENT HỢP LỆ (CHỌN ĐÚNG 1):
1. "deep_consultation": Muốn build/ráp trọn bộ PC mới ĐÃ CÓ ngân sách cụ thể, HOẶC chốt phương án / sửa / cập nhật / xuất lại bảng cấu hình PC vừa tư vấn ở lượt trước (VD: "chốt con này đưa lại danh sách linh kiện mới đi", "chốt phương án 1 lên lại bảng linh kiện", "đổi card này và gửi lại cấu hình mới").
2. "clarification_needed": Muốn build/ráp trọn bộ PC mới nhưng CHƯA có ngân sách cụ thể (KỂ CẢ khi khách đã nêu 1 linh kiện như "build cho tôi pc có gpu 4070 ti", "ráp máy dùng i5-13400f" hay "làm cái thùng máy" — tuyệt đối không tự đoán ngân sách).
3. "basic_compatibility": Hỏi kiểm tra tương thích giữa linh kiện (VD: "con này lắp nguồn 500W ổn không?", "i5-13400F gắn main H610 được không?", "RAM DDR5 có cắm main B760M DDR4 không?").
4. "troubleshoot": Báo lỗi, triệu chứng hỏng hóc, máy kêu to, màn hình bị sọc/đen/xanh, sập nguồn, giật lag, không lên hình, lỗi phần cứng/phần mềm.
5. "component_inquiry": Tìm mua, xem danh sách, hỏi giá hoặc thông số của 1 linh kiện / 1 danh mục sản phẩm (VD: "mua ram ddr4", "cho vài bộ nguồn phù hợp", "RTX 4060 giá bao nhiêu").
6. "component_comparison": So sánh 2+ linh kiện hoặc hỏi "con nào tốt hơn / nên chọn cái nào" giữa các ứng viên đang bàn.
7. "upgrade_consultation": Đã có máy cũ và muốn nâng cấp / thay lẻ 1-2 linh kiện (VD: "đang dùng GTX 1650 muốn lên card 8 triệu").
8. "laptop_consultation": Tư vấn hoặc tìm mua Laptop / máy tính xách tay.
9. "desktop_consultation": CHỈ chọn khi khách hỏi rõ về máy tính đồng bộ / PC lắp sẵn nguyên bộ có sẵn mã máy (VD: "PC lắp sẵn", "PC đồng bộ Dell/HP/Phong Vũ", "máy tính để bàn nguyên bộ"). Nếu khách nói chung "mần/làm/ráp/tìm cái PC có chip i9 / card 4070..." -> ĐÓ LÀ BUILD PC TÙY CHỈNH ("deep_consultation" hoặc "clarification_needed"), TUYỆT ĐỐI KHÔNG chọn "desktop_consultation"!
10. "store_policy": Hỏi thuần về chính sách bảo hành, đổi trả, trả góp 0%, giao hàng, địa chỉ, giờ mở cửa, thanh toán SePay.
11. "email_quote": Yêu cầu gửi báo giá cấu hình qua email.
12. "greeting": Chỉ chào hỏi, cảm ơn, tạm biệt hoặc hỏi bot làm được gì.
13. "out_of_scope": Câu hỏi hoàn toàn ngoài lĩnh vực công nghệ PC/Laptop/Phụ kiện (du lịch, nấu ăn, điện thoại iPhone, máy chủ Xeon ECC...).
14. "general_qa": Hỏi đáp kiến thức phần cứng chung, giải thích thuật ngữ, hỏi lý do lựa chọn linh kiện.

QUY TẮC VIẾT LẠI CÂU HỎI (rewritten_query):
- Nếu câu hỏi chứa đại từ ("con này", "còn này", "card đó", "bộ trên", "nó", "linh kiện tốt hơn", "con tốt hơn ở trên", "con thắng cuộc") hoặc viết tắt/sai chính tả ("nguốn" -> "nguồn", "ddr 4" -> "DDR4"), hãy BẮT BUỘC thay thế bằng DUY NHẤT TÊN LINH KIỆN THẮNG CUỘC / ĐƯỢC KHUYÊN DÙNG ở lượt trước (VD: chỉ ghi "Gigabyte GeForce RTX 3060 WINDFORCE OC 12G", TUYỆT ĐỐI KHÔNG nhắc lại con yếu hơn như RTX 3050).
- KHÔNG đổi câu hỏi chốt chọn ("cái nào tốt hơn", "con nào ngon hơn") thành câu "so sánh chung chung": hãy giữ rõ ý hỏi chốt chọn 1 sản phẩm tốt hơn (VD: "Giữa RTX 3060 12GB và RTX 3050 8GB thì cái nào tốt hơn?").
- Nếu câu hỏi đã rõ ràng độc lập, giữ nguyên ý nghĩa và chỉ sửa lỗi chính tả rõ ràng.

QUY TẮC TRÍCH XUẤT entities:
- "category": 1 trong [CPU, GPU, Mainboard, RAM, Storage, PSU, Cooler, Case, Monitor, Mouse, Keyboard, Audio, Networking, Software, Laptop, Desktop] hoặc null.
- "components": Mảng tên các linh kiện cụ thể được nhắc tới hoặc suy ra từ ngữ cảnh (VD: ["RTX 4060 Ti", "Nguồn 500W"]). KHÔNG nhét từ vô nghĩa như "con này", "sản phẩm".
- "keyword": CHỈ trích mã model hoặc đặc tả kỹ thuật ngắn (VD: "DDR4", "DDR5", "650W", "RTX 4060", "AIO"). Nếu người dùng chỉ xin gợi ý chung theo danh mục (VD: "cho vài bộ nguồn phù hợp") thì để null.
- "budget_vnd": Số nguyên VND nếu có nhắc ngân sách (VD: "20 củ" -> 20000000), không có thì null.

ĐỊNH DẠNG JSON BẮT BUỘC:
{
  "rewritten_query": "...",
  "intent": "...",
  "confidence": 0.95,
  "entities": {
    "category": null,
    "components": [],
    "keyword": null,
    "budget_vnd": null
  }
}"""


def _extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """Bóc tách an toàn đối tượng JSON đầu tiên từ phản hồi LLM."""
    if not raw_text:
        return None
    text = raw_text.strip()
    # Loại bỏ khối <think>...</think> nếu model reasoning (Qwen3) sinh ra
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    m_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if m_block:
        try:
            obj = json.loads(m_block.group(1))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(text[start : end + 1])
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def _sanitize_router_result(
    parsed: Dict[str, Any],
    original_query: str,
) -> Optional[Dict[str, Any]]:
    """Chuẩn hóa và xác thực output JSON từ Semantic Router để không bao giờ gây lỗi downstream."""
    if not isinstance(parsed, dict):
        return None

    intent = str(parsed.get("intent") or "").strip().lower()
    if intent not in VALID_INTENTS:
        return None

    rewritten = str(parsed.get("rewritten_query") or "").strip()
    if not rewritten or len(rewritten) < 2:
        rewritten = original_query

    raw_ent = parsed.get("entities") if isinstance(parsed.get("entities"), dict) else {}

    cat = raw_ent.get("category")
    if isinstance(cat, str):
        cat_clean = cat.strip()
        # Chuẩn hóa chữ hoa/thường về tập VALID_CATEGORIES
        matched_cat = next((vc for vc in VALID_CATEGORIES if vc.lower() == cat_clean.lower()), None)
        cat = matched_cat
    else:
        cat = None

    noise_comps = {
        "con này", "còn này", "cái này", "con đó", "còn đó", "sản phẩm",
        "linh kiện", "cái nào", "con nào", "none", "null", ""
    }
    comps: List[str] = []
    if isinstance(raw_ent.get("components"), list):
        for c in raw_ent["components"]:
            cs = str(c or "").strip()
            if len(cs) >= 2 and cs.lower() not in noise_comps and cs not in comps:
                comps.append(cs)

    kw = raw_ent.get("keyword")
    if isinstance(kw, str):
        kw = kw.strip()
        kw = re.sub(r"\bddr\s*([345])\b", r"DDR\1", kw, flags=re.IGNORECASE)
        if not kw or kw.lower() in ("null", "none") or len(kw.split()) >= 5:
            kw = None
    else:
        kw = None

    budget_vnd = raw_ent.get("budget_vnd")
    try:
        budget_vnd = int(budget_vnd) if budget_vnd is not None else None
        if budget_vnd is not None and (budget_vnd < 100_000 or budget_vnd > 500_000_000):
            budget_vnd = None
    except (ValueError, TypeError):
        budget_vnd = None

    try:
        confidence = float(parsed.get("confidence", 0.85))
    except (ValueError, TypeError):
        confidence = 0.85

    return {
        "intent": intent,
        "rewritten_query": rewritten,
        "confidence": confidence,
        "extracted_entities": {
            "category": cat,
            "components": comps,
            "keyword": kw,
            "budget": budget_vnd,
        },
    }


def _call_groq_router_json(user_prompt: str, timeout_seconds: float = 6.0) -> Optional[str]:
    """Gọi trực tiếp Groq OpenAI-compatible Chat Completions (nhanh ~250ms, JSON mode ổn định)."""
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key:
        return None

    import httpx

    configured_model = (os.getenv("GROQ_MODEL_NAME") or "openai/gpt-oss-120b").strip()
    models_to_try = [configured_model]
    if "120b" in configured_model and "openai/gpt-oss-20b" not in models_to_try:
        models_to_try.append("openai/gpt-oss-20b")

    for model_id in models_to_try:
        try:
            resp = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {groq_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model_id,
                    "messages": [
                        {"role": "system", "content": _ROUTER_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.0,
                    "max_tokens": 750,
                    "response_format": {"type": "json_object"},
                },
                timeout=timeout_seconds,
            )
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices") or []
                if choices:
                    content = choices[0].get("message", {}).get("content", "")
                    if content:
                        return content
        except Exception as e:
            print(f"[SemanticRouter] Groq {model_id} warning: {e}")
            continue
    return None


def route_and_rewrite_with_llm(
    query: str,
    conversation_context: str = "",
    recent_components: Optional[List[str]] = None,
    build_context: Optional[Dict[str, Any]] = None,
    llm_callable: Optional[Any] = None,
) -> Optional[Dict[str, Any]]:
    """
    Thực hiện Contextual Query Rewriting + Semantic Intent Classification + Entity Extraction.
    Hỗ trợ truyền `llm_callable` giả lập trong Unit Test.
    Trả về None nếu không có LLM khả dụng (để Router fallback sang rule-based an toàn).
    """
    if not query or not query.strip():
        return None

    ctx_parts: List[str] = []
    if conversation_context:
        ctx_parts.append(f"[LỊCH SỬ HỘI THOẠI GẦN NHẤT]:\n{conversation_context[-1800:]}")
    if recent_components:
        ctx_parts.append(f"[LINH KIỆN VỪA NHẮC TỚI]: {', '.join(str(c) for c in recent_components[:6])}")
    if build_context:
        slot_summary = [
            f"{k}: {v}"
            for k, v in build_context.items()
            if k in ("CPU", "GPU", "Mainboard", "RAM", "PSU", "Storage", "Case", "Cooler") and v
        ]
        if slot_summary:
            ctx_parts.append(f"[CẤU HÌNH PC ĐANG BÀN]: {' | '.join(slot_summary)}")

    ctx_str = "\n".join(ctx_parts) if ctx_parts else "(Chưa có lịch sử hội thoại trước đó)"
    user_prompt = f"{ctx_str}\n\n[CÂU HỎI MỚI CỦA KHÁCH HÀNG]: \"{query.strip()}\"\n\nHãy trả về JSON chuẩn:"

    raw_response: Optional[str] = None
    if llm_callable is not None:
        raw_response = llm_callable(user_prompt)
    else:
        raw_response = _call_groq_router_json(user_prompt)

    if not raw_response:
        return None

    parsed = _extract_json_object(raw_response)
    if not parsed:
        return None

    return _sanitize_router_result(parsed, original_query=query.strip())
