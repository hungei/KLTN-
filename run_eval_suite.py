import json
import time
import requests
import os

API_URL = "http://127.0.0.1:8000/api/v1/chat"

with open("all_test_questions.json", encoding="utf-8") as f:
    all_questions = json.load(f)

def run_query(prompt, session_id):
    t0 = time.time()
    try:
        resp = requests.post(
            API_URL,
            json={"user_question": prompt, "session_id": session_id},
            timeout=90
        )
        duration = round(time.time() - t0, 2)
        if resp.status_code == 200:
            data = resp.json()
            meta = data.get("metadata", {})
            intent = meta.get("intent") or meta.get("execution_route") or "unknown"
            ans = data.get("answer", "")
            return {
                "success": True,
                "intent": intent,
                "duration": duration,
                "answer": ans
            }
        else:
            return {
                "success": False,
                "intent": f"HTTP_{resp.status_code}",
                "duration": duration,
                "answer": resp.text[:200]
            }
    except Exception as e:
        return {
            "success": False,
            "intent": "EXCEPTION",
            "duration": round(time.time() - t0, 2),
            "answer": str(e)
        }

results = []

print("=== STARTING FULL TEST SUITE (SECTIONS 1 TO 7) ===")

for q in all_questions:
    stt = q["stt"]
    prompt = q["prompt"].strip('"')
    label = q["label"]
    expected = q["expected"]
    
    # Session handling
    if stt.startswith("7.1") or stt.startswith("7.2") or stt.startswith("7.3") or stt.startswith("7.4"):
        session_id = "session_multi_turn_7_1_to_4"
    elif stt.startswith("7.5"):
        # Setup context for 7.5
        setup_session = "session_multi_turn_7_5"
        print(f" -> Setting up context for 7.5 (Build 25M)...")
        run_query("Build PC 25 triệu chơi game AAA", setup_session)
        session_id = setup_session
    elif stt.startswith("7.6"):
        # Setup context for 7.6
        setup_session = "session_multi_turn_7_6"
        print(f" -> Setting up context for 7.6 (Build 20M)...")
        run_query("Tư vấn cấu hình PC gaming 20 triệu", setup_session)
        session_id = setup_session
    elif stt.startswith("7.7"):
        session_id = "session_multi_turn_7_7"
    else:
        session_id = f"session_test_{stt}"

    print(f"\n[{stt}] ({label}): {prompt}")
    res = run_query(prompt, session_id)
    intent = res["intent"]
    dur = res["duration"]
    ans = res["answer"]
    
    # Check tone indicators: soft opening, greeting, respectful pronouns
    ans_low = ans.lower()
    has_polite = any(w in ans_low for w in ["dạ", "chào bạn", "bạn", "nhé", "ạ", "giúp bạn", "rất vui", "chúc bạn", "cảm ơn"])
    has_harsh = any(w in ans for w in ["CRITICAL", "LỖI NGHIÊM TRỌNG", "CẤM", "BẮT BUỘC KHÔNG"])
    
    record = {
        "stt": stt,
        "label": label,
        "prompt": prompt,
        "expected": expected,
        "actual_intent": intent,
        "duration": dur,
        "answer_snippet": ans[:300].replace("\n", " "),
        "full_answer": ans,
        "tone_polite": has_polite,
        "tone_harsh": has_harsh
    }
    results.append(record)
    print(f" -> Intent: {intent} | Duration: {dur}s | Polite: {has_polite}")
    print(f" -> Snippet: {ans[:180].replace(chr(10), ' ')}...")

with open("eval_results_full.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"\n=== FINISHED FULL SUITE: {len(results)}/55 questions tested. Results saved to eval_results_full.json ===")
