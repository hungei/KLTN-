import os
import sys
import base64
import asyncio

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.main import chat_with_multi_agent
from src.api.schemas import ChatRequest

async def main():
    print("=== Testing Vision Image Routing Fixes ===")

    img_path = r"C:\Users\Admin\.gemini\antigravity\brain\5332072c-2409-4adc-8d17-07c44a601850\.user_uploaded\media_1795505787564_6b3447fb.jpg"
    candidates = [
        img_path,
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "BaoCao_GiaoDien_ChucNang", "screenshots", "01_trang_chu.png")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "KLTN_final", "client", "public", "sepay-bank-qr.png")),
    ]
    found_path = next((p for p in candidates if os.path.exists(p)), None)
    if found_path:
        with open(found_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
    else:
        # Fallback 1x1 valid PNG in-memory if assets are absent on target machine
        b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="

    # 1. Test sending Non-Hardware Image (Landscape / Web UI)
    print("\n--- 1. Testing Non-Hardware Image (Landscape / Web UI) ---")
    req_non_hw = ChatRequest(
        user_question="Xem giúp tôi ảnh này",
        image_base64=b64,
        user_id="test_user_vision"
    )
    res_non_hw = await chat_with_multi_agent(req_non_hw)
    print("Route:", res_non_hw.metadata.get("execution_route"))
    print("Is Hardware:", res_non_hw.metadata.get("is_hardware"))
    print("Answer Preview:\n", res_non_hw.answer[:300])

    assert res_non_hw.metadata.get("is_hardware") is False, "Must recognize non-hardware image"
    assert "bảng báo giá" not in res_non_hw.answer.lower(), "Must NOT generate build quote for non-hardware"
    assert "danh sách sản phẩm" not in res_non_hw.answer.lower(), "Must NOT generate catalog listing"
    print("✓ Test 1 PASSED: Non-hardware image correctly handled without jumping to out-of-scope or build catalog!")

    # 2. Test sending Hardware Component with inspection request (Should NOT generate whole PC build quote)
    print("\n--- 2. Testing Component Assessment (No unsolicited PC build or catalog listing) ---")
    # Simulate a hardware detection response
    from unittest.mock import patch, AsyncMock
    mock_hw_data = {
        "status": "success",
        "data": {
            "is_hardware": True,
            "detected_type": "GPU",
            "brand": "ASUS",
            "model_name": "TUF RTX 3060 12GB",
            "full_component_name": "Card màn hình ASUS TUF Gaming GeForce RTX 3060 12GB",
            "specs": {"vram": "12GB GDDR6", "wattage": "550W khuyến nghị"},
            "detailed_markdown": "### 🔍 KẾT QUẢ THẨM ĐỊNH LINH KIỆN\n- **Tên:** ASUS TUF RTX 3060 12GB\n- **Đánh giá:** Card đồ họa rất tốt cho gaming 1080p/2K."
        }
    }
    with patch("src.services.vision_service.analyze_hardware_image", new_callable=AsyncMock, return_value=mock_hw_data):
        req_comp = ChatRequest(
            user_question="Xem và thẩm định giúp tôi con card này",
            image_base64=b64,
            user_id="test_user_vision"
        )
        res_comp = await chat_with_multi_agent(req_comp)
        print("Route:", res_comp.metadata.get("execution_route"))
        print("Is Hardware:", res_comp.metadata.get("is_hardware"))
        print("Component Detected:", res_comp.metadata.get("component_detected"))
        print("Answer:\n", res_comp.answer)

        assert res_comp.metadata.get("execution_route") == "vision_direct_component_assessment", "Must route directly to component assessment"
        assert res_comp.metadata.get("is_hardware") is True
        assert "ASUS TUF RTX 3060" in res_comp.answer
        assert "bảng báo giá" not in res_comp.answer.lower(), "Must NOT generate unwanted 8-component build quote"
        print("✓ Test 2 PASSED: Hardware component correctly assesses component without unwanted build quotes or product listings!")

    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(main())
