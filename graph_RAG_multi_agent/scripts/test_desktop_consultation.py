import sys
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.services.store_knowledge import classify_user_intent
from src.agents.langgraph_workflow import run_hybrid_orchestrator

def test_queries():
    test_cases = [
        "Tư vấn cho mình bộ PC lắp sẵn tầm 15 triệu",
        "Có máy tính để bàn văn phòng nào tầm 10-15 triệu không?",
        "Tư vấn dàn PC gaming lắp sẵn tầm 25 triệu",
        "PC HP Pro Tower 280 G9 giá bao nhiêu?",
    ]
    
    print("=" * 70)
    print("KIỂM TRA TƯ VẤN VÀ ĐỀ XUẤT MÁY TÍNH ĐỂ BÀN / PC LẮP SẴN (DESKTOP PC)")
    print("=" * 70)

    for idx, query in enumerate(test_cases, 1):
        print(f"\n--- [TEST {idx}] Query: '{query}' ---")
        intent = classify_user_intent(query)
        print(f"👉 Classified Intent: {intent}")
        
        # Test Orchestrator execution
        try:
            result = run_hybrid_orchestrator(
                user_query=query,
                session_id=f"test_session_{idx}"
            )
            print(f"✅ Routed Intent: {result.get('intent')}")
            print(f"✅ Execution Route: {result.get('execution_route')}")
            answer = result.get('answer', '')
            print(f"✅ Answer preview (first 500 chars):\n{answer[:500]}...\n")
        except Exception as e:
            print(f"❌ Error during execution: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_queries()
