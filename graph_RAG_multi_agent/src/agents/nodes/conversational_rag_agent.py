"""
conversational_rag_agent.py
===========================
Conversational Tool-Use RAG Agent (Pha 1):
Gom các yêu cầu tra cứu kho Neo4j (đếm số lượng, tìm theo mã SKU, tìm theo tên/hãng/mới nhất/rẻ-đắt nhất),
hỏi chính sách cửa hàng AI Build, giải thích tiếng lóng/hỏi đùa, hỏi hàng miễn phí và Q&A phần cứng
vào 1 luồng Tool-Use thống nhất, tự nhiên và chống ảo giác 100%.

4 công cụ dữ liệu thật (Ground Truth):
  1. count_catalog(category, keyword)          -> Cypher COUNT() + 5 mẫu tiêu biểu từ Neo4j
  2. search_catalog(category, keyword, sort_by, max_price, limit) -> Danh sách sản phẩm thật từ Neo4j
  3. lookup_sku(sku)                           -> Tìm đích danh sản phẩm theo mã SKU / ID trong Neo4j
  4. search_store_policy(query)                -> Hybrid RAG từ KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional

from src.agents.nodes.state import PCBuildState
from src.database.cypher_queries import (
    count_and_sample_catalog,
    get_component_by_sku,
    search_components_catalog,
)
from src.services.store_knowledge import retrieve_store_policy_chunks


_TOOL_PLANNER_PROMPT = """Bạn là bộ lập kế hoạch gọi công cụ (Tool Planner) cho trợ lý AI Build.
Nhiệm vụ: Đọc câu hỏi của khách hàng và chọn 0 đến 3 công cụ cần gọi (trả về JSON duy nhất, không giải thích).

DANH SÁCH CÔNG CỤ:
1. "count_catalog": Dùng khi khách hỏi SỐ LƯỢNG mặt hàng/sản phẩm (VD: "dòng i5 có mấy mặt hàng", "có bao nhiêu card RTX").
   Args: {"category": "CPU|GPU|Mainboard|RAM|PSU|Cooler|Case|Storage|Laptop|null", "keyword": "từ khóa ngắn như i5, rtx, asus, ddr5 hoặc null"}
2. "search_catalog": Dùng khi khách hỏi sản phẩm mới nhất/rẻ nhất/đắt nhất/liệt kê/tìm theo tên, hãng HOẶC tìm theo nhu cầu cảm tính (VD: "bàn phím gõ êm", "chuột nhẹ cho nữ", "laptop pin trâu mỏng nhẹ", "tản nhiệt chạy êm buổi tối", "màn hình chuẩn màu").
   Args: {"category": "CPU|GPU|Mainboard|RAM|PSU|Cooler|Case|Storage|Monitor|Mouse|Keyboard|Audio|Laptop|Desktop|null", "keyword": "CHỈ điền tên hãng, mã model hoặc chuẩn kỹ thuật cứng (VD: nvidia, asus, rtx 4060, ddr5, oled, air, liquid) hoặc null", "sort_by": "diverse|latest|price_asc|price_desc|score", "max_price": 0, "limit": 10}
   QUY TẮC TÁCH BỘ LỌC CỨNG vs CẢM TÍNH:
   - TUYỆT ĐỐI KHÔNG đưa tính từ cảm tính/mô tả ngữ cảnh (như "êm", "yên tĩnh", "buổi tối", "nhẹ", "đẹp", "pin trâu", "bền", "cho nữ", "văn phòng", "chơi game mượt") vào trường "keyword" vì tên sản phẩm trong kho không chứa các từ này.
   - Khi khách tìm theo cảm tính/nhu cầu mô tả -> đặt "keyword": null (hoặc chỉ giữ từ kỹ thuật cứng như "air"/"liquid"/"oled"), đặt "sort_by": "diverse", "limit": 12 để lấy tập mẫu đa dạng nhiều phân khúc rồi chọn lọc theo đúng nhu cầu khách.
   - Dùng sort_by="latest" khi hỏi "mới nhất / đời mới nhất"; "price_desc" khi hỏi "đắt nhất / cao cấp nhất"; "price_asc" khi hỏi "rẻ nhất".
3. "lookup_sku": Dùng khi khách hỏi theo mã sản phẩm / SKU (VD: "#P00105", "260801015", "CPU-INTEL-12400F").
   Args: {"sku": "mã sku"}
4. "search_store_policy": Dùng khi khách hỏi thông tin/chính sách cửa hàng AI Build (địa chỉ, chi nhánh, bãi đậu xe, giờ mở cửa, bảo hành, đổi trả, trả góp, thanh toán, giao hàng, tích điểm, voucher, liên hệ).
   Args: {"query": "câu hỏi chính sách"}

