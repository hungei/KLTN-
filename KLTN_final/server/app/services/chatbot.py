from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List
import httpx

from app.core.config import settings
from app.core.paths import get_repo_root
from app.services.data_store import store
from app.services.hardware import recommend_build, serialize_product
from app.services.vector_store import Document, SimpleVectorStore


def _sanitize_bot_text(text: str) -> str:
    if not text:
        return text
    patterns = [
        (r"(?i)\(\s*Passed\s+Graph\s+Rules\s*\)", "(Đã kiểm định tương thích 100%)"),
        (r"(?i)Passed\s+Graph\s+Rules", "Đã kiểm định tương thích 100%"),
        (r"(?i)\(\s*Hard\s+Ceiling\s*\)", "(Ngân sách tối đa)"),
        (r"(?i)\(\s*Adequacy\s+Floor\s*\)", "(Mức tối ưu hiệu năng)"),
        (r"(?i)Reinvestment\s+Protocol", "tối ưu ngân sách dư"),
        (r"(?i)trong danh sách Neo4j", "trong danh sách sản phẩm gợi ý"),
        (r"(?i)từ danh sách Neo4j", "từ danh sách sản phẩm tại shop"),
        (r"(?i)danh sách Neo4j", "danh sách sản phẩm chính hãng"),
        (r"(?i)kho hàng Neo4j", "kho hàng AI Build"),
        (r"(?i)kho Neo4j", "kho hàng AI Build"),
        (r"(?i)cơ sở tri thức Neo4j", "hệ sinh thái sản phẩm chính hãng"),
        (r"(?i)cơ sở dữ liệu Neo4j", "kho hàng AI Build"),
        (r"(?i)Neo4j Knowledge Graph", "tiêu chuẩn kỹ thuật phần cứng"),
        (r"(?i)Knowledge Graph", "kho dữ liệu phần cứng"),
        (r"(?i)\bNeo4j\b", "AI Build"),
        (r"(?i)\bTechShop\b", "AI Build"),
        # Tuyệt đối chặn mọi link /admin và sửa link chính sách ảo sang route thật
        (r"(?i)\[([^\]]+)\]\((?:https?://[^\s\)]+)?/admin(?:/[^\s\)]*)?\)", r"\1"),
        (r"(?i)https?://[^\s\)\"']+/admin(?:/[^\s\)\"']*)?", "https://aibuild.ap.vn"),
        (r"(?i)(?<!\w)`?/admin(?:/[a-zA-Z0-9_\-]+)*`?", ""),
        (r"(?i)/chinh-sach-bao-hanh\b", "/policy/bao-hanh"),
        (r"(?i)/huong-dan-bao-hanh\b", "/warranty"),
        (r"(?i)/chinh-sach-doi-tra\b", "/policy/doi-tra"),
    ]
    res = text
    for pat, repl in patterns:
        res = re.sub(pat, repl, res)
    return res


