#!/usr/bin/env bash
set -e

APP_DIR="/var/www/kltn"
cd "$APP_DIR"

echo "=========================================================="
echo "  CAP NHAT & DONG BO HE THONG KLTN TREN VPS (ZERO-DRIFT)"
echo "=========================================================="

# 1. Cap nhat thu vien Python cho Store API (5000)
echo "[1/5] Cap nhat Python dependencies (Store API)..."
cd "$APP_DIR/KLTN_final/server"
if [ ! -d "venv" ]; then
  python3 -m venv venv
fi
./venv/bin/pip install -q -r requirements.txt

# 2. Cap nhat thu vien Python cho AI Advisor (8000)
echo "[2/5] Cap nhat Python dependencies (AI Advisor)..."
cd "$APP_DIR/graph_RAG_multi_agent"
if [ ! -d "venv" ]; then
  python3 -m venv venv
fi
./venv/bin/pip install -q -r requirements.txt

# 3. Build lai Frontend React + 3D PC Builder
echo "[3/5] Build Frontend (VITE_API_URL=/api)..."
cd "$APP_DIR/KLTN_final"
if [ ! -d "node_modules/@rollup/rollup-linux-x64-gnu" ] && [ ! -d "client/node_modules/@rollup/rollup-linux-x64-gnu" ]; then
  echo "  -> Phat hien thieu @rollup/rollup-linux-x64-gnu, dang cai lai node_modules chuan Linux..."
  rm -rf node_modules client/node_modules package-lock.json client/package-lock.json
  npm install --no-audit --include=optional --legacy-peer-deps
fi
VITE_API_URL=/api npm --workspace=client run build

# 4. Dong bo cau hinh Nginx va kiem tra cu phap
echo "[4/5] Cap nhat Nginx reverse proxy..."
if [ -f "$APP_DIR/deploy/nginx_kltn.conf" ]; then
  cp "$APP_DIR/deploy/nginx_kltn.conf" /etc/nginx/sites-available/kltn
  ln -sf /etc/nginx/sites-available/kltn /etc/nginx/sites-enabled/kltn
  nginx -t
  systemctl reload nginx
fi

# 4b. Dam bao PostgreSQL (15 bang ERD) duoc cai dat va cau hinh POSTGRES_URL cho Store API
echo "[4b/5] Kiem tra & kich hoat PostgreSQL (techshop)..."
if ! command -v psql >/dev/null 2>&1; then
  DEBIAN_FRONTEND=noninteractive apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq postgresql postgresql-contrib
fi
systemctl enable --now postgresql || true
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname = 'techshop'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE ROLE techshop LOGIN PASSWORD 'techshop';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname = 'techshop'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE DATABASE techshop OWNER techshop;"
sudo -u postgres psql -d techshop -c "GRANT ALL PRIVILEGES ON SCHEMA public TO techshop;" >/dev/null 2>&1 || true

STORE_ENV="$APP_DIR/KLTN_final/server/.env"
touch "$STORE_ENV"
if ! grep -q "^POSTGRES_URL=" "$STORE_ENV"; then
  echo "POSTGRES_URL=postgresql+asyncpg://techshop:techshop@127.0.0.1:5432/techshop" >> "$STORE_ENV"
fi
if ! grep -q "^MONGO_URL=" "$STORE_ENV"; then
  echo "MONGO_URL=mongodb://127.0.0.1:27017" >> "$STORE_ENV"
fi

AI_ENV="$APP_DIR/graph_RAG_multi_agent/.env"
touch "$AI_ENV"
if ! grep -q "^MONGO_URI=" "$AI_ENV"; then
  echo "MONGO_URI=mongodb://127.0.0.1:27017" >> "$AI_ENV"
fi

# 5. Khoi dong lai PM2 services va kiem tra Health Check
echo "[5/5] Restart PM2 services (ai-advisor & store-api)..."
if pm2 describe ai-advisor >/dev/null 2>&1; then
  pm2 restart ai-advisor --update-env
else
  cd "$APP_DIR/graph_RAG_multi_agent"
  pm2 start "$APP_DIR/graph_RAG_multi_agent/venv/bin/python" --interpreter none --name ai-advisor -- -m uvicorn src.main:app --host 127.0.0.1 --port 8000
fi

if pm2 describe store-api >/dev/null 2>&1; then
  pm2 restart store-api --update-env
else
  cd "$APP_DIR/KLTN_final/server"
  pm2 start "$APP_DIR/KLTN_final/server/venv/bin/python" --interpreter none --name store-api -- -m uvicorn app.main:app --host 127.0.0.1 --port 5000
fi

pm2 save

echo "Kiem tra Health Check cuc bo..."
sleep 5
curl -fsS http://127.0.0.1:8000/health && echo " -> AI Advisor OK"
curl -fsS http://127.0.0.1:5000/health || curl -fsS http://127.0.0.1:5000/docs >/dev/null && echo " -> Store API OK"
sudo -u postgres psql -d techshop -tc "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null | xargs -I{} echo " -> PostgreSQL tables active: {}" || true

echo "=========================================================="
echo "  DONG BO VPS HOAN TAT THANH CONG!"
echo "=========================================================="
