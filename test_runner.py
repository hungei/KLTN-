import json
import time
import requests

with open("all_test_questions.json", encoding="utf-8") as f:
    all_questions = json.load(f)

def run_tests_for_section(section_prefix, session_prefix="test"):
    subset = [q for q in all_questions if q["stt"].startswith(section_prefix)]
    results = []
    print(f"\n--- Running Section {section_prefix} ({len(subset)} questions) ---")
    for item in subset:
        stt = item["stt"]
        prompt = item["prompt"].strip('"')
        expected = item["expected"]
        label = item["label"]
        print(f"\n[{stt}] {label}: {prompt}")
        
        t0 = time.time()
        try:
            resp = requests.post(
                "http://127.0.0.1:8000/api/v1/chat",
                json={
                    "user_question": prompt,
                    "session_id": f"{session_prefix}_{stt}"
                },
                timeout=90
            )
            duration = round(time.time() - t0, 2)
            if resp.status_code == 200:
                data = resp.json()
                meta = data.get("metadata", {})
                intent = meta.get("intent") or meta.get("execution_route") or "unknown"
                ans = data.get("answer", "")
                results.append({
                    "stt": stt,
                    "label": label,
                    "prompt": prompt,
                    "expected": expected,
                    "actual_intent": intent,
                    "duration": duration,
                    "answer": ans
                })
                print(f" -> Intent: {intent} ({duration}s)")
                print(f" -> Answer snippet: {ans[:200].replace(chr(10), ' ')}...")
            else:
                print(f" -> HTTP Error {resp.status_code}: {resp.text[:150]}")
        except Exception as e:
            print(f" -> Exception: {e}")
            
    with open(f"eval_section_{section_prefix}.json", "w", encoding="utf-8") as out:
        json.dump(results, out, ensure_ascii=False, indent=2)
    return results

if __name__ == "__main__":
    import sys
    sec = sys.argv[1] if len(sys.argv) > 1 else "1."
    run_tests_for_section(sec)