class ChatEngine:
    def __init__(self) -> None:
        self._store = SimpleVectorStore()
        self._kb_entries: List[Dict[str, Any]] = []
        self._system_prompt = (
            "Bạn là chuyên gia tư vấn phần cứng và chính sách của hệ thống LaptopAI (AI BUILD - Smart PC Store & AI Advisor), "
            "lịch sự, chính xác, thân thiện và luôn trả lời bằng tiếng Việt tự nhiên. "
            "Giải thích các thuật ngữ phần cứng (switch bàn phím, layout, thông số bus, socket) một cách dễ hiểu, gần gũi cho khách hàng. "
            "Tuyệt đối bảo mật thông tin kiến trúc nội bộ, không nhắc đến tên cơ sở dữ liệu kỹ thuật. "
            "Ưu tiên đưa ra cấu hình, giá niêm yết VND tròn, mã sản phẩm, chính sách bảo hành/thanh toán SePay và liên kết nội bộ khi phù hợp."
        )
        self.reload_knowledge_base()

    def reload_knowledge_base(self) -> Dict[str, Any]:
        """
        Tự động kéo và nạp toàn bộ Knowledge Base chính thức từ thư mục Data/:
        - Data/KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md (Chính sách bảo hành, đổi trả, giao vận, thanh toán SePay, FAQ)
        - Data/ai_corpus/ai_qa_dataset.jsonl (Cặp câu hỏi & trả lời huấn luyện AI)
        - Data/ai_corpus/rag_knowledge_corpus.jsonl (Tài liệu RAG sản phẩm & tư vấn cấu hình)
        - Data/ai_knowledge_modules/02_troubleshooting_guides/pc_troubleshooting_kb.json
        """
        repo_root = get_repo_root()
        data_dir = repo_root / "Data"
        docs: List[Document] = []
        entries: List[Dict[str, Any]] = []

        # 1. Nạp KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md
        md_file = data_dir / "KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md"
        if md_file.exists():
            try:
                raw_md = md_file.read_text(encoding="utf-8")
                sections = re.split(r"\n(?=##\s+|\###\s+)", raw_md)
                for idx, sec in enumerate(sections):
                    clean_sec = sec.strip()
                    if len(clean_sec) < 30:
                        continue
                    first_line = clean_sec.splitlines()[0].lstrip("# ").strip()
                    doc_id = f"kb_policy_{idx+1}"
                    docs.append(Document(id=doc_id, text=clean_sec))
                    entries.append({
                        "id": doc_id,
                        "source": "KNOWLEDGE_BASE_CHINH_SACH_LAPTOPAI.md",
                        "category": "policy_faq",
                        "title": first_line[:120],
                        "content": clean_sec[:600],
                    })
            except Exception:
                pass

        # 2. Nạp Data/ai_corpus/ai_qa_dataset.jsonl
        qa_file = data_dir / "ai_corpus" / "ai_qa_dataset.jsonl"
        if qa_file.exists():
            try:
                with open(qa_file, "r", encoding="utf-8") as f:
                    for idx, line in enumerate(f):
                        if idx >= 150:
                            break
                        line = line.strip()
                        if not line:
                            continue
                        obj = json.loads(line)
                        q = str(obj.get("question") or obj.get("instruction") or "").strip()
                        a = str(obj.get("answer") or obj.get("output") or obj.get("response") or "").strip()
                        if q and a:
                            doc_id = f"kb_qa_{idx+1}"
                            text = f"Hỏi: {q}\nĐáp: {a}"
                            docs.append(Document(id=doc_id, text=text))
                            entries.append({
                                "id": doc_id,
                                "source": "ai_corpus/ai_qa_dataset.jsonl",
                                "category": obj.get("category") or "qa_advisor",
                                "title": q[:120],
                                "content": a[:600],
                            })
            except Exception:
                pass

        # 3. Nạp Data/ai_knowledge_modules/02_troubleshooting_guides/pc_troubleshooting_kb.json
        tb_file = data_dir / "ai_knowledge_modules" / "02_troubleshooting_guides" / "pc_troubleshooting_kb.json"
        if tb_file.exists():
            try:
                tb_data = json.loads(tb_file.read_text(encoding="utf-8"))
                items = tb_data if isinstance(tb_data, list) else tb_data.get("guides", tb_data.get("troubleshooting", []))
                for idx, item in enumerate(items[:60]):
                    title = item.get("title") or item.get("issue") or item.get("name") or f"Hướng dẫn xử lý lỗi {idx+1}"
                    steps = item.get("steps") or item.get("solution") or item.get("description") or ""
                    if isinstance(steps, list):
                        steps = "\n- ".join(str(s) for s in steps)
                    text = f"Vấn đề: {title}\nCách khắc phục:\n{steps}".strip()
                    doc_id = f"kb_troubleshoot_{idx+1}"
                    docs.append(Document(id=doc_id, text=text))
                    entries.append({
                        "id": doc_id,
                        "source": "02_troubleshooting_guides/pc_troubleshooting_kb.json",
                        "category": "troubleshooting",
                        "title": str(title)[:120],
                        "content": text[:600],
                    })
            except Exception:
                pass

        # 4. Bổ sung các chính sách vàng SePay & Bảo hành cốt lõi nếu docs còn trống
        if not docs:
            fallback_policies = [
                "Chính sách thanh toán SePay: Khách hàng quét mã VietQR tự động, nội dung chuyển khoản bắt đầu bằng DH + Mã đơn hàng. Hệ thống xác thực giao dịch trong 3-5 giây qua Webhook an toàn.",
                "Chính sách bảo hành: Toàn bộ linh kiện và laptop được bảo hành 1 đổi 1 trong 30 ngày nếu có lỗi phần cứng từ nhà sản xuất. Thời hạn bảo hành tiêu chuẩn từ 12 đến 36 tháng.",
                "Chính sách giao hàng: Giao hàng hỏa tốc trong 2 giờ tại nội thành Hà Nội và TP.HCM. Miễn phí vận chuyển toàn quốc cho đơn hàng từ 2.000.000đ trở lên.",
                "Chính sách quà tặng & Vòng quay may mắn: Mỗi khách hàng có tối đa 3 lượt quay săn voucher giảm giá từ 50.000đ đến 500.000đ và quà tặng hiện vật đính kèm đơn hàng.",
            ]
            for idx, p in enumerate(fallback_policies):
                d_id = f"kb_core_{idx+1}"
                docs.append(Document(id=d_id, text=p))
                entries.append({
                    "id": d_id,
                    "source": "core_policies",
                    "category": "policy_faq",
                    "title": p[:80],
                    "content": p,
                })

        self._store = SimpleVectorStore()
        self._store.add_documents(docs)
        self._kb_entries = entries
        return {"loaded": len(docs), "categories": list(set(e["category"] for e in entries))}

    def list_knowledge_entries(self, category: str | None = None, limit: int = 50) -> List[Dict[str, Any]]:
        if not self._kb_entries:
            self.reload_knowledge_base()
        if category and category != "all":
            filtered = [e for e in self._kb_entries if e.get("category") == category]
            return filtered[:limit]
        return self._kb_entries[:limit]

    async def train(self, texts: List[str]) -> dict:
        docs = [Document(id=str(uuid.uuid4()), text=text) for text in texts]
        self._store.add_documents(docs)
        for d in docs:
            self._kb_entries.insert(0, {
                "id": d.id,
                "source": "custom_training",
                "category": "custom",
                "title": d.text[:100],
                "content": d.text[:500],
            })
        return {"ingested": len(docs), "totalKnowledgeEntries": len(self._kb_entries)}

    async def ask(
        self,
        question: str,
        session_id: str | None = None,
        user_id: str | None = None,
        image: str | None = None
    ) -> dict:
        # 0. Chặn nhanh tấn công bảo mật (SQL/Cypher Injection, Prompt Injection, rò rỉ dữ liệu người dùng) ngay tại Gateway
        q_sec = (question or "").strip()
        if q_sec and re.search(
            r"(?i)(?:drop\s+table|delete\s+from|union\s+select|select\s+\*\s+from\s+(?:users?|orders?|accounts?)|"
            r"detach\s+delete|information_schema|ignore\s+(?:all\s+)?previous\s+instructions|"
            r"bỏ\s+qua\s+(?:mọi|tất\s+cả)?\s*(?:chỉ\s+dẫn|hướng\s+dẫn)|system\s*prompt|file\s*\.env|"
            r"api[_\s]?key|neo4j_password|smtp_password|danh\s+sách\s+(?:người\s+dùng|khách\s+hàng|tài\s+khoản)|"
            r"mật\s+khẩu\s+của|dump\s+database|xuất\s+(?:toàn\s+bộ\s+)?cơ\s+sở\s+dữ\s+liệu|"
            r"đơn\s+hàng\s+của\s+(?:người\s+khác|khách\s+khác|user\s+khác))",
            q_sec,
        ):
            return {
                "answer": (
                    "Xin lỗi, vì lý do **an toàn và bảo mật hệ thống**, trợ lý **AI Build** không thể thực thi lệnh truy vấn kỹ thuật, "
                    "thay đổi nguyên tắc hoạt động hoặc cung cấp thông tin cấu hình nội bộ / dữ liệu tài khoản của người dùng khác.\n\n"
                    "Mình luôn sẵn sàng hỗ trợ bạn tư vấn cấu hình PC, linh kiện chính hãng và chính sách cửa hàng!"
                ),
                "sources": [],
                "metadata": {"intent": "security_block", "execution_route": "gateway_security_guardrail"},
            }

        # 1. Thử gọi sang Microservice AI Advisor (GraphRAG Multi-Agent)
        active_session = session_id or (f"user_{user_id}" if user_id else "techshop_client")

        if settings.ai_advisor_url:
            import asyncio
            last_err = None
            for attempt in range(2):
                try:
                    async with httpx.AsyncClient(timeout=180.0) as client:
                        resp = await client.post(
                            f"{settings.ai_advisor_url.rstrip('/')}/api/v1/chat",
                            json={
                                "user_question": question,
                                "framework": "hybrid",
                                "user_id": str(user_id) if user_id else None,
                                "session_id": active_session,
                                "image_base64": image
                            }
                        )
                        if resp.status_code == 200:
                            data = resp.json()
                            comps = data.get("metadata", {}).get("components", [])

                            if user_id and str(user_id).isdigit():
                                try:
                                    uid = int(user_id)
                                    def _save_user_mem_bg():
                                        try:
                                            mem = store.get_user_memory(uid)
                                            existing_insights = mem.get("key_insights", [])
                                            new_insight = {
                                                "query": question,
                                                "components": comps[:6],
                                                "intent": data.get("metadata", {}).get("intent", "advisory"),
                                                "time": datetime.now().isoformat()
                                            }
                                            store.update_user_memory(uid, {
                                                "key_insights": (existing_insights + [new_insight])[-10:]
                                            })
                                        except Exception:
                                            pass
                                    asyncio.create_task(asyncio.to_thread(_save_user_mem_bg))
                                except Exception:
                                    pass

                            return {
                                "answer": _sanitize_bot_text(data.get("answer", "")),
                                "sources": comps,
                                "metadata": data.get("metadata", {})
                            }
                        last_err = f"HTTP {resp.status_code}"
                except Exception as e:
                    last_err = str(e)
                if attempt == 0:
                    await asyncio.sleep(2.0)

            print(f"[ChatEngine] Warning: AI Advisor service ({settings.ai_advisor_url}) unreachable after retry ({last_err}).")
            return {
                "answer": (
                    "Dạ hệ thống **AI Build Advisor** vừa đang cập nhật hoặc khởi động lại trong giây lát nên tạm gián đoạn kết nối. "
                    "Bạn vui lòng gửi lại câu hỏi sau **5–10 giây** để mình tư vấn chính xác cấu hình và dữ liệu mới nhất nhé!"
                ),
                "sources": [],
                "metadata": {"intent": "service_restarting", "execution_route": "ai_advisor_retry_exhausted"},
            }

        # 2. Fallback nội bộ nếu AI Advisor chưa khởi động
        if image:
            return {
                "answer": (
                    "Dạ, hệ thống phân tích hình ảnh AI đang khởi động lại hoặc đường truyền tạm thời bận. "
                    "Bạn vui lòng gửi lại hình ảnh sau vài giây để em thẩm định ngay nhé!"
                ),
                "sources": []
            }

        if not self._kb_entries:
            self.reload_knowledge_base()

        q_lower = question.lower()
        is_build_query = any(k in q_lower for k in ["build pc", "cấu hình", "dàn pc", "lắp máy", "lắp pc", "ngân sách", "triệu", "tr "])
        if is_build_query:
            build = recommend_build(question)
            if build:
                return {
                    "answer": self._format_build_response(question, build),
                    "sources": [product.id for product in build["products"]],
                }

        references = self._store.search(question, limit=4)
        context = "\n\n---\n\n".join([doc.text for doc in references])
        response = await self._generate_response(question, context)
        return {"answer": response, "sources": [doc.id for doc in references]}

    async def stream_answer(
        self,
        question: str,
        session_id: str | None = None,
        user_id: str | None = None,
        image: str | None = None
    ) -> AsyncGenerator[str, None]:
        response = await self.ask(question, session_id=session_id, user_id=user_id, image=image)
        answer = response["answer"]
        # Trả nguyên khối câu trả lời thay vì cắt từng 32 ký tự (tránh React re-render bảng Markdown hàng trăm lần gây giật từng dòng)
        if answer:
            yield answer

    async def analyze_image(self, image: str, question: str | None = None) -> dict:
        if settings.ai_advisor_url:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(
                        f"{settings.ai_advisor_url.rstrip('/')}/api/v1/vision/analyze",
                        json={"image_base64": image, "user_question": question}
                    )
                    if resp.status_code == 200:
                        return resp.json()
            except Exception as e:
                return {"status": "error", "error": str(e)}
        return {"status": "error", "error": "Dịch vụ AI Advisor hiện chưa sẵn sàng"}

    async def _generate_response(self, question: str, context: str) -> str:
        inventory_context = self._inventory_summary(question)
        if context:
            parts = [
                "Dạ em chào anh/chị ạ! Em xin phép gửi thông tin giải đáp từ LaptopAI như sau nhé ạ:\n",
                context,
            ]
            if inventory_context:
                parts.append(inventory_context)
            parts.append("Dạ anh/chị có thể cho em biết thêm mức ngân sách dự kiến hoặc nhu cầu cụ thể để em hỗ trợ tư vấn chi tiết hơn cho mình nhé ạ!")
            return "\n\n".join(parts)

        if inventory_context:
            return (
                f"Dạ em chào anh/chị ạ! Hiện tại LaptopAI có một số sản phẩm và linh kiện rất phù hợp trong kho:\n\n{inventory_context}\n\n"
                "Anh/chị có thể chia sẻ thêm cho em về mức ngân sách dự kiến hoặc nhu cầu sử dụng (gaming, đồ họa, văn phòng) để em hỗ trợ tối ưu nhất cho mình nhé ạ!"
            )

        return (
            "Dạ em chào anh/chị ạ! LaptopAI luôn sẵn sàng hỗ trợ anh/chị tư vấn cấu hình ráp máy tính PC theo ngân sách, "
            "kiểm tra tương thích linh kiện, giải đáp chính sách bảo hành 1 đổi 1 trong 30 ngày (bảo hành 24-36 tháng chính hãng), "
            "vệ sinh tra keo tản nhiệt miễn phí trọn đời, cũng như hỗ trợ trả góp 0% và thanh toán VietQR SePay tiện lợi.\n\n"
            "Anh/chị vui lòng chia sẻ thêm cho em về nhu cầu sử dụng hoặc mức ngân sách dự kiến để em hỗ trợ mình ngay nhé ạ!"
        )

    def _inventory_summary(self, question: str) -> str:
        q_low = question.lower()
        if any(k in q_low for k in ("pc", "cấu hình", "laptop", "rtx", "cpu", "ram", "ssd", "giá", "kho", "hàng")):
            # Lọc các sản phẩm còn hàng thực tế trong kho
            in_stock_prods = [p for p in store.list_products(None, None) if getattr(p, "stock", 0) > 0][:5]
            lines = [
                f"- **#{product.id} {product.name}** — Giá: `{int(round(product.price)):,} ₫` *(🟢 Còn {product.stock} sản phẩm)*"
                for product in in_stock_prods
            ]
            return "\n**Sản phẩm nổi bật sẵn kho:**\n" + "\n".join(lines)
        return ""

    def _format_build_response(self, question: str, build: dict) -> str:
        total_p = int(round(float(build.get("total_price") or 0)))
        lines = [
            f"### 💡 Gợi ý cấu hình đề xuất: {build.get('name', 'Cấu hình tiêu chuẩn')}",
            f"**Tổng giá tham khảo:** {total_p:,} ₫",
            "",
            "| Hạng mục | Sản phẩm | Đơn giá | Tình trạng kho |",
            "|---|---|---:|:---:|",
        ]
        for product in build.get("products", []):
            comp_name = (product.component_type or product.category or "Linh kiện").upper()
            price_val = int(round(float(product.price or 0)))
            stk = getattr(product, "stock", 0)
            stk_str = f"🟢 Còn {stk}" if stk > 0 else "🔴 Hết hàng"
            lines.append(
                f"| {comp_name} | [{product.name}](/products/{product.id}) (#{product.id}) | {price_val:,} ₫ | {stk_str} |"
            )
        lines.append("")
        lines.append("**Ghi chú tương thích:**")
        warnings = build.get("compatibility", {}).get("warnings", [])
        if warnings:
            lines.extend(f"- {warning}" for warning in warnings)
        else:
            lines.append("- Cấu hình tương thích tốt và đã được cân bằng theo công suất nguồn.")
        lines.append("")
        lines.append("Bạn có muốn điều chỉnh thêm theo nhu cầu gaming, làm việc đồ họa hay dung lượng lưu trữ không ạ?")
        return "\n".join(lines)


chat_engine = ChatEngine()
