-- ============================================================================
-- LAPTOPAI — SEPAY PAYMENT & TRANSACTION SCHEMA EXTENSION (PostgreSQL 16)
-- Tương thích ngược 100% với bảng orders hiện tại
-- ============================================================================

-- 1. Bổ sung các cột quản lý thanh toán vào bảng orders (nếu chưa có)
ALTER TABLE orders ADD COLUMN IF NOT EXISTS payment_code VARCHAR(50) UNIQUE;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS payment_status VARCHAR(30) DEFAULT 'unpaid';
ALTER TABLE orders ADD COLUMN IF NOT EXISTS paid_amount NUMERIC(20,2) DEFAULT 0;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS paid_at TIMESTAMP NULL;

-- 2. Bảng lưu trữ giao dịch SePay (sepay_transactions)
-- Ràng buộc UNIQUE(sepay_id) đảm bảo chống ghi nhận trùng giao dịch (Idempotency)
CREATE TABLE IF NOT EXISTS sepay_transactions (
    id SERIAL PRIMARY KEY,
    sepay_id BIGINT UNIQUE NOT NULL,
    gateway VARCHAR(100) NOT NULL DEFAULT '',
    transaction_date VARCHAR(50) NOT NULL DEFAULT '',
    account_number VARCHAR(50) NOT NULL DEFAULT '',
    sub_account VARCHAR(50) DEFAULT '',
    transfer_type VARCHAR(10) NOT NULL DEFAULT 'in',
    transfer_amount NUMERIC(20,2) NOT NULL DEFAULT 0,
    accumulated NUMERIC(20,2) DEFAULT 0,
    code VARCHAR(100) DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    reference_code VARCHAR(100) DEFAULT '',
    description TEXT DEFAULT '',
    order_id INT NULL REFERENCES orders(id) ON DELETE SET NULL,
    payment_code VARCHAR(50) DEFAULT '',
    required_amount NUMERIC(20,2) DEFAULT 0,
    received_amount NUMERIC(20,2) DEFAULT 0,
    verification_status VARCHAR(40) NOT NULL DEFAULT 'pending',
    status_note TEXT DEFAULT '',
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    resolved_by VARCHAR(150) NULL,
    resolved_at TIMESTAMP NULL,
    resolution_note TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_sepay_tx_order_id ON sepay_transactions(order_id);
CREATE INDEX IF NOT EXISTS idx_sepay_tx_payment_code ON sepay_transactions(payment_code);
CREATE INDEX IF NOT EXISTS idx_sepay_tx_status ON sepay_transactions(verification_status);

-- 3. Bảng lịch sử xử lý & kiểm toán thanh toán (payment_audit_logs)
CREATE TABLE IF NOT EXISTS payment_audit_logs (
    id SERIAL PRIMARY KEY,
    event_type VARCHAR(60) NOT NULL,
    sepay_id BIGINT NULL,
    order_id INT NULL,
    actor VARCHAR(120) NOT NULL DEFAULT 'system',
    action VARCHAR(120) NOT NULL,
    reason TEXT DEFAULT '',
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_payment_audit_order ON payment_audit_logs(order_id);
