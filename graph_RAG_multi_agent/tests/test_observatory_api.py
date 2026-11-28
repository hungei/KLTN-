import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from src.agents.langgraph_workflow import run_langgraph_observatory_trace

def test_trace():
    print("Testing run_langgraph_observatory_trace...")
    query = "Cần build PC 25 triệu làm đồ họa 3D render và dựng phim 4K"
    budget = 25000000
    res = run_langgraph_observatory_trace(query, budget)
    print("Trace Status:", res.get("status"))
    print("Workload Label:", res.get("workload_profile", {}).get("workload_label"))
    print("Raw Proposals:", list(res.get("proposals_raw", {}).keys()))
    print("Critic Routing Decision:", res.get("critic_debate", {}).get("route_decision"))
    print("Refinement Triggered:", res.get("critic_debate", {}).get("refinement_triggered"))
    print("Winner:", res.get("winner", {}).get("strategy"))
    print("Diffs count:", {k: len(v) for k, v in res.get("component_diffs", {}).items()})
    assert res.get("status") == "success"
    print("✅ Observatory trace works 100% cleanly!")

if __name__ == "__main__":
    test_trace()
