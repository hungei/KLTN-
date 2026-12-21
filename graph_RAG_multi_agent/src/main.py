import os
import json
import time
import asyncio
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from src.api.schemas import ChatRequest, ChatResponse
from src.database.connection import neo4j_db
from src.agents.crew import run_graphrag_crew
from src.agents.langgraph_workflow import run_langgraph_pipeline, run_hybrid_orchestrator
from src.agents.memory import agent_memory
from src.services.mongo_memory_service import (
    is_authenticated_user,
    save_mongo_conversation_memory,
    get_user_mongo_memory
)

load_dotenv()

app = FastAPI(
    title="GraphRAG Multi-Agent PC Advisor Service",
    description="Hệ thống Multi-Agent tư vấn cấu hình PC theo mô hình Ranked Debate & Refine kết hợp Knowledge Graph Neo4j và Rule-based Check.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _prewarm_neo4j_cache():
    """Pre-warm Neo4j Aura connection pool & 8-category read cache in background so first user build is fast."""
    if os.getenv("NEO4J_SKIP_INIT_CONNECT", "").lower() in ("1", "true", "yes"):
        return

    def _warm():
        try:
            from src.database.cypher_queries import get_components_by_category
            for cat in ("CPU", "GPU", "Mainboard", "RAM", "Storage", "PSU", "Cooler", "Case"):
                get_components_by_category(cat, max_price=None, sort_by="price_asc", limit=50)
            print("[Startup] Pre-warmed Neo4j 8-category read cache.")
        except Exception as exc:
            print(f"[Startup] Cache pre-warm skipped: {exc}")

    asyncio.create_task(asyncio.to_thread(_warm))

TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")
INDEX_HTML_PATH = os.path.join(TEMPLATE_DIR, "index.html")
OBSERVATORY_HTML_PATH = os.path.join(TEMPLATE_DIR, "observatory.html")

import base64
import hashlib
import hmac
import time as _obs_time


def _decode_and_verify_admin_jwt(token: str) -> bool:
    """Xác thực HS256 JWT có role='admin' và chưa hết hạn (không phụ thuộc PyJWT)."""
    if not token:
        return False
    secret = (os.getenv("JWT_SECRET") or "").strip()
    parts = token.split(".")
    if len(parts) != 3:
        return False
    header_b64, payload_b64, sig_b64 = parts
    try:
        pad = "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode((payload_b64 + pad).encode("utf-8")).decode("utf-8"))
        if payload.get("role") != "admin":
            return False
        exp = payload.get("exp")
        if exp is not None and _obs_time.time() > float(exp):
            return False
        if secret:
            signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
            expected_sig = base64.urlsafe_b64encode(
                hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
            ).rstrip(b"=").decode("utf-8")
            if not hmac.compare_digest(expected_sig, sig_b64):
                return False
        return True
    except Exception:
        return False


def _extract_observatory_token(request: Request, query_token: Optional[str] = None) -> str:
    if query_token:
        return query_token.strip()
    cookie_tok = (request.cookies.get("obs_admin_token") or "").strip()
    if cookie_tok:
        return cookie_tok
    auth_h = (request.headers.get("authorization") or "").strip()
    if auth_h.lower().startswith("bearer "):
        return auth_h[7:].strip()
    return ""


@app.get("/observatory", response_class=HTMLResponse)
async def serve_observatory_ui(request: Request, token: Optional[str] = None):
    """
    Trang Bảng Giám Sát Đa Đại Lý (Multi-Agent Observatory & Debate Inspector Dashboard),
    yêu cầu JWT quyền Admin (từ trang /admin/observatory hoặc cookie đã xác thực).
    """
    tok = _extract_observatory_token(request, token)
    if not _decode_and_verify_admin_jwt(tok):
        return HTMLResponse(
            "<html><body style='font-family:sans-serif;padding:40px;text-align:center'>"
            "<h2>403 — Chỉ Quản trị viên mới có quyền truy cập AI Observatory</h2>"
            "<p>Vui lòng đăng nhập tài khoản Admin tại trang Quản trị.</p></body></html>",
            status_code=403,
        )
    if os.path.exists(OBSERVATORY_HTML_PATH):
        with open(OBSERVATORY_HTML_PATH, "r", encoding="utf-8") as f:
            resp = HTMLResponse(content=f.read(), status_code=200)
            resp.headers["X-Frame-Options"] = "SAMEORIGIN"
            if token:
                resp.set_cookie(
                    key="obs_admin_token",
                    value=tok,
                    httponly=True,
                    samesite="lax",
                    max_age=3600,
                    path="/",
                )
            return resp
    return HTMLResponse("<h2>Observatory UI is not available</h2>", status_code=404)

from pydantic import BaseModel
class ObservatoryInspectRequest(BaseModel):
    user_question: str
    budget_vnd: Optional[int] = 0

@app.post("/api/v1/observatory/inspect")
async def inspect_multi_agent_pipeline(payload: ObservatoryInspectRequest, request: Request):
    """
    API trích xuất toàn bộ vết hoạt động của từng node trong LangGraph StateGraph,
    yêu cầu xác thực JWT Admin (qua cookie từ /observatory hoặc Authorization Bearer).
    """
    tok = _extract_observatory_token(request)
    if not _decode_and_verify_admin_jwt(tok):
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có quyền gọi Observatory API")
    try:
        from src.agents.langgraph_workflow import run_langgraph_observatory_trace
        trace = await asyncio.to_thread(
            run_langgraph_observatory_trace,
            user_query=payload.user_question,
            budget_vnd=payload.budget_vnd or 0
        )
        return trace
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi phân tích Observatory: {str(e)}")

@app.get("/", response_class=HTMLResponse)
async def serve_home_ui():
    """
    Giao diện Web tương tác trực tiếp trên trình duyệt,
    cho phép người dùng nhập yêu cầu, chọn framework và xem kết quả tư vấn PC.
    """
    if os.path.exists(INDEX_HTML_PATH):
        with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    return HTMLResponse(
        content="<h2>GraphRAG Multi-Agent PC Advisor</h2><p>Vui lòng truy cập <a href='/docs'>/docs</a> để xem tài liệu API Swagger.</p>",
        status_code=200
    )

@app.get("/favicon.ico", include_in_schema=False)
async def serve_favicon():
    """
    Tránh lỗi 404 Not Found khi trình duyệt tự động request favicon.ico.
    """
    svg_icon = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
        <rect width="100" height="100" rx="20" fill="#06B6D4"/>
        <path d="M55 15 L25 55 L48 55 L42 85 L75 45 L52 45 Z" fill="#FFFFFF"/>
    </svg>"""
    return Response(content=svg_icon, media_type="image/svg+xml")

@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat_with_multi_agent(payload: ChatRequest):
    """
    Endpoint tiếp nhận yêu cầu build PC hoặc câu hỏi phần cứng,
    xử lý qua quy trình 3 giai đoạn: Tạo song song -> Chọn lọc -> Phản biện có kiểm soát.
    """
    start_time = time.time()
    if not payload.user_question and payload.question:
        payload.user_question = payload.question
    payload.user_question = str(payload.user_question or "").strip()
    if payload.user_id is not None:
        payload.user_id = str(payload.user_id)

    framework = (payload.framework or "hybrid").lower()
    active_session = str(payload.session_id or payload.user_id or "default_user")
    user_id_to_persist = payload.user_id if is_authenticated_user(payload.user_id) else None

    # Phân tích ảnh nếu khách hàng gửi kèm ảnh linh kiện qua Vision Service
    if payload.image_base64:
        try:
            from src.services.vision_service import analyze_hardware_image
            v_res = await analyze_hardware_image(payload.image_base64, user_query=payload.user_question)
            if v_res.get("status") == "success":
                v_data = v_res.get("data", {})
                is_hw = v_data.get("is_hardware", False)
                det_type = str(v_data.get("detected_type", "")).lower()
                markdown_ans = v_data.get("detailed_markdown") or v_data.get("summary_vi") or ""

                # TRƯỜNG HỢP 1: Ảnh KHÔNG PHẢI linh kiện phần cứng (phong cảnh, người, ngoài lề)
                if not is_hw or det_type in ("nonhardware", "other", "none"):
                    non_hw_ans = markdown_ans or (
                        "Dạ, TechShop nhận thấy hình ảnh bạn vừa gửi là ảnh phong cảnh / đời sống, không phải là hình ảnh linh kiện máy tính hay thiết bị công nghệ.\n\n"
                        "👉 Để em có thể hỗ trợ giám định và tư vấn tốt nhất, bạn vui lòng gửi ảnh chụp:\n"
                        "- Tem thông số kỹ thuật bộ nguồn (PSU)\n"
                        "- Vỏ hộp hoặc mã model card đồ họa (VGA), CPU, bo mạch chủ, RAM, ổ cứng SSD\n"
                        "- Hoặc ảnh chụp bên trong thùng máy tính / màn hình báo lỗi nhé!"
                    )
                    agent_memory.add_message(active_session, role="user", content=payload.user_question)
                    agent_memory.add_message(active_session, role="assistant", content=non_hw_ans, metadata={"intent": "vision_non_hardware"})
                    return ChatResponse(
                        answer=non_hw_ans,
                        status="success",
                        metadata={
                            "engine": "Hardware Vision Inspector",
                            "intent": "vision_non_hardware",
                            "execution_route": "vision_direct_non_hardware",
                            "is_hardware": False
                        }
                    )

                # TRƯỜNG HỢP 2: Ảnh LÀ linh kiện phần cứng (GPU, PSU, RAM, CPU...)
                det_comp = v_data.get("full_component_name") or v_data.get("model_name")
                
                # Lưu vào MongoDB nếu là user đã đăng nhập
                if user_id_to_persist and det_comp:
                    try:
                        save_mongo_conversation_memory(
                            user_id=user_id_to_persist,
                            session_id=active_session,
                            query=f"Gửi ảnh linh kiện: {det_comp}",
                            answer=markdown_ans,
                            intent="hardware_vision_inspection",
                            owned_components=[det_comp]
                        )
                    except Exception as ge:
                        print(f"[Main] MongoDB vision memory error: {ge}")

                # Kiểm tra xem khách hàng có YÊU CẦU BUILD TRỌN BỘ PC hoặc CUNG CẤP NGÂN SÁCH không
                q_raw = (payload.user_question or "").lower()
                build_keywords = ["build pc", "cấu hình", "dàn pc", "lắp máy", "lắp pc", "mua thêm", "còn lại", "ngân sách", "triệu", "tr ", "vnd", "dong"]
                explicit_build_request = any(k in q_raw for k in build_keywords) and not q_raw.startswith("thẩm định") and not q_raw.startswith("phân tích linh kiện")

                if not explicit_build_request:
                    # Khách chỉ muốn xem/thẩm định/đánh giá linh kiện trong ảnh -> TRẢ VỀ BÁO CÁO THẨM ĐỊNH CHI TIẾT
                    # TUYỆT ĐỐI KHÔNG BUNG BẢNG BÁO GIÁ BUILD PC HOẶC DANH SÁCH SẢN PHẨM KHÔNG MONG MUỐN!
                    agent_memory.add_message(active_session, role="user", content=payload.user_question)
                    agent_memory.add_message(active_session, role="assistant", content=markdown_ans, metadata={"intent": "hardware_vision_inspection", "component": det_comp})
                    return ChatResponse(
                        answer=markdown_ans,
                        status="success",
                        metadata={
                            "engine": "Hardware Vision Inspector",
                            "intent": "hardware_vision_inspection",
                            "execution_route": "vision_direct_component_assessment",
                            "component_detected": det_comp,
                            "is_hardware": True
                        }
                    )
                else:
                    # Khách vừa gửi ảnh linh kiện VỪA yêu cầu build máy/ngân sách cụ thể
                    # -> Đưa vào hybrid orchestrator với linh kiện đã nhận diện
                    payload.user_question = f"[Khách có sẵn linh kiện đã chụp: {det_comp}]. Yêu cầu của khách: {payload.user_question}"
            else:
                # Phân tích ảnh không thành công (timeout, định dạng lỗi...)
                # Trả lời thông báo lịch sự, không nhảy lung tung sang luồng build máy
                err_text = (
                    "Dạ, TechShop chưa thể nhận diện rõ nét hình ảnh bạn vừa gửi (do kết nối thị giác AI tạm thời gián đoạn hoặc ảnh chưa rõ tem nhãn).\n\n"
                    "👉 Bạn vui lòng chụp cận cảnh hơn vào tem thông số kỹ thuật của linh kiện, hoặc gõ trực tiếp tên mã linh kiện để em hỗ trợ tư vấn chi tiết nhé!"
                )
                agent_memory.add_message(active_session, role="user", content=payload.user_question)
                agent_memory.add_message(active_session, role="assistant", content=err_text, metadata={"intent": "vision_error_fallback"})
                return ChatResponse(
                    answer=err_text,
                    status="error",
                    metadata={
                        "engine": "Hardware Vision Inspector",
                        "intent": "vision_error_fallback",
                        "execution_route": "vision_direct_error_fallback",
                        "is_hardware": False
                    }
                )
        except Exception as v_err:
            print(f"[Main] Warning: Vision analysis failed: {v_err}")
            err_text = (
                "Dạ, TechShop chưa thể nhận diện rõ nét hình ảnh bạn vừa gửi (do kết nối thị giác AI tạm thời gián đoạn hoặc ảnh chưa rõ tem nhãn).\n\n"
                "👉 Bạn vui lòng chụp cận cảnh hơn vào tem thông số kỹ thuật của linh kiện, hoặc gõ trực tiếp tên mã linh kiện để em hỗ trợ tư vấn chi tiết nhé!"
            )
            agent_memory.add_message(active_session, role="user", content=payload.user_question)
            agent_memory.add_message(active_session, role="assistant", content=err_text, metadata={"intent": "vision_error_fallback"})
            return ChatResponse(
                answer=err_text,
                status="error",
                metadata={
                    "engine": "Hardware Vision Inspector",
                    "intent": "vision_error_fallback",
                    "execution_route": "vision_direct_error_fallback",
                    "is_hardware": False
                }
            )

    try:
        # 0. Kiểm tra bộ nhớ Insight Cache trong phiên (chỉ dùng nếu không gửi ảnh mới)
        cached_insight = agent_memory.find_matching_insight(active_session, payload.user_question) if not payload.image_base64 else None
        if cached_insight:
            execution_time = round(time.time() - start_time, 2)
            cached_answer = cached_insight["answer"]
            agent_memory.add_message(active_session, role="user", content=payload.user_question)
            agent_memory.add_message(
                active_session,
                role="assistant",
                content=cached_answer,
                metadata={"intent": cached_insight.get("intent", "cached_qa"), "components": cached_insight.get("components", [])}
            )
            return ChatResponse(
                answer=cached_answer,
                status="success",
                metadata={
                    "execution_time_seconds": execution_time,
                    "engine": "Session Insight Cache (Direct Memory Hit)",
                    "intent": cached_insight.get("intent", "cached_qa"),
                    "execution_route": "session_memory_cache",
                    "database": "Neo4j Knowledge Graph (Active)",
                    "framework": framework,
                    "session_id": active_session,
                    "cache_hit": True
                }
            )

        # 0b. Cross-Session Global Response Cache (tái sử dụng câu trả lời đơn lượt giữa nhiều phiên độc lập)
        global_cached = (
            agent_memory.get_global_cached_response(payload.user_question, budget_vnd=payload.budget_vnd)
            if (not payload.image_base64 and framework == "hybrid" and len(agent_memory.get_history(active_session, limit=1)) == 0)
            else None
        )
        if global_cached:
            execution_time = round(time.time() - start_time, 4)
            cached_answer = global_cached["answer"]
            agent_memory.add_message(active_session, role="user", content=payload.user_question)
            agent_memory.add_message(
                active_session,
                role="assistant",
                content=cached_answer,
                metadata={"intent": global_cached.get("intent", "cached_qa"), "components": global_cached.get("components", [])}
            )
            return ChatResponse(
                answer=cached_answer,
                status="success",
                metadata={
                    "execution_time_seconds": execution_time,
                    "engine": "Cross-Session Global Response Cache (LRU + TTL 300s)",
                    "intent": global_cached.get("intent", "cached_qa"),
                    "execution_route": "global_response_cache",
                    "database": "In-Memory Global Cache (Thread-Safe RLock)",
                    "framework": framework,
                    "session_id": active_session,
                    "cache_hit": True,
                    "cache_layer": "global_response_cache",
                }
            )

        # Trích xuất hoặc kế thừa ngân sách (Budget Resolution & Memory Continuity)
        resolved_budget = payload.budget_vnd
        if not resolved_budget or resolved_budget <= 0:
            import re
            q_clean = payload.user_question.lower()
            # Xử lý tiếng lóng & số lẻ tiếng Việt: "10 triệu rưỡi", "10tr5", "10 củ rưỡi", "28-30 triệu"
            range_match = re.search(r"(\d+(?:[\.,]\d+)?)\s*[-–—~đến]\s*(\d+(?:[\.,]\d+)?)\s*(?:triệu|tr\b|củ(?:\s*khoai)?)", q_clean)
            if range_match:
                try:
                    resolved_budget = int(float(range_match.group(2).replace(",", ".")) * 1000000)
                except Exception:
                    pass
            if not resolved_budget or resolved_budget <= 0:
                m_half = re.search(r"(?<![a-z0-9])(\d+)\s*(?:triệu|trieu|tr|củ(?:\s*khoai)?|m)\s*(?:rưỡi|ruoi)\b", q_clean)
                if m_half:
                    try:
                        resolved_budget = int((float(m_half.group(1)) + 0.5) * 1000000)
                    except Exception:
                        pass
            if not resolved_budget or resolved_budget <= 0:
                m_short = re.search(r"(?<![a-z0-9])(\d+)\s*(?:triệu|trieu|tr|củ|m)\s*([1-9])(?![0-9])", q_clean)
                if m_short:
                    try:
                        resolved_budget = int((float(m_short.group(1)) + float(m_short.group(2)) * 0.1) * 1000000)
                    except Exception:
                        pass
            if not resolved_budget or resolved_budget <= 0:
                m = re.search(r"(?<![a-z0-9])(\d+(?:[\.,]\d+)?)\s*(?:triệu|tr\b|củ(?:\s*khoai)?|(?<=\s)m\b)", q_clean)
                if m:
                    try:
                        resolved_budget = int(float(m.group(1).replace(",", ".")) * 1000000)
                    except Exception:
                        pass
        if not resolved_budget or resolved_budget <= 0:
            # Chỉ kế thừa ngân sách cũ nếu khách đang chỉnh sửa cấu hình trước đó và KHÔNG đang chọn pending_options (VD: đồng ý nâng ngân sách)
            q_low_b = payload.user_question.lower()
            has_pending_opts = bool(agent_memory.get_pending_options(active_session))
            is_build_followup = any(
                kw in q_low_b
                for kw in [
                    "sửa lại", "sửa cấu hình", "chỉnh lại", "tối ưu lại", "đổi sang", "thay sang",
                    "thay bằng", "cắt giảm", "giữ nguyên", "cấu hình trên", "bộ trên", "dàn trên",
                    "nâng ổ", "nâng ram", "thay main", "đổi main", "thay card", "đổi card",
                    "thay cpu", "đổi cpu", "fix lại", "build lại",
                    "chốt con này", "chốt phương án", "đưa lại danh sách", "danh sách linh kiện mới",
                    "lên lại cấu hình", "lên lại danh sách", "cập nhật cấu hình", "cập nhật lại",
                ]
            )
            if not has_pending_opts and (is_build_followup or agent_memory.get_pending_clarification(active_session)):
                resolved_budget = agent_memory.get_last_budget(active_session)

        if resolved_budget and resolved_budget > 0:
            agent_memory.set_last_budget(active_session, resolved_budget)

        if framework == "langgraph":
            # Luồng LangGraph thuần túy (StateGraph + Debate Loop)
            ai_answer = await asyncio.to_thread(
                run_langgraph_pipeline,
                user_query=payload.user_question,
                budget_vnd=resolved_budget or 25000000
            )
            engine_name = "LangGraph (StateGraph + Debate Loop)"
            route_name = "direct_langgraph"
            intent_name = "deep_consultation"
        elif framework == "crewai":
            # Luồng CrewAI Multi-Agent thuần túy
            ai_answer = await run_graphrag_crew(
                user_question=payload.user_question,
                product_name=payload.product_name,
                budget_vnd=resolved_budget,
                session_id=active_session
            )
            engine_name = "CrewAI (Ranked Debate & Refine)"
            route_name = "direct_crewai"
            intent_name = "deep_consultation"
        else:
            # Mặc định hoặc framework == "hybrid": Mô hình Hybrid Orchestrator
            hybrid_res = await asyncio.to_thread(
                run_hybrid_orchestrator,
                user_query=payload.user_question,
                budget_vnd=resolved_budget,
                session_id=active_session,
                user_id=user_id_to_persist
            )
            ai_answer = hybrid_res.get("answer", "")
            intent_name = hybrid_res.get("intent", "general")
            route_name = hybrid_res.get("execution_route", "hybrid_orchestrator")
            engine_name = f"Hybrid Orchestrator (LangGraph Master + CrewAI [{route_name}])"

        execution_time = round(time.time() - start_time, 2)

        # Chỉ flush comparison context khi đổi sang chủ đề không liên quan sản phẩm
        # (KHÔNG flush sau deep_consultation để giữ nguyên 8 linh kiện vừa build cho lượt sau 'thêm vào giỏ'!)
        if intent_name not in ("deep_consultation", "add_to_cart", "conversational_rag", "component_inquiry"):
            agent_memory.flush_on_intent_shift(active_session, intent_name)

        # Lưu vết hội thoại và ý chính vào bộ nhớ phiên agent_memory (Multi-turn Context & Insights)
        agent_memory.add_message(active_session, role="user", content=payload.user_question)
        recent_comps = agent_memory.get_recent_components(active_session)
        # Nếu vừa trả lời tư vấn có sản phẩm/bảng cấu hình mà chưa lưu recent_components -> trích xuất và lưu ngay cho lượt sau
        if not recent_comps and intent_name in ("deep_consultation", "component_inquiry", "laptop_consultation", "desktop_consultation", "upgrade_consultation"):
            extracted_now = agent_memory.extract_components_from_text(ai_answer)
            if extracted_now:
                agent_memory.update_build_context(active_session, {"recent_components": extracted_now[:8]})
                recent_comps = extracted_now[:8]
        agent_memory.add_message(
            active_session,
            role="assistant",
            content=ai_answer,
            metadata={"intent": intent_name, "components": recent_comps}
        )
        agent_memory.save_insight(
            session_id=active_session,
            query=payload.user_question,
            answer=ai_answer,
            intent=intent_name,
            budget_vnd=resolved_budget,
            components=recent_comps
        )

        # Lưu thông tin hội thoại và bộ nhớ (Conversation Memory) vào MongoDB - CHỈ VỚI TÀI KHOẢN ĐÃ ĐĂNG NHẬP
        if user_id_to_persist:
            try:
                save_mongo_conversation_memory(
                    user_id=user_id_to_persist,
                    session_id=active_session,
                    query=payload.user_question,
                    answer=ai_answer,
                    intent=intent_name,
                    budget_vnd=resolved_budget,
                    components=recent_comps
                )
            except Exception as mem_err:
                print(f"[Main] Warning: Failed to persist conversation memory to MongoDB: {mem_err}")

        # Trích xuất danh sách linh kiện vừa tư vấn để đồng bộ ngược về Web Backend & User Memory
        extracted_components = recent_comps or agent_memory.extract_components_from_text(ai_answer)

        return ChatResponse(
            answer=ai_answer,
            status="success",
            metadata={
                "execution_time_seconds": execution_time,
                "engine": engine_name,
                "intent": intent_name,
                "execution_route": route_name,
                "database": "Neo4j Knowledge Graph & MongoDB Conversation Memory",
                "framework": framework,
                "session_id": active_session,
                "components": extracted_components[:12]
            }
        )

    except Exception as e:
        print(f"[Main] Error in chat_with_multi_agent: {e}")
        return ChatResponse(
            answer="Dạ, hệ thống đang tạm thời làm mới kết nối tới kho hàng TechShop. Bạn vui lòng gửi lại câu hỏi trong giây lát nhé!",
            status="error",
            metadata={
                "error": str(e),
                "intent": "system_recovery_fallback",
                "execution_route": "error_fallback",
                "session_id": active_session
            }
        )

@app.post("/api/v1/session/clear")
async def clear_chat_session(session_id: str = "default_user"):
    """
    Xóa bộ nhớ lịch sử và ngữ cảnh của phiên làm việc.
    """
    agent_memory.clear_session(session_id)
    return {"status": "success", "message": f"Đã làm mới phiên chat: {session_id}"}

@app.get("/api/v1/session/history")
async def get_chat_history(session_id: str = "default_user"):
    """
    Lấy danh sách các tin nhắn đã lưu trong bộ nhớ phiên.
    """
    return {
        "status": "success",
        "session_id": session_id,
        "history": agent_memory.get_history(session_id)
    }

@app.get("/api/v1/memory/user/{user_id}")
@app.get("/api/v1/memory/graph-user/{user_id}")
async def get_user_memory_api(user_id: str):
    """
    Truy xuất bộ nhớ tóm tắt cốt lõi của khách hàng từ MongoDB Conversation Memory (user_memories & chat_sessions).
    Chỉ trả về dữ liệu nếu user_id là tài khoản hợp lệ, không phải khách vãng lai.
    """
    if not is_authenticated_user(user_id):
        return {
            "status": "unauthenticated",
            "user_id": user_id,
            "message": "Khách vãng lai không lưu trữ hồ sơ phiên.",
            "data": {}
        }
    mem = get_user_mongo_memory(user_id)
    return {
        "status": "success",
        "storage": "MongoDB",
        "user_id": user_id,
        "data": mem
    }

# ─────────────────── Vision Multimodal API ───────────────────

@app.post("/api/v1/vision/analyze")
async def analyze_image_endpoint(payload: Dict[str, Any]):
    """
    Tiếp nhận ảnh chụp linh kiện (tem nguồn, card đồ họa, CPU, RAM...) và phân tích thông số kỹ thuật.
    """
    image_b64 = payload.get("image_base64") or payload.get("image")
    if not image_b64:
        raise HTTPException(status_code=400, detail="Thiếu dữ liệu ảnh image_base64.")
    
    from src.services.vision_service import analyze_hardware_image
    result = await analyze_hardware_image(image_b64, user_query=payload.get("user_question"))
    return result

# ─────────────────── Synchronization APIs ───────────────────

def _verify_internal_sync_token(x_internal_sync_token: Optional[str]) -> None:
    """Bảo vệ các endpoint ghi/xóa Neo4j khi cấu hình INTERNAL_SYNC_TOKEN trong .env."""
    expected = os.getenv("INTERNAL_SYNC_TOKEN", "").strip()
    if expected and x_internal_sync_token != expected:
        raise HTTPException(status_code=403, detail="Unauthorized internal sync request.")


@app.post("/api/v1/sync/product")
async def sync_single_product_endpoint(
    payload: Dict[str, Any],
    x_internal_sync_token: Optional[str] = Header(default=None, alias="X-Internal-Sync-Token"),
):
    """
    Tiếp nhận thông tin sản phẩm mới hoặc cập nhật từ TechShop Web Admin,
    đồng bộ tức thì vào Neo4j Knowledge Graph và tri thức của AI Advisor.
    """
    _verify_internal_sync_token(x_internal_sync_token)
    from src.tools.sync_service import sync_single_product_to_neo4j
    result = sync_single_product_to_neo4j(payload)
    neo4j_db.invalidate_cache()
    agent_memory.invalidate_catalog_insights()
    return result


@app.delete("/api/v1/sync/product/{sku}")
async def delete_single_product_endpoint(
    sku: str,
    x_internal_sync_token: Optional[str] = Header(default=None, alias="X-Internal-Sync-Token"),
):
    """
    Xóa sản phẩm khỏi Neo4j khi Admin xóa trên Web.
    """
    _verify_internal_sync_token(x_internal_sync_token)
    from src.tools.sync_service import delete_single_product_from_neo4j
    result = delete_single_product_from_neo4j(sku)
    neo4j_db.invalidate_cache()
    agent_memory.invalidate_catalog_insights()
    return result


@app.post("/api/v1/sync/catalog")
async def sync_full_catalog_endpoint(
    payload: Optional[Dict[str, Any]] = None,
    x_internal_sync_token: Optional[str] = Header(default=None, alias="X-Internal-Sync-Token"),
):
    """
    Kích hoạt đồng bộ hàng loạt toàn bộ danh mục sản phẩm từ Web Store sang Neo4j.
    """
    _verify_internal_sync_token(x_internal_sync_token)
    from src.tools.sync_service import sync_all_products_from_web_store
    products_list = []
    if payload and "products" in payload:
        products_list = payload["products"]
    else:
        # Tự động nạp trực tiếp từ Web Store service nếu không truyền kèm payload
        import httpx
        store_api_url = os.getenv("STORE_API_URL", "http://127.0.0.1:5000").rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(f"{store_api_url}/products?limit=1500")
                if resp.status_code == 200:
                    data = resp.json()
                    products_list = data if isinstance(data, list) else data.get("items", [])
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Không thể kết nối TechShop Web API ({store_api_url}): {e}")

    result = sync_all_products_from_web_store(products_list)
    neo4j_db.invalidate_cache()
    agent_memory.invalidate_catalog_insights()
    return result

@app.get("/api/v1/sync/stats")
async def get_sync_stats():
    """
    Xem thống kê số lượng và độ phủ sản phẩm trong Neo4j Knowledge Graph.
    """
    labels = ['Laptop', 'CPU', 'GPU', 'Mainboard', 'RAM', 'Storage', 'PSU', 'Cooler', 'Case', 'Monitor', 'Mouse', 'Keyboard', 'Audio', 'Networking', 'Software']
    stats = {}
    for lbl in labels:
        try:
            r = neo4j_db.execute_query(f"MATCH (n:{lbl}) RETURN count(n) as c")
            stats[lbl] = r[0]["c"] if r else 0
        except Exception:
            stats[lbl] = 0
    total = sum(stats.values())
    return {
        "status": "success",
        "total_products_in_graph": total,
        "categories": stats
    }

class BuildValidateRequest(BaseModel):
    cpu: Optional[str] = None
    mainboard: Optional[str] = None
    ram: Optional[str] = None
    gpu: Optional[str] = None
    psu: Optional[str] = None
    cooler: Optional[str] = None
    case: Optional[str] = None
    storage: Optional[str] = None


@app.post("/api/v1/validate-build")
async def validate_build_with_neo4j(payload: BuildValidateRequest):
    """
    Kiểm tra tương thích cấu hình PC trực tiếp bằng Neo4j Knowledge Graph (thuần Cypher, không gọi LLM, ~150-300ms).
    Dùng chung 1 nguồn tri thức duy nhất (Single Source of Truth) cho cả AI Advisor và Phòng ráp PC 3D.
    """
    from src.database.cypher_queries import validate_pc_build_rules

    res = await asyncio.to_thread(
        validate_pc_build_rules,
        cpu_name=payload.cpu,
        main_name=payload.mainboard,
        ram_name=payload.ram,
        gpu_name=payload.gpu,
        psu_name=payload.psu,
        cooler_name=payload.cooler,
        case_name=payload.case,
    )
    failed = list(res.get("failed_rules") or [])
    warnings = list(res.get("warnings") or [])
    passed = list(res.get("passed_rules") or [])
    details = res.get("details") or {}
    return {
        "compatible": len(failed) == 0,
        "errors": failed,
        "warnings": warnings,
        "passedRules": passed,
        "details": details,
        "engine": "neo4j_knowledge_graph",
    }


@app.get("/api/v1/telemetry/llm")
async def get_llm_inference_telemetry():
    """Trả về thông số Inference Telemetry thật từ Groq LPU API (tokens, eval time, tok/s, sampler params)."""
    from src.services.llm_telemetry import get_telemetry_summary
    return get_telemetry_summary()


@app.get("/health")
async def health_check():
    """
    Kiểm tra trạng thái của API và kết nối tới cơ sở dữ liệu Neo4j.
    """
    db_status = neo4j_db.health_check()
    return {
        "status": "healthy" if db_status else "degraded",
        "database_connection": "connected" if db_status else "disconnected",
        "architecture": "Ranked Debate & Refine Multi-Agent"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
