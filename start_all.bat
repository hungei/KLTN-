@echo off
title Launcher - Do An Khoa Luan Tot Nghiep LaptopAI
echo ===================================================
echo DANG KHOI DONG TOAN BO HE THONG DO AN KHOA LUAN
echo ===================================================

echo [1/2] Khoi dong Microservice AI Advisor (Port 8000)...
start "AI Multi-Agent Advisor (Port 8000)" cmd /k "cd /d D:\KLTN\graph_RAG_multi_agent && python -m uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo [2/2] Khoi dong Fullstack Web (Backend 5000 + Frontend 5173)...
start "Web Fullstack System (Port 5000 & 5173)" cmd /k "cd /d D:\KLTN\KLTN_final && npm run dev"

echo.
echo ===================================================
echo HE THONG DA DUOC KHOI DONG THANH CONG!
echo - Frontend Website:     http://localhost:5173
echo - Backend API Store:     http://localhost:5000/docs
echo - AI Multi-Agent API:    http://localhost:8000/docs
echo - AI Observatory Admin:  http://localhost:5173/admin/ai-observatory
echo - Neo4j Browser:         http://localhost:7474 (Bolt: port 7687)
echo ===================================================
pause
