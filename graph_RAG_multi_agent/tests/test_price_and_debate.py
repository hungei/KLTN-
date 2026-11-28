import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from src.agents.langgraph_workflow import run_langgraph_observatory_trace

def verify():
    query = "Cần build PC 20 triệu chơi game 2K mượt mà"
    res = run_langgraph_observatory_trace(query, 0)

    budget = res["budget_vnd"]
    winner_price = res["winner"]["total_price"]
    savings = res["winner"]["savings"]
    transcript = res.get("debate_transcript", [])

    print(f"Budget parsed: {budget:,} VND")
    print(f"Winner price: {winner_price:,} VND")
    print(f"Calculated savings: {savings:,} VND")
    print(f"Math Check: {budget:,} - {winner_price:,} = {budget - winner_price:,} VND")
    
    assert budget == 20000000, f"Expected 20M, got {budget}"
    assert savings == max(0, budget - winner_price), "Savings mismatch!"
    assert len(transcript) == 4, f"Expected 4 debate turns, got {len(transcript)}"

    print("\n--- DEBATE TRANSCRIPT TURNS ---")
    for t in transcript:
        print(f"[{t['turn']}] {t['avatar_badge']} ({t['agent_name']})")
        print("Speech snippet:", t["speech"][:140] + "...\n")

    print("🎉 ALL PRICE AND DEBATE VERIFICATION CHECKS PASSED!")

if __name__ == "__main__":
    verify()