QUY TẮC:
- Nếu khách hỏi gộp 2 ý (VD: "có mấy con RTX 4060 và bảo hành bao lâu?"), HÃY GỌI CẢ 2 CÔNG CỤ.
- Nếu khách đính chính hoặc mở rộng phạm vi từ lượt trước sang toàn bộ cửa hàng (VD: lượt trước hỏi "mắc nhất của nhóm", lượt này nói "không ý tôi là toàn bộ sản phẩm luôn" / "cả shop") -> đặt "category": null, "keyword": null, "max_price": 0 và giữ nguyên "sort_by" phù hợp với lượt trước (VD: "price_desc" nếu đang hỏi mắc nhất, "price_asc" nếu hỏi rẻ nhất).
- Khi khách hỏi "đắt nhất / mắc nhất / rẻ nhất / mới nhất" mà KHÔNG nêu giới hạn giá trong câu hiện tại -> đặt "max_price": 0 (KHÔNG kế thừa ngân sách từ lượt cũ).
- Nếu khách chỉ chào hỏi, hỏi đùa, hỏi định nghĩa tiếng lóng ("10 triệu và 10 củ khác gì nhau"), hoặc hỏi khái niệm phần cứng chung không cần kho hàng -> trả về {"tool_calls": []}.
- Trả về đúng JSON hợp lệ: {"tool_calls": [{"name": "...", "args": {...}}]}"""


_GROQ_HTTP_CLIENT: Optional[Any] = None


def get_shared_groq_http_client():
    """Shared Keep-Alive httpx.Client để tái sử dụng kết nối TCP/TLS tới api.groq.com (~tiết kiệm 0.5-1s/lượt)."""
    global _GROQ_HTTP_CLIENT
    if _GROQ_HTTP_CLIENT is None:
        import httpx
        _GROQ_HTTP_CLIENT = httpx.Client(
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
            timeout=httpx.Timeout(12.0, connect=3.0),
        )
    return _GROQ_HTTP_CLIENT


def _call_groq_fast_text(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 900,
    temperature: float = 0.45,
    json_mode: bool = False,
    timeout_seconds: float = 10.0,
) -> Optional[str]:
    """Gọi trực tiếp Groq API bằng Keep-Alive httpx (0ms import crewai, hỗ trợ reasoning_effort='low')."""
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key:
        return None

    client = get_shared_groq_http_client()
    fast_model = (os.getenv("GROQ_FAST_MODEL") or "openai/gpt-oss-20b").strip()
    fallback_model = (os.getenv("GROQ_MODEL_NAME") or "openai/gpt-oss-120b").strip()
    models = [fast_model]
    for extra_m in (fallback_model, "llama-3.3-70b-versatile", "llama-3.1-8b-instant"):
        if extra_m and extra_m not in models:
            models.append(extra_m)

    for model_id in models:
        for attempt in range(2):
            try:
                payload: Dict[str, Any] = {
                    "model": model_id,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                if json_mode:
                    payload["response_format"] = {"type": "json_object"}
                if "gpt-oss" in model_id:
                    payload["reasoning_effort"] = "low"
                import time as _t_rag
                _t0_rag = _t_rag.perf_counter()
                resp = client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {groq_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=timeout_seconds,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    try:
                        from src.services.llm_telemetry import record_groq_usage
                        record_groq_usage(
                            stage="fast_synthesizer",
                            model=model_id,
                            usage=data.get("usage"),
                            temperature=temperature,
                            max_tokens=max_tokens,
                            reasoning_effort=payload.get("reasoning_effort"),
                            wall_ms=(_t_rag.perf_counter() - _t0_rag) * 1000.0,
                        )
                    except Exception:
                        pass
                    choices = data.get("choices") or []
                    if choices:
                        content = (choices[0].get("message") or {}).get("content", "")
                        if content:
                            return content
                if resp.status_code in (429, 500, 502, 503, 504) and attempt == 0:
                    _t_rag.sleep(0.6)
                    continue
                break
            except Exception as e:
                print(f"[ConversationalRAG] Groq {model_id} warning (attempt {attempt + 1}): {e}")
                if attempt == 0:
                    import time as _t_rag_err
                    _t_rag_err.sleep(0.5)
                    continue
                break
    return None


class _DirectFastGroqLLM:
    """Adapter tương thích `.call(messages)` dùng Keep-Alive httpx trực tiếp — tránh import nặng crewai ở Fast Lane."""
    def __init__(self, max_tokens: int = 950, temperature: float = 0.45):
        self.max_tokens = max_tokens
        self.temperature = temperature

    def call(self, messages: Any, **kwargs) -> str:
        sys_parts: List[str] = []
        user_parts: List[str] = []
        if isinstance(messages, list):
            for m in messages:
                role = (m.get("role") or "user").lower()
                content = str(m.get("content") or "")
                if role == "system":
                    sys_parts.append(content)
                else:
                    user_parts.append(content)
        else:
            user_parts.append(str(messages or ""))
        res = _call_groq_fast_text(
            "\n\n".join(sys_parts) or "Bạn là trợ lý AI phần cứng PC của AI Build.",
            "\n\n".join(user_parts),
            max_tokens=int(kwargs.get("max_tokens") or self.max_tokens),
            temperature=float(kwargs.get("temperature") if kwargs.get("temperature") is not None else self.temperature),
            json_mode=False,
            timeout_seconds=10.0,
        )
        return res or ""


_CACHED_DIRECT_FAST_LLM: Optional[Any] = None


def get_direct_fast_llm() -> Optional[Any]:
    """Trả về LLM siêu tốc dùng Keep-Alive httpx cho toàn bộ Fast Lane (không kéo import crewai)."""
    global _CACHED_DIRECT_FAST_LLM
    if os.getenv("GROQ_API_KEY", "").strip():
        if _CACHED_DIRECT_FAST_LLM is None:
            _CACHED_DIRECT_FAST_LLM = _DirectFastGroqLLM()
        return _CACHED_DIRECT_FAST_LLM
    from src.agents.definition import get_fast_llm
    return get_fast_llm()


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


def _heuristic_tool_plan(
    query: str,
    extracted_entities: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Kế hoạch gọi tool dự phòng/bổ trợ chắc chắn (deterministic), tận dụng luôn entities từ SemanticRouter để bỏ qua LLM Tool Planner."""
    q = (query or "").strip()
    q_low = q.lower()
    calls: List[Dict[str, Any]] = []
    ent = extracted_entities if isinstance(extracted_entities, dict) else {}

    # 1. Tìm theo mã SKU (hỗ trợ cả dạng có tiền tố 'mã'/'sku' và mã có >= 2 dấu gạch nối như '3D-HDD-WD-GREEN-1TB')
    m_sku = re.search(
        r"(?:#(p\d{3,})|(?:mã\s*(?:sản\s*phẩm|sku)?|sku)\s*[:#]?\s*([a-z0-9\-_]{3,})|\b([a-z0-9]{2,}(?:-[a-z0-9]{2,}){2,})\b)",
        q_low,
    )
    has_direct_sku = False
    if m_sku:
        sku_tok = (m_sku.group(1) or m_sku.group(2) or m_sku.group(3) or "").strip()
        if sku_tok and sku_tok not in ("nào", "gì", "bao", "nhiêu", "mấy"):
            calls.append({"name": "lookup_sku", "args": {"sku": sku_tok}})
            has_direct_sku = True

    # Suy luận category & keyword ngắn (ưu tiên kết quả SemanticRouter đã trích xuất sẵn)
    cat = ent.get("category") or None
    if not cat:
        if any(k in q_low for k in ["cpu", "vi xử lý", "i3", "i5", "i7", "i9", "ryzen"]):
            cat = "CPU"
        elif any(k in q_low for k in ["gpu", "vga", "card", "rtx", "gtx", "radeon", "nvidia"]):
            cat = "GPU"
        elif any(k in q_low for k in ["mainboard", "bo mạch"]):
            cat = "Mainboard"
        elif "ram" in q_low:
            cat = "RAM"
        elif any(k in q_low for k in ["ssd", "ổ cứng", "nvme", "hdd"]):
            cat = "Storage"
        elif any(k in q_low for k in ["psu", "nguồn"]):
            cat = "PSU"
        elif any(k in q_low for k in ["cooler", "tản nhiệt", "aio"]):
            cat = "Cooler"
        elif any(k in q_low for k in ["case", "vỏ máy", "thùng máy"]):
            cat = "Case"
        elif any(k in q_low for k in ["màn hình", "monitor"]):
            cat = "Monitor"
        elif any(k in q_low for k in ["chuột", "mouse"]):
            cat = "Mouse"
        elif any(k in q_low for k in ["bàn phím", "keyboard", "phím cơ"]):
            cat = "Keyboard"
        elif any(k in q_low for k in ["tai nghe", "loa", "headphone", "audio"]):
            cat = "Audio"
        elif "laptop" in q_low:
            cat = "Laptop"
        elif any(k in q_low for k in ["pc lắp sẵn", "pc đồng bộ", "máy tính để bàn"]):
            cat = "Desktop"

    ent_comps = [str(c).strip() for c in (ent.get("components") or []) if str(c).strip()]
    kw = (ent_comps[0] if ent_comps else None) or ent.get("keyword") or None
    if not kw:
        m_kw = re.search(
            r"\b(i[3579](?:[\-\s]\d{4,5}[a-z]*)?|ryzen\s*[3579](?:\s*\d{4}[a-z0-9]*)?|rtx(?:\s*\d{4}(?:\s*(?:ti|super))?)?|gtx(?:\s*\d{3,4})?|rx\s*\d{3,4}(?:\s*xt[x]?)?|ddr[45]|nvme|nvidia|amd|intel|asus|msi|gigabyte|asrock|corsair|kingston|samsung|deepcool|nzxt|logitech|razer|dell|lg|acer|lenovo|hp|wd)\b",
            q_low,
        )
        kw = m_kw.group(1).strip() if m_kw else None

    # 2. Hỏi đếm số lượng (chỉ chạy khi KHÔNG phải hỏi tồn kho của 1 mã SKU cụ thể)
    if not has_direct_sku and any(p in q_low for p in ["mấy mặt hàng", "bao nhiêu mặt hàng", "có mấy sản phẩm", "có bao nhiêu sản phẩm", "có mấy mã", "có bao nhiêu mã", "có bao nhiêu card", "có bao nhiêu gpu", "có bao nhiêu cpu", "có mấy con", "có bao nhiêu con", "số lượng"]):
        calls.append({"name": "count_catalog", "args": {"category": cat, "keyword": kw}})

    # 3. Hỏi sản phẩm mới nhất / đắt nhất / rẻ nhất / liệt kê / kiểm tra tồn kho
    elif not has_direct_sku and any(p in q_low for p in ["mới nhất", "đời mới nhất", "thế hệ mới nhất", "ra mắt mới nhất"]):
        calls.append({"name": "search_catalog", "args": {"category": cat, "keyword": kw, "sort_by": "latest", "limit": 5}})
    elif not has_direct_sku and any(p in q_low for p in ["đắt nhất", "mắc nhất", "cao cấp nhất", "xịn nhất"]):
        calls.append({"name": "search_catalog", "args": {"category": cat, "keyword": kw, "sort_by": "price_desc", "limit": 5}})
    elif not has_direct_sku and any(p in q_low for p in ["rẻ nhất", "giá rẻ nhất", "thấp nhất"]):
        calls.append({"name": "search_catalog", "args": {"category": cat, "keyword": kw, "sort_by": "price_asc", "limit": 5}})
    elif not calls and (cat or kw) and (
        bool(ent_comps)
        or any(p in q_low for p in [
            "có bán", "có những", "danh sách", "giá bao nhiêu", "giá ", "thông số",
            "tìm ", "xem ", "mẫu nào", "còn hàng", "còn bao nhiêu", "còn mấy", "tồn kho", "sản phẩm"
        ])
    ):
        calls.append({"name": "search_catalog", "args": {"category": cat, "keyword": kw, "sort_by": "score", "limit": 5}})

    # 4. Hỏi chính sách cửa hàng (có thể chạy SONG SONG cùng tool kho hàng nếu câu hỏi gộp 2 ý!)
    policy_cues = [
        "bảo hành", "1 đổi 1", "đổi trả", "trả góp", "giờ mở cửa", "đóng cửa", "mấy giờ",
        "địa chỉ", "showroom", "chi nhánh", "đậu xe", "gửi xe", "thanh toán", "vietqr", "sepay",
        "giao hàng", "freeship", "vận chuyển", "đồng kiểm", "hoàn tiền", "chính sách",
        "tích điểm", "điểm thưởng", "voucher", "mã giảm giá", "vòng quay", "mượn máy",
        "vệ sinh máy", "tra keo", "hotline", "tổng đài", "liên hệ", "website", "tên shop", "tết",
    ]
    if any(p in q_low for p in policy_cues):
        calls.append({"name": "search_store_policy", "args": {"query": q}})

    return calls


