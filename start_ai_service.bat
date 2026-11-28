@echo off
title AI Multi-Agent Service (Port 8000)
cd /d "D:\KLTN\graph_RAG_multi_agent"
echo ===================================================
echo Starting GraphRAG Multi-Agent Advisor (Port 8000)...
echo ===================================================
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload
pause
