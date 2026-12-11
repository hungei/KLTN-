#!/usr/bin/env bash
set -e

APP_DIR="/var/www/kltn"

echo "=========================================================="
echo "  CAI DAT & TRIEN KHAI TU DONG HE THONG KLTN LEN VPS"
echo "=========================================================="

# 1. Tao Swap 4GB neu chua co (chong tran RAM)
if [ ! -f /swapfile ]; then
  echo "[1/7] Tao 4GB Swap..."
  fallocate -l 4G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# 2. Cai dat cac goi he thong
echo "[2/7] Cai dat Nginx, Python, Node.js 20, PM2..."
apt-get update -y
apt-get install -y git nginx python3-pip python3-venv curl gnupg

if ! command -v node >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
  apt-get install -y nodejs
fi

if ! command -v pm2 >/dev/null 2>&1; then
  npm install -g pm2
fi

# 3. Cai dat MongoDB Community neu chua co
if ! command -v mongod >/dev/null 2>&1; then
  echo "[3/7] Cai dat MongoDB 7.0..."
  curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc | gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg --dearmor --yes
  UBUNTU_CODENAME=$(lsb_release -cs)
  if [ "$UBUNTU_CODENAME" = "noble" ]; then UBUNTU_CODENAME="jammy"; fi
  echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg ] https://repo.mongodb.org/apt/ubuntu ${UBUNTU_CODENAME}/mongodb-org/7.0 multiverse" > /etc/apt/sources.list.d/mongodb-org-7.0.list
  apt-get update -y
  apt-get install -y mongodb-org
  systemctl enable mongod
  systemctl start mongod
else
  echo "[3/7] MongoDB da duoc cai dat."
  systemctl start mongod || true
fi

# 3b. Cai dat PostgreSQL (15 bang ERD) neu chua co
if ! command -v psql >/dev/null 2>&1; then
  echo "[3b/7] Cai dat PostgreSQL..."
  DEBIAN_FRONTEND=noninteractive apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq postgresql postgresql-contrib
fi
systemctl enable --now postgresql || true
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname = 'techshop'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE ROLE techshop LOGIN PASSWORD 'techshop';"
sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname = 'techshop'" | grep -q 1 || \
  sudo -u postgres psql -c "CREATE DATABASE techshop OWNER techshop;"
sudo -u postgres psql -d techshop -c "GRANT ALL PRIVILEGES ON SCHEMA public TO techshop;" >/dev/null 2>&1 || true

# 4. Cai dat moi truong Python cho Backend Store (5000) & AI Advisor (8000)
echo "[4/7] Cai dat thu vien Python..."
cd "$APP_DIR/KLTN_final/server"
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

cd "$APP_DIR/graph_RAG_multi_agent"
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

# 5. Build Frontend React + 3D PC Builder
echo "[5/7] Build Frontend (VITE_API_URL=/api)..."
cd "$APP_DIR/KLTN_final/client"
npm install
VITE_API_URL=/api npm run build

# 6. Khoi chay 2 dich vu Backend bang PM2
echo "[6/7] Khoi dong Backend API (5000) & AI Advisor (8000) qua PM2..."
pm2 delete ai-advisor store-api 2>/dev/null || true

cd "$APP_DIR/graph_RAG_multi_agent"
pm2 start "$APP_DIR/graph_RAG_multi_agent/venv/bin/python" --interpreter none --name ai-advisor -- -m uvicorn src.main:app --host 127.0.0.1 --port 8000

cd "$APP_DIR/KLTN_final/server"
pm2 start "$APP_DIR/KLTN_final/server/venv/bin/python" --interpreter none --name store-api -- -m uvicorn app.main:app --host 127.0.0.1 --port 5000

pm2 save
pm2 startup systemd -u root --hp /root || true

# 7. Cau hinh Nginx & Tuong lua
echo "[7/7] Cau hinh Nginx Reverse Proxy (Cong 80)..."
cp "$APP_DIR/deploy/nginx_kltn.conf" /etc/nginx/sites-available/kltn
ln -sf /etc/nginx/sites-available/kltn /etc/nginx/sites-enabled/kltn
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl restart nginx

if command -v ufw >/dev/null 2>&1; then
  ufw allow 26266/tcp || true
  ufw allow 22/tcp || true
  ufw allow 80/tcp || true
  ufw allow 443/tcp || true
fi

echo "=========================================================="
echo "  HOAN TAT! Truy cap website tai: http://103.161.17.60"
echo "  Kiem tra trang thai server: pm2 status"
echo "  Xem log: pm2 logs"
echo "=========================================================="