def _execute_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """Thực thi 1 tool trên dữ liệu thật (Neo4j / Store Policy RAG) và trả về kết quả có cấu trúc."""
    if name == "lookup_sku":
        sku = str(args.get("sku") or "").strip()
        comp = get_component_by_sku(sku)
        if comp:
            return {"tool": "lookup_sku", "found": True, "products": [comp], "summary": _format_products_block([comp])}
        # Fallback: nhiều mã model (VD: AL14-45P-R7Z3, B760M-K) nằm trong tên sản phẩm chứ không phải trường sku
        by_name = search_components_catalog(keyword=sku, max_price=None, sort_by="price_asc", limit=3) if sku else []
        if by_name:
            return {"tool": "lookup_sku", "found": True, "products": by_name, "summary": _format_products_block(by_name)}
        return {"tool": "lookup_sku", "found": False, "products": [], "summary": f"Không tìm thấy sản phẩm nào có mã '{sku}' trong kho AI Build."}

    if name == "count_catalog":
        cat = args.get("category") or None
        kw = args.get("keyword") or None
        stats = count_and_sample_catalog(category=cat, keyword=kw, sample_limit=5)
        total = stats["total"]
        samples = stats["samples"]
        scope = f"{cat or 'tất cả danh mục'}" + (f" (lọc: {kw})" if kw else "")
        summary = f"Tổng số lượng thực tế trong kho AI Build cho [{scope}]: {total} sản phẩm."
        if samples:
            summary += "\n5 mã tiêu biểu hiện có:\n" + _format_products_block(samples)
        return {"tool": "count_catalog", "total": total, "products": samples, "summary": summary}

    if name == "search_catalog":
        cat = args.get("category") or None
        kw = args.get("keyword") or None
        sort_by = args.get("sort_by") or "diverse"
        max_price = int(args.get("max_price") or 0) or None
        max_cap = 12 if (sort_by == "diverse" or not kw) else 8
        limit = min(int(args.get("limit") or (12 if not kw else 6)), max_cap)
        # Khi duyệt gợi ý theo ngân sách (VD: laptop tầm 13 triệu) mà không có keyword -> ưu tiên mẫu sát ngân sách nhất (price_desc) thay vì lôi đồ giá siêu rẻ lên đầu
        effective_sort = sort_by
        if max_price and max_price >= 1_000_000 and not kw and sort_by == "price_asc":
            effective_sort = "price_desc"
        comps = search_components_catalog(category=cat, keyword=kw, max_price=max_price, sort_by=effective_sort, limit=limit)
        if comps:
            return {"tool": "search_catalog", "found": True, "products": comps, "summary": _format_products_block(comps)}
        # Nếu tìm đích danh 1 sản phẩm (có keyword) kèm max_price mà không khớp giá -> tra lại không giới hạn max_price để báo đúng giá niêm yết thật, KHÔNG bịa 'không còn trong kho'
        if kw and max_price:
            comps_no_cap = search_components_catalog(category=cat, keyword=kw, max_price=None, sort_by="price_asc", limit=limit)
            if comps_no_cap:
                return {
                    "tool": "search_catalog",
                    "found": True,
                    "products": comps_no_cap,
                    "summary": (
                        f"Sản phẩm khớp '{kw}' hiện ĐANG CÓ trong kho AI Build (giá niêm yết cao hơn mức {max_price:,} VNĐ khách hỏi, cửa hàng bán đúng giá niêm yết):\n"
                        + _format_products_block(comps_no_cap)
                    ),
                }
        # Nếu duyệt theo ngân sách (VD: laptop <= 13 triệu) mà không có mẫu nào dưới ngưỡng -> gợi ý 3 mẫu gần nhất phía trên ngưỡng
        if max_price and not kw:
            comps_near = search_components_catalog(category=cat, keyword=None, max_price=None, sort_by="price_asc", limit=3)
            if comps_near:
                return {
                    "tool": "search_catalog",
                    "found": True,
                    "products": comps_near,
                    "summary": (
                        f"Hiện tại trong kho AI Build chưa có mẫu {cat or 'sản phẩm'} nào dưới {max_price:,} VNĐ. "
                        f"Các mẫu {cat or 'sản phẩm'} chính hãng có mức giá gần nhất hiện có:\n"
                        + _format_products_block(comps_near)
                    ),
                }
        # Nếu tìm theo category + keyword mà không khớp (thường do từ khóa mang tính cảm tính/mô tả như 'êm', 'nhẹ', 'pin trâu', 'cho nữ'...),
        # tự động lấy mẫu đa dạng (stratified diverse) trong cùng category để LLM dùng tri thức phần cứng chọn lọc đúng hàng đang có.
        if cat and kw:
            comps_cat = search_components_catalog(category=cat, keyword=None, max_price=max_price, sort_by="diverse", limit=12)
            if comps_cat:
                return {
                    "tool": "search_catalog",
                    "found": True,
                    "products": comps_cat,
                    "summary": (
                        f"Tập mẫu {cat} đa dạng phân khúc hiện có trong kho AI Build (hãy chọn 2–4 mẫu phù hợp nhất với tiêu chí '{kw}' của khách và giải thích rõ lý do):\n"
                        + _format_products_block(comps_cat)
                    ),
                }
        return {"tool": "search_catalog", "found": False, "products": [], "summary": f"Hiện tại trong kho AI Build không có sản phẩm nào khớp [{cat or ''} {kw or ''}]."}

    if name == "search_store_policy":
        q = str(args.get("query") or "")
        chunks = retrieve_store_policy_chunks(q, top_k=3)
        if chunks:
            text = "\n\n".join(f"[{c['title']}]\n{c['content']}" for c in chunks)
            return {"tool": "search_store_policy", "found": True, "products": [], "summary": text}
        return {"tool": "search_store_policy", "found": False, "products": [], "summary": "Chưa có tài liệu chính sách chi tiết cho nội dung này; vui lòng liên hệ Hotline 1900 1234 hoặc support@aibuild.ap.vn."}

    return {"tool": name, "found": False, "products": [], "summary": ""}


