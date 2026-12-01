import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.main import chat_with_multi_agent
from src.api.schemas import ChatRequest
from src.agents.memory import agent_memory

async def main():
    print("=== Testing Email Quote Feature ===")
    session_id = "test_email_session_999"

    # Scenario 1: User asks to send email quote when session has no components yet
    print("\n--- 1. Testing email quote with empty session components ---")
    req1 = ChatRequest(
        user_question="Gửi báo giá cấu hình vào email techshop.buyer@gmail.com giúp tôi",
        session_id=session_id
    )
    res1 = await chat_with_multi_agent(req1)
    print("Route:", res1.metadata.get("execution_route"))
    print("Answer:\n", res1.answer)
    assert any(phrase in res1.answer.lower() for phrase in ["chưa lưu cấu hình", "chưa có cấu hình", "chưa chốt cấu hình", "chưa chốt", "chưa chọn"])
    print("✓ Scenario 1 PASSED: Correctly prompts user for budget/needs when no components in memory.")

    # Scenario 2: User asks to send email without providing email address
    print("\n--- 2. Testing email quote without email address ---")
    req2 = ChatRequest(
        user_question="Gửi báo giá cấu hình qua email cho tôi",
        session_id=session_id
    )
    res2 = await chat_with_multi_agent(req2)
    print("Route:", res2.metadata.get("execution_route"))
    print("Answer:\n", res2.answer)
    assert "vui lòng cung cấp địa chỉ email" in res2.answer.lower()
    print("✓ Scenario 2 PASSED: Correctly requests email address.")

    # Scenario 3: User has components in session and provides valid email address
    print("\n--- 3. Testing email quote with components in session memory ---")
    # Simulate components saved in memory from consultation
    mock_components = [
        {"name": "CPU Intel Core i5-12400F", "category": "CPU", "price_vnd": 2890000},
        {"name": "Mainboard MSI B760M BOMBER WIFI", "category": "Mainboard", "price_vnd": 2390000},
        {"name": "RAM Corsair Vengeance LPX 16GB (2x8GB) DDR4 3200MHz", "category": "RAM", "price_vnd": 1150000},
        {"name": "VGA ASUS Dual GeForce RTX 4060 EVO 8GB", "category": "GPU", "price_vnd": 7990000},
        {"name": "SSD Kingston NV2 500GB PCIe 4.0 NVMe", "category": "Storage", "price_vnd": 990000},
        {"name": "Nguồn Corsair CV650 650W 80 Plus Bronze", "category": "PSU", "price_vnd": 1390000},
        {"name": "Vỏ Case Xigmatek NYX 3F", "category": "Case", "price_vnd": 650000},
        {"name": "Tản nhiệt khí Thermalright Assassin X 120 Refined SE", "category": "Cooler", "price_vnd": 390000}
    ]
    agent_memory.update_build_context(session_id, {"recent_components": mock_components})

    req3 = ChatRequest(
        user_question="Gửi báo giá cấu hình này vào email khachhang.techshop@gmail.com giúp tôi nhé",
        session_id=session_id
    )
    res3 = await chat_with_multi_agent(req3)
    print("Route:", res3.metadata.get("execution_route"))
    print("Answer:\n", res3.answer)
    assert "đã gửi" in res3.answer.lower() and "báo giá" in res3.answer.lower()
    assert "khachhang.techshop@gmail.com" in res3.answer

    # Verify preview file created
    scratch_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scratch", "last_sent_quote.html")
    assert os.path.exists(scratch_file), "Preview quote HTML file must exist"
    print(f"✓ Preview HTML verified at: {scratch_file}")
    print("✓ Scenario 3 PASSED: Successfully generated and sent email quote!")

    print("\n🎉 ALL EMAIL TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(main())
