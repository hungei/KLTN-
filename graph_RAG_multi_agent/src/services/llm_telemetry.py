"""
llm_telemetry.py — Real-Time Groq LPU Inference Telemetry Recorder
==================================================================
Ghi nhận 100% số liệu thật trả về trực tiếp từ `usage` object của Groq Cloud API
(prompt_tokens, completion_tokens, total_tokens, prompt_time, completion_time,
queue_time, total_time, throughput tokens/s, model & sampler params) để hiển thị
trên trang Admin AI Observatory.
"""
from __future__ import annotations

import threading
from collections import deque
from datetime import datetime
from typing import Any, Deque, Dict, List, Optional

_LOCK = threading.Lock()
_RECENT_CALLS: Deque[Dict[str, Any]] = deque(maxlen=40)

MODEL_CONTEXT_LENGTHS: Dict[str, int] = {
    "openai/gpt-oss-120b": 131072,
    "openai/gpt-oss-20b": 131072,
    "llama-3.3-70b-versatile": 131072,
    "llama-3.1-8b-instant": 131072,
    "qwen/qwen3-32b": 131072,
}


def record_groq_usage(
    stage: str,
    model: str,
    usage: Optional[Dict[str, Any]],
    temperature: float = 0.0,
    max_tokens: int = 500,
    reasoning_effort: Optional[str] = None,
    wall_ms: float = 0.0,
) -> None:
    if not isinstance(usage, dict):
        return
    p_tok = int(usage.get("prompt_tokens") or 0)
    c_tok = int(usage.get("completion_tokens") or 0)
    t_tok = int(usage.get("total_tokens") or (p_tok + c_tok))

    p_time_s = float(usage.get("prompt_time") or 0.0)
    c_time_s = float(usage.get("completion_time") or 0.0)
    q_time_s = float(usage.get("queue_time") or 0.0)
    t_time_s = float(usage.get("total_time") or (p_time_s + c_time_s))

    p_ms = round(p_time_s * 1000.0, 2)
    c_ms = round(c_time_s * 1000.0, 2)
    q_ms = round(q_time_s * 1000.0, 2)
    t_ms = round(t_time_s * 1000.0, 2) if t_time_s > 0 else round(wall_ms, 2)

    p_tps = round(p_tok / p_time_s, 2) if p_time_s > 0 else 0.0
    c_tps = round(c_tok / c_time_s, 2) if c_time_s > 0 else 0.0

    entry = {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "stage": stage,
        "provider": "Groq LPU Cloud",
        "model": model,
        "contextLength": MODEL_CONTEXT_LENGTHS.get(model, 131072),
        "temperature": temperature,
        "maxTokens": max_tokens,
        "reasoningEffort": reasoning_effort or "default",
        "promptTokens": p_tok,
        "completionTokens": c_tok,
        "totalTokens": t_tok,
        "promptEvalMs": p_ms,
        "promptTokensPerSec": p_tps,
        "evalMs": c_ms,
        "evalTokensPerSec": c_tps,
        "queueMs": q_ms,
        "totalMs": t_ms,
        "wallMs": round(wall_ms, 2),
    }
    with _LOCK:
        _RECENT_CALLS.appendleft(entry)


def get_telemetry_summary() -> Dict[str, Any]:
    with _LOCK:
        items: List[Dict[str, Any]] = list(_RECENT_CALLS)

    total_calls = len(items)
    if total_calls == 0:
        return {
            "provider": "Groq LPU Cloud",
            "activeModels": [
                {"role": "Semantic Router & Safety", "model": "openai/gpt-oss-120b", "contextLength": 131072, "temperature": 0.0, "reasoningEffort": "low"},
                {"role": "Fast Synthesizer & Auditor", "model": "openai/gpt-oss-20b", "contextLength": 131072, "temperature": 0.2, "reasoningEffort": "low"},
            ],
            "totalCalls": 0,
            "avgPromptTokens": 0,
            "avgCompletionTokens": 0,
            "avgPromptEvalMs": 0.0,
            "avgEvalMs": 0.0,
            "avgEvalTokensPerSec": 0.0,
            "avgPromptTokensPerSec": 0.0,
            "avgTotalMs": 0.0,
            "latest": None,
            "recentCalls": [],
        }

    avg_p_tok = round(sum(x["promptTokens"] for x in items) / total_calls)
    avg_c_tok = round(sum(x["completionTokens"] for x in items) / total_calls)
    avg_p_ms = round(sum(x["promptEvalMs"] for x in items) / total_calls, 2)
    avg_c_ms = round(sum(x["evalMs"] for x in items) / total_calls, 2)
    valid_c_tps = [x["evalTokensPerSec"] for x in items if x["evalTokensPerSec"] > 0]
    valid_p_tps = [x["promptTokensPerSec"] for x in items if x["promptTokensPerSec"] > 0]
    avg_c_tps = round(sum(valid_c_tps) / len(valid_c_tps), 2) if valid_c_tps else 0.0
    avg_p_tps = round(sum(valid_p_tps) / len(valid_p_tps), 2) if valid_p_tps else 0.0
    avg_t_ms = round(sum(x["totalMs"] for x in items) / total_calls, 2)

    return {
        "provider": "Groq LPU Cloud",
        "activeModels": [
            {"role": "Semantic Router & Safety", "model": "openai/gpt-oss-120b", "contextLength": 131072, "temperature": 0.0, "reasoningEffort": "low"},
            {"role": "Fast Synthesizer & Auditor", "model": "openai/gpt-oss-20b", "contextLength": 131072, "temperature": 0.2, "reasoningEffort": "low"},
        ],
        "totalCalls": total_calls,
        "avgPromptTokens": avg_p_tok,
        "avgCompletionTokens": avg_c_tok,
        "avgPromptEvalMs": avg_p_ms,
        "avgEvalMs": avg_c_ms,
        "avgEvalTokensPerSec": avg_c_tps,
        "avgPromptTokensPerSec": avg_p_tps,
        "avgTotalMs": avg_t_ms,
        "latest": items[0],
        "recentCalls": items[:12],
    }