def _verify_and_ground_rag_answer(
    answer: str,
    collected_products: List[Dict[str, Any]],
    user_query: str = "",
) -> str:
    """
    Chốt chặn chống ảo giác (Deterministic Post-Generation Grounding Validator):
    - Kiểm tra mọi link sản phẩm [Tên](/products...) và mọi giá tiền trong câu trả lời LLM.
    - Nếu LLM tự bịa sản phẩm không có trong `collected_products` HOẶC bịa sai giá niêm yết
      (VD: ESET 160,000đ bị LLM viết thành 1,200,000đ) -> tự động thay bằng danh sách tiền định 100% thật.
    - Nếu `collected_products` rỗng mà LLM vẫn tự vẽ bảng sản phẩm/link `/products` -> chặn ngay.
    """
    if not answer:
        return answer

    # 1. Gỡ backtick vô tình bọc quanh Markdown hyperlink
    cleaned = re.sub(r"`(\[[^\]]+\]\(/products[^)]*\))`", r"\1", answer)

    # 2. Thu thập tập tên sản phẩm & giá thật hợp lệ từ collected_products
    valid_names = [str(p.get("name") or "").strip().lower() for p in (collected_products or []) if p.get("name")]
    valid_prices = {
        int(round(float(p.get("price_vnd") or p.get("price") or 0)))
        for p in (collected_products or [])
        if (p.get("price_vnd") or p.get("price"))
    }
    # Cho phép các con số giá mà chính khách hàng vừa nhắc trong câu hỏi (VD: "giảm xuống 13 triệu")
    q_nums = set()
    for m_q in re.finditer(r"\b(\d+(?:[.,]\d+)?)\s*(?:triệu|trieu|tr|củ)\b", (user_query or "").lower()):
        try:
            q_nums.add(int(round(float(m_q.group(1).replace(",", ".")) * 1_000_000)))
        except Exception:
            pass
    for m_q2 in re.finditer(r"\b(\d{1,3}(?:[.,\s]\d{3})+)\b", user_query or ""):
        try:
            q_nums.add(int(re.sub(r"[^\d]", "", m_q2.group(1))))
        except Exception:
            pass
    allowed_prices = valid_prices | q_nums

    hallucinated = False

    # Kiểm tra mọi hyperlink /products mà LLM viết ra
    linked_names = re.findall(r"\[([^\]]+)\]\(/products[^)]*\)", cleaned)
    if linked_names:
        if not collected_products:
            hallucinated = True
        else:
            for ln in linked_names:
                ln_low = ln.strip().lower()
                if not any(ln_low in vn or vn in ln_low for vn in valid_names):
                    hallucinated = True
                    break

    # Kiểm tra mọi mức giá >= 10,000đ xuất hiện trong bảng hoặc câu trả lời khi có sản phẩm
    if not hallucinated and collected_products:
        price_matches = re.findall(r"\b(\d{1,3}(?:[., ]\d{3})+)\b", cleaned)
        for pm in price_matches:
            digits = re.sub(r"[^\d]", "", pm)
            if not digits:
                continue
            val = int(digits)
            # Bỏ qua số hotline 1900 1234 hoặc mã SKU toàn số (>= 8 chữ số như 260808025)
            if val < 10_000 or val >= 1_000_000_000 or len(digits) >= 9:
                continue
            if digits.startswith("1900") or digits.startswith("260"):
                continue
            if allowed_prices and val not in allowed_prices:
                # Cho phép sai số làm tròn nhỏ (<= 1000đ)
                if not any(abs(val - ap) <= 1000 for ap in allowed_prices):
                    hallucinated = True
                    break

    if not hallucinated:
        return cleaned

    print(f"[ConversationalRAG] 🛡️ Grounding Validator detected hallucinated product/price -> rebuilding deterministically.")
    if collected_products:
        real_block = _format_products_block(collected_products[:6])
        q_low = (user_query or "").lower()
        is_bargain = any(k in q_low for k in ("rẻ hơn", "giảm giá", "giảm xuống", "bớt", "fix giá", "mặc cả", "trả giá"))
        if is_bargain:
            return (
                "Chào bạn! Hiện tại **AI Build** bán đúng giá niêm yết công khai nên không thể giảm giá trực tiếp từng món ạ. "
                "Bạn có thể săn thêm mã ưu đãi tại **Vòng quay Voucher** trên trang chủ hoặc tham khảo các sản phẩm giá tốt thực tế đang có sẵn trong kho:\n\n"
                f"{real_block}\n\n"
                "Bạn muốn mình tư vấn kỹ hơn mẫu nào hoặc lọc theo tầm ngân sách cụ thể không?"
            )
        return (
            "Chào bạn! Mình gửi bạn thông tin sản phẩm chính xác hiện có trong kho **AI Build**:\n\n"
            f"{real_block}\n\n"
            "Bạn muốn xem chi tiết mẫu nào hoặc cần mình lọc thêm theo nhu cầu và tầm giá không?"
        )

    # Nếu không có sản phẩm nào từ tool mà LLM tự bịa bảng/link -> trả lời CSKH sạch sẽ không bịa
    q_low = (user_query or "").lower()
    if any(k in q_low for k in ("rẻ hơn", "giảm giá", "giảm xuống", "bớt", "fix giá", "mặc cả", "trả giá")):
        return (
            "Chào bạn! Hiện tại **AI Build** bán đúng giá niêm yết công khai nên chưa hỗ trợ giảm giá trực tiếp ạ. "
            "Tuy nhiên, bạn có thể thử **Vòng quay Voucher** ngay trên website `https://aibuild.ap.vn` để nhận mã giảm giá, "
            "hoặc nhắn mình tầm ngân sách mong muốn để mình tìm các mẫu phù hợp nhất trong kho nhé!"
        )
    # Xóa các dòng bảng Markdown và link sản phẩm bịa nếu có
    safe_lines = [
        ln for ln in cleaned.splitlines()
        if not ln.strip().startswith("|") and "](/products" not in ln
    ]
    return "\n".join(safe_lines).strip() or (
        "Chào bạn! Bạn có thể cho mình biết rõ hơn tên sản phẩm hoặc tầm ngân sách bạn đang quan tâm để mình tra cứu chính xác từ kho AI Build nhé!"
    )


