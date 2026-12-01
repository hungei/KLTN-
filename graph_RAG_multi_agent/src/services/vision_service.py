"""
Hardware Vision Service powered by Google Gemini Flash-Lite.
Analyzes uploaded images of PC components (PSU labels, VGA, Motherboards, RAM, Cases, Error screens).
Accurately discriminates between hardware components and non-hardware images (landscapes, people, food, memes).
"""
from __future__ import annotations

import os
import re
import json
import asyncio
from typing import Dict, Any, Optional, Tuple
import httpx
from dotenv import load_dotenv

load_dotenv()

VISION_MODELS = [
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
]
def _get_vision_api_key() -> str:
    return (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()


GEMINI_KEY = _get_vision_api_key()


def clean_base64_image(image_input: str) -> Tuple[str, str]:
    """
    Chuẩn hóa chuỗi base64 và bóc tách mime_type (jpeg, png, webp).
    Hỗ trợ cả chuỗi data URI: 'data:image/png;base64,iVBOR...' hoặc base64 thuần.
    """
    mime_type = "image/jpeg"
    clean_b64 = image_input.strip()

    if clean_b64.startswith("data:") and ";base64," in clean_b64:
        header, data_part = clean_b64.split(";base64,", 1)
        mime_type = header.replace("data:", "").strip()
        clean_b64 = data_part.strip()

    return clean_b64, mime_type


async def analyze_hardware_image(
    image_base64: str,
    user_query: Optional[str] = None,
    timeout_seconds: float = 25.0
) -> Dict[str, Any]:
    """
    Gửi ảnh linh kiện đến Gemini Flash-Lite để nhận diện thông số kỹ thuật.
    Phân loại chính xác giữa linh kiện phần cứng máy tính và ảnh ngoài lề (phong cảnh, người, động vật...).
    """
    api_key = _get_vision_api_key()
    if not api_key:
        return {
            "status": "error",
            "error": "Chưa cấu hình GOOGLE_API_KEY (Google AI Studio AIza...) trong file .env"
        }

    clean_b64, mime_type = clean_base64_image(image_base64)

    prompt = (
        "Bạn là Kỹ sư Chuyên gia Giám định & Thẩm định Phần cứng PC kiêm Kỹ thuật viên Sửa chữa phần cứng hàng đầu của TechShop.\n"
        "Nhiệm vụ của bạn là soi kỹ bức ảnh do khách hàng gửi và trả về DUY NHẤT 1 đối tượng JSON hợp lệ (không kèm văn bản ngoài JSON).\n\n"
        "QUY TẮC PHÂN LOẠI:\n"
        "1. is_hardware = TRUE: Khi bức ảnh chụp:\n"
        "   - Linh kiện máy tính PC (Nguồn PSU, Card đồ họa VGA, Bo mạch chủ Mainboard, CPU, RAM, Ổ cứng SSD/HDD, Vỏ Case, Tản nhiệt, Màn hình Monitor, Bàn phím/Chuột, Thùng máy bên trong).\n"
        "   - Màn hình hiển thị sự cố máy tính / lỗi phần cứng (Màn hình bị sọc dọc/ngang, nứt vỡ/chảy mực panel LCD, màn hình xanh chết chóc BSOD, màn hình đen không lên, rác hình artifact do lỗi VGA, treo logo BIOS, cảnh báo nhiệt độ/quạt...).\n"
        "2. is_hardware = FALSE: NẾU bức ảnh là ảnh phong cảnh, thiên nhiên, đời sống, chụp người, chân dung, động vật, xe cộ, đồ ăn, anime, ảnh chụp màn hình ứng dụng chat/lướt web không liên quan đến sự cố phần cứng.\n\n"
        "HÃY TRẢ VỀ JSON VỚI CẤU TRÚC SAU:\n"
        "{\n"
        '  "is_hardware": true hoặc false,\n'
        '  "image_subject": "Mô tả ngắn gọn về đối tượng chính trong ảnh (ví dụ: Màn hình LCD bị sọc dọc và chảy mực / Card đồ họa RTX 4060 / Tem nguồn Corsair CV650...)",\n'
        '  "detected_type": "PSU | GPU | CPU | Mainboard | RAM | Storage | Case | Cooler | Peripheral | ErrorScreen | NonHardware",\n'
        '  "brand": "Tên thương hiệu nếu có (Corsair, ASUS, MSI, Gigabyte, Intel, AMD...)",\n'
        '  "model_name": "Tên model cụ thể (CV650, TUF RTX 3060 12GB, B760M, i5-12400F...)",\n'
        '  "full_component_name": "Tên chuẩn hóa đầy đủ hoặc tên hiện tượng lỗi (ví dụ: Lỗi sọc màn hình & nứt panel LCD / Nguồn Corsair CV650)",\n'
        '  "specs": {\n'
        '    "wattage": 650,\n'
        '    "certification": "80 Plus Bronze",\n'
        '    "vram": "12GB GDDR6",\n'
        '    "socket": "LGA1700",\n'
        '    "ram_type": "DDR4",\n'
        '    "bus_speed": "3200MHz",\n'
        '    "capacity": "500GB"\n'
        '  },\n'
        '  "detailed_markdown": "Nếu is_hardware=true và là linh kiện: Viết báo cáo thẩm định Markdown đầy đủ gồm (1) Tên linh kiện nhận diện, (2) Thông số kỹ thuật đọc được từ tem/hộp, (3) Đánh giá chuyên môn về hiệu năng và lưu ý. Nếu is_hardware=true và là ErrorScreen (lỗi màn hình/sự cố phần cứng): Viết báo cáo chẩn đoán sự cố Markdown gồm: (1) Hiện tượng lỗi chính xác (sọc panel, nứt kính, chảy mực, ám màu, artifact VGA, BSOD...), (2) Nguyên nhân kỹ thuật chuyên sâu (do va đập nứt panel, đứt cáp COF, lỗi chip T-Con hoặc lỗi VRAM card đồ họa), (3) Hướng dẫn giải pháp kiểm tra & sửa chữa/thay thế thực tế (ví dụ cắm thử màn hình rời, mang đến TechShop thay tấm nền LCD...). Nếu is_hardware=false: Viết lời phản hồi lịch sự bằng tiếng Việt nêu rõ ảnh là phong cảnh/đời sống và hướng dẫn khách chụp ảnh linh kiện hoặc màn hình lỗi.",\n'
        '  "missing_info": "Nếu ảnh bị mờ hoặc che khuất góc tem quan trọng, hãy nêu câu hỏi làm rõ ngắn gọn, ngược lại để null"\n'
        "}"
    )

    if user_query:
        prompt += f"\n\n[LỜI NHẮN ĐI KÈM CỦA KHÁCH HÀNG]: '{user_query}'"

    last_error = None
    for model in VISION_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": clean_b64}}
                ]
            }],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
                "maxOutputTokens": 2048
            }
        }

        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates and "content" in candidates[0]:
                        raw_text = candidates[0]["content"]["parts"][0].get("text", "").strip()
                        
                        try:
                            parsed_json = json.loads(raw_text)
                        except Exception:
                            json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
                            if json_match:
                                parsed_json = json.loads(json_match.group(1))
                            else:
                                parsed_json = json.loads(raw_text.strip())

                        return {
                            "status": "success",
                            "model_used": model,
                            "data": parsed_json,
                            "raw_response": raw_text
                        }
                else:
                    last_error = f"Model {model} returned {resp.status_code}: {resp.text[:200]}"
                    continue
        except Exception as e:
            last_error = f"Error with model {model}: {str(e)}"
            continue

    return {
        "status": "error",
        "error": f"Không thể phân tích ảnh qua Vision API: {last_error}"
    }