def _format_products_block(products: List[Dict[str, Any]]) -> str:
    from src.services.live_store_client import overlay_live_store_stock
    overlay_live_store_stock(products)
    lines = []
    for idx, p in enumerate(products, 1):
        name = p.get("name", "Sản phẩm")
        price = int(p.get("price_vnd") or p.get("price") or 0)
        p_str = f"{price:,} VNĐ" if price > 0 else "Liên hệ"
        sku = p.get("sku") or ""
        cat = p.get("category") or ""
        stock_val = p.get("stock")
        if stock_val is not None:
            stock_s = f" | Tồn kho: Còn {int(stock_val)} sản phẩm" if int(stock_val) > 0 else " | Tồn kho: Hết hàng"
        else:
            stock_s = ""
        meta = f" | SKU: `{sku}`" if sku else ""
        cat_s = f" [{cat}]" if cat else ""
        url = p.get("product_url") or (f"/products?q={sku}" if sku else "")
        linked_name = f"[{name}]({url})" if url else f"**{name}**"
        lines.append(f"{idx}. {linked_name}{cat_s}{meta}{stock_s} — **{p_str}**")
    return "\n".join(lines)


def node_conversational_rag_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Conversational Tool-Use RAG Agent:
    1. Chặn tức thì câu hỏi xin hàng miễn phí (0đ) với câu trả lời trung thực + dịch vụ miễn phí khi mua máy.
    2. Lập kế hoạch & gọi 0..3 công cụ Neo4j / Store Policy RAG song song.
    3. Tổng hợp câu trả lời tự nhiên theo nhịp CSKH 3 phần (Trực diện -> Dữ liệu thật khóa cứng -> Câu chốt gợi mở).
    """
    query = state.get("user_query", "").strip()
    q_low = query.lower()
    session_id = state.get("session_id", "default_user")

    # 0. Chốt chặn câu hỏi xin hàng miễn phí (0đ)
    if any(p in q_low for p in ["miễn phí không", "cần miễn phí", "có cái nào miễn phí", "linh kiện miễn phí", "sản phẩm miễn phí", "giá 0 đồng", "0đ không"]):
        reply = (
            "Dạ chào bạn! Hiện tại **AI Build** không kinh doanh linh kiện phần cứng miễn phí (0 ₫) vì toàn bộ sản phẩm đều là hàng mới chính hãng có bảo hành đầy đủ.\n\n"
            "Tuy nhiên, khi mua linh kiện hoặc build PC tại **AI Build**, bạn sẽ được hưởng trọn gói các **dịch vụ MIỄN PHÍ đi kèm**:\n"
            "- **Miễn phí công lắp ráp PC**, đi dây gọn gàng và tối ưu luồng gió.\n"
            "- **Miễn phí cài đặt Windows, Driver cơ bản** và Stress Test ổn định trước khi giao.\n"
            "- **Miễn phí vệ sinh máy & tra keo tản nhiệt định kỳ trọn đời** tại showroom.\n"
            "- **Miễn phí giao hàng & lắp đặt tận nhà** nội thành cho dàn PC nguyên bộ.\n\n"
            "Bạn đang muốn tìm linh kiện hoặc bộ PC tầm ngân sách tiết kiệm khoảng bao nhiêu để mình gợi ý phương án tốt nhất giúp bạn?"
        )
        return {
            "final_output": reply,
            "execution_route": "conversational_rag_free_guard",
        }

    from src.agents.memory import agent_memory

    conv_context = agent_memory.get_conversation_context_str(session_id=session_id, limit=4)
    extracted_entities = (state.get("metadata") or {}).get("extracted_entities") or {}

    # 1. Xác định danh sách công cụ cần gọi:
    # Khi khách đang đính chính / nối tiếp ngữ cảnh đa lượt (có conv_context và câu ngắn/mở rộng phạm vi như 'không ý tôi là...', 'toàn bộ sản phẩm'),
    # ưu tiên gọi LLM Tool Planner kèm lịch sử hội thoại để hiểu đúng ý định xuyên lượt thay vì để heuristic bị dính category cũ.
    is_contextual_followup = bool(conv_context) and (
        any(p in q_low for p in [
            "ý tôi là", "ý mình là", "không ý", "không phải", "toàn bộ", "tất cả sản phẩm",
            "cả cửa hàng", "cả shop", "toàn cửa hàng", "toàn shop", "mọi sản phẩm",
        ])
        or len(query.split()) <= 7
    )
    planned_calls: List[Dict[str, Any]] = []
    if not is_contextual_followup:
        planned_calls = _heuristic_tool_plan(query, extracted_entities=extracted_entities)
    if not planned_calls:
        try:
            plan_user_prompt = f"Ngữ cảnh gần đây:\n{conv_context or '(Không có)'}\n\nCâu hỏi của khách: {query}"
            plan_resp = _call_groq_fast_text(
                _TOOL_PLANNER_PROMPT,
                plan_user_prompt,
                max_tokens=300,
                temperature=0.0,
                json_mode=True,
                timeout_seconds=6.0,
            )
            if not plan_resp:
                from src.agents.definition import get_fast_llm
                llm = get_fast_llm()
                if llm:
                    plan_resp = llm.call([
                        {"role": "system", "content": _TOOL_PLANNER_PROMPT},
                        {"role": "user", "content": plan_user_prompt},
                    ])
            parsed = _extract_json_object(plan_resp or "")
            if parsed and isinstance(parsed.get("tool_calls"), list):
                planned_calls = [
                    tc for tc in parsed["tool_calls"][:3]
                    if isinstance(tc, dict) and tc.get("name") in ("count_catalog", "search_catalog", "lookup_sku", "search_store_policy")
                ]
        except Exception as e:
            print(f"[ConversationalRAG] Planner fallback: {e}")
    if not planned_calls and is_contextual_followup:
        planned_calls = _heuristic_tool_plan(query, extracted_entities=extracted_entities)

    # 2. Thực thi các công cụ dữ liệu thật
    observations: List[str] = []
    collected_products: List[Dict[str, Any]] = []
    seen_names = set()
    used_tools: List[str] = []

    # Chỉ áp state_budget làm max_price khi câu hỏi HIỆN TẠI thực sự có đề cập mức giá/ngân sách
    # và KHÔNG phải truy vấn tìm sản phẩm đắt nhất / rẻ nhất / mới nhất (tránh kế thừa nhầm max_price từ lượt cũ!).
    query_mentions_price = bool(re.search(r"\b\d+(?:[.,]\d+)?\s*(?:triệu|trieu|tr|củ|cu|k|nghìn|ngàn|vnđ|vnd|đ)\b", q_low))
    state_budget = int(state.get("budget_vnd") or 0)
    for call in planned_calls[:3]:
        t_name = call["name"]
        t_args = dict(call.get("args") or {})
        t_sort = str(t_args.get("sort_by") or "")
        if (
            t_name == "search_catalog"
            and query_mentions_price
            and state_budget > 0
            and not t_args.get("max_price")
            and t_sort not in ("price_desc", "price_asc", "latest")
        ):
            t_args["max_price"] = state_budget
        res = _execute_tool(t_name, t_args)
        used_tools.append(t_name)
        if res.get("summary"):
            observations.append(f"=== KẾT QUẢ TỪ {t_name.upper()} ===\n{res['summary']}")
        for prod in res.get("products") or []:
            pname = str(prod.get("name") or "")
            if pname and pname not in seen_names:
                seen_names.add(pname)
                collected_products.append(prod)

    tool_context = "\n\n".join(observations)

    # 3. Sinh câu trả lời CSKH tự nhiên 3 nhịp, khóa cứng dữ liệu thật từ tool
    answer = None
    try:
        sys_prompt = (
            "Bạn là Chuyên viên Tư vấn CSKH & Phần cứng của cửa hàng công nghệ **AI Build** (`https://aibuild.ap.vn`, Hotline `1900 1234`, Email `support@aibuild.ap.vn`).\n"
            "Hãy trả lời khách hàng theo **NHỊP GIAO TIẾP TỰ NHIÊN 3 PHẦN**:\n"
            "1. **Câu mở trực diện:** Trả lời thẳng vào đúng điều khách vừa hỏi với giọng thân thiện, tự nhiên như người thật (kể cả khi khách dùng tiếng lóng như '10 củ' = 10.000.000 VNĐ, 'đội xanh' = NVIDIA, 'đội đỏ' = AMD hay hỏi đùa). Không dùng tiêu đề thô cứng kiểu '### 🏆 THÔNG TIN...'.\n"
            "2. **Phần dữ liệu chuẩn xác:** Trình bày rõ ràng số lượng, danh sách sản phẩm, giá niêm yết VND, mã SKU hoặc chính sách dựa **100% VÀO DỮ LIỆU CÔNG CỤ BÊN DƯỚI**. BẮT BUỘC giữ nguyên định dạng hyperlink Markdown `[Tên sản phẩm](/products/...)` cho từng sản phẩm (TUYỆT ĐỐI KHÔNG bọc hyperlink trong dấu backtick `` `...` `` để link bấm được ngay). Khi hỏi sản phẩm mới nhất của hãng, nêu rõ 'Trong danh mục hiện có của cửa hàng AI Build...'.\n"
            "3. **Câu chốt gợi mở (1 câu):** Đặt 1 câu hỏi gợi mở tự nhiên gắn trực tiếp với ngữ cảnh vừa trả lời (VD: hỏi tầm giá/nhu cầu để lọc tiếp, hoặc hỏi khách có muốn thêm sản phẩm vào giỏ hàng không).\n\n"
            "QUY TẮC KHÓA CỨNG CHỐNG ẢO GIÁC (BẮT BUỘC):\n"
            "- TUYỆT ĐỐI KHÔNG tự bịa số lượng, giá bán, mã SKU, hoặc sản phẩm không có trong DỮ LIỆU CÔNG CỤ (ví dụ không bịa RTX 5090 hay bất kỳ mẫu bàn phím/phần mềm/laptop nào không có trong dữ liệu công cụ). MỌI giá tiền và SKU phải khớp CHÍNH XÁC TỪNG CHỮ SỐ với DỮ LIỆU CÔNG CỤ; nếu KHÔNG có mục `[DỮ LIỆU CÔNG CỤ THỰC TẾ]` thì TUYỆT ĐỐI KHÔNG được vẽ bảng sản phẩm hay liệt kê giá bán.\n"
            "- KHI KHÁCH TRẢ GIÁ / XIN GIẢM GIÁ (VD: 'bán rẻ hơn đi', 'giảm xuống 13 triệu được không?'): trả lời lịch sự rằng cửa hàng AI Build bán đúng giá niêm yết công khai (chỉ nêu giá thật từ DỮ LIỆU CÔNG CỤ nếu có), không thể tự giảm giá trực tiếp; gợi ý khách săn mã tại Vòng quay Voucher hoặc hỏi khách có muốn tìm các mẫu khác trong tầm giá khách mong muốn không.\n"
            "- TUYỆT ĐỐI KHÔNG tự bịa mã giảm giá, tên voucher hay chương trình khuyến mãi không có trong tài liệu; nếu khách hỏi voucher mà tài liệu không có mã cụ thể, trả lời trung thực hiện chưa có mã áp dụng sẵn và hướng dẫn xem Vòng quay Voucher trên `https://aibuild.ap.vn` hoặc liên hệ Hotline `1900 1234`.\n"
            "- KHÔNG tự ý xuất bảng cấu hình trọn bộ 8 linh kiện khi khách chưa yêu cầu build PC.\n"
            "- Luôn dùng tên thương hiệu **AI Build** (không nhắc TechShop hay LaptopAI).\n"
            "- ĐƯỜNG DẪN WEBSITE HỢP LỆ (CHỈ ĐƯỢC DÙNG CÁC LINK THẬT SAU, TUYỆT ĐỐI KHÔNG TỰ BỊA LINK VÀ TUYỆT ĐỐI CẤM ĐƯA BẤT KỲ LINK `/admin` NÀO):\n"
            "  + Tra cứu & hướng dẫn bảo hành: `https://aibuild.ap.vn/warranty` và `https://aibuild.ap.vn/policy/bao-hanh`\n"
            "  + Chính sách đổi trả & hoàn tiền: `https://aibuild.ap.vn/policy/doi-tra`\n"
            "  + Chính sách bảo mật: `https://aibuild.ap.vn/policy/chinh-sach-bao-mat` | Điều khoản: `https://aibuild.ap.vn/policy/dieu-khoan`\n"
            "  + Danh mục sản phẩm: `https://aibuild.ap.vn/products` | Build PC 3D: `https://aibuild.ap.vn/builder` | So sánh: `https://aibuild.ap.vn/compare`\n"
            "  + Câu hỏi thường gặp (FAQ): `https://aibuild.ap.vn/faq` | Hệ thống cửa hàng: `https://aibuild.ap.vn/stores` | Tin tức: `https://aibuild.ap.vn/news`\n"
            "  + Giỏ hàng: `https://aibuild.ap.vn/cart` | Đơn hàng của tôi: `https://aibuild.ap.vn/orders`"
        )
        user_blocks = []
        if conv_context:
            user_blocks.append(f"[NGỮ CẢNH HỘI THOẠI GẦN ĐÂY]:\n{conv_context}")
        if tool_context:
            user_blocks.append(f"[DỮ LIỆU CÔNG CỤ THỰC TẾ TỪ HỆ THỐNG AI BUILD]:\n{tool_context}")
        user_blocks.append(f"[CÂU HỎI CỦA KHÁCH HÀNG]:\n{query}")
        user_content = "\n\n".join(user_blocks)

        resp = _call_groq_fast_text(
            sys_prompt,
            user_content,
            max_tokens=950,
            temperature=0.15,
            json_mode=False,
            timeout_seconds=10.0,
        )
        if not resp:
            from src.agents.definition import get_fast_llm
            llm = get_fast_llm()
            if llm:
                resp = llm.call([
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_content},
                ])
        if resp and len(resp.strip()) > 10:
            answer = _verify_and_ground_rag_answer(resp.strip(), collected_products, user_query=query)
    except Exception as e:
        print(f"[ConversationalRAG] Synthesize fallback: {e}")

    # Fail-safe nếu LLM lỗi/timeout: trả thẳng dữ liệu thật sạch sẽ từ tool
    if not answer:
        if tool_context:
            answer = (
                f"Dạ chào bạn! Em gửi bạn thông tin chính xác từ hệ thống **AI Build**:\n\n"
                f"{tool_context}\n\n"
                f"Bạn cần mình kiểm tra thêm sản phẩm nào hoặc lọc theo mức ngân sách cụ thể không ạ?"
            )
        else:
            answer = (
                "Dạ chào bạn! Mình là trợ lý tư vấn phần cứng và CSKH của **AI Build**. "
                "Bạn đang quan tâm đến linh kiện nào, chính sách cửa hàng hay muốn lên cấu hình PC tầm bao nhiêu để mình hỗ trợ ngay nhé?"
            )

    result: Dict[str, Any] = {
        "final_output": answer,
        "execution_route": f"conversational_rag_{'_'.join(used_tools) if used_tools else 'direct'}",
    }
    if collected_products:
        # Chỉ lưu vào ngữ cảnh lượt sau những sản phẩm THỰC SỰ đã được nhắc trong câu trả lời cho khách
        ans_low = (answer or "").lower()
        mentioned_products = [
            p for p in collected_products
            if str(p.get("name") or "").strip().lower() in ans_low
        ] or collected_products[:3]
        result["inquiry_results"] = mentioned_products
        result["inquiry_result"] = mentioned_products[0]
        # Lưu đầy đủ thông tin sản phẩm vừa tư vấn vào bộ nhớ phiên cho mọi lượt kế tiếp (build PC / thêm giỏ hàng)
        try:
            cart_items = [
                {
                    "name": p.get("name", ""),
                    "sku": p.get("sku") or "",
                    "price": int(p.get("price_vnd") or p.get("price") or 0),
                    "category": p.get("category") or "linhkien",
                    "quantity": 1,
                }
                for p in mentioned_products[:8]
                if p.get("name")
            ]
            agent_memory.set_inquiry_items(session_id, cart_items)
            agent_memory.update_build_context(
                session_id,
                {
                    "last_cart_items": cart_items,
                },
            )
        except Exception:
            pass
    return result


def node_add_to_cart_handler(state: PCBuildState) -> Dict[str, Any]:
    """
    Xử lý yêu cầu thêm sản phẩm vừa tư vấn vào giỏ hàng bằng Structured Action [[CART_ACTION:...]]
    để Frontend thực thi chính xác mà không cần regex đoán Markdown hay danh sách từ khóa cứng.
    """
    from src.agents.memory import agent_memory
    from src.database.cypher_queries import get_component_by_name

    session_id = state.get("session_id", "default_user")
    meta = state.get("metadata") or {}
    selected_names = [str(x).strip() for x in (meta.get("cart_selected_names") or []) if str(x).strip()]

    ctx = agent_memory.get_build_context(session_id) or {}
    stored_items = list(ctx.get("last_cart_items") or [])

    # Nếu chưa có last_cart_items có cấu trúc (VD: vừa build PC 8 món hoặc vừa tìm qua component_inquiry), dựng từ recent_components
    if not stored_items:
        recents = agent_memory.get_recent_components(session_id)
        for rc in (recents or [])[:8]:
            if isinstance(rc, dict) and rc.get("name"):
                stored_items.append({
                    "name": rc["name"],
                    "sku": rc.get("sku") or "",
                    "price": int(rc.get("price_vnd") or rc.get("price") or 0),
                    "category": rc.get("category") or "linhkien",
                    "quantity": int(rc.get("quantity") or 1),
                })
            elif isinstance(rc, str) and rc.strip():
                comp = get_component_by_name(rc.strip())
                stored_items.append({
                    "name": comp["name"] if comp else rc.strip(),
                    "sku": (comp.get("sku") or "") if comp else "",
                    "price": int((comp.get("price_vnd") or comp.get("price") or 0)) if comp else 0,
                    "category": (comp.get("category") or "linhkien") if comp else "linhkien",
                    "quantity": 1,
                })

    if selected_names and stored_items:
        sel_low = [s.lower() for s in selected_names]
        filtered = [it for it in stored_items if any(sl in it["name"].lower() or it["name"].lower() in sl for sl in sel_low)]
        if filtered:
            stored_items = filtered

    if not stored_items:
        return {
            "final_output": "Dạ hiện tại mình chưa thấy sản phẩm cụ thể nào vừa được chốt để thêm vào giỏ hàng. Bạn cho mình biết tên sản phẩm bạn muốn mua nhé!",
            "intent": "add_to_cart",
            "execution_route": "add_to_cart_empty",
        }

    total_qty = sum(int(it.get("quantity") or 1) for it in stored_items)
    names_preview = ", ".join(f"**{it['name']}**" for it in stored_items[:3])
    if len(stored_items) > 3:
        names_preview += f" và {len(stored_items) - 3} linh kiện khác"

    action_payload = json.dumps(stored_items, ensure_ascii=False)
    reply = (
        f"Dạ mình đã thêm **{total_qty} sản phẩm** ({names_preview}) vào giỏ hàng giúp bạn rồi nhé! "
        f"Bạn có thể nhấn [Xem giỏ hàng](/cart) hoặc [Thanh toán ngay](/checkout) bất cứ lúc nào ạ.\n"
        f"<<<CART_ACTION:{action_payload}>>>"
    )
    return {
        "final_output": reply,
        "intent": "add_to_cart",
        "execution_route": "structured_add_to_cart",
    }
