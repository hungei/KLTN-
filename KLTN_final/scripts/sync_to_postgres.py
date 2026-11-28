import json
import os
import subprocess

def main():
    json_path = 'database/runtime_store.json'
    if not os.path.exists(json_path):
        print(f"File {json_path} not found!")
        return

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    sql = []

    # Drop existing tables with CASCADE
    sql.append("""
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS product_images CASCADE;
DROP TABLE IF EXISTS reviews CASCADE;
DROP TABLE IF EXISTS support_tickets CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS coupons CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS roles CASCADE;

-- 1. ROLES TABLE
CREATE TABLE roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL
);

-- 2. CATEGORIES TABLE (Self-referencing parent_id)
CREATE TABLE categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    parent_id INT REFERENCES categories(id) ON DELETE SET NULL
);

-- 3. USERS TABLE (Linked to roles)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'user',
    role_id INT REFERENCES roles(id) ON DELETE SET NULL,
    points INT DEFAULT 0,
    phone VARCHAR(50) DEFAULT '',
    addresses JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. PRODUCTS TABLE (Linked to categories)
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    category_id INT REFERENCES categories(id) ON DELETE SET NULL,
    product_type VARCHAR(50) DEFAULT 'component',
    component_type VARCHAR(50) DEFAULT '',
    price NUMERIC(20,2) DEFAULT 0,
    stock INT DEFAULT 0,
    technical_attributes JSONB DEFAULT '{}'::jsonb,
    estimated_wattage INT DEFAULT 0,
    image_urls JSONB DEFAULT '[]'::jsonb,
    description TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. PRODUCT_IMAGES TABLE (Linked to products)
CREATE TABLE product_images (
    id SERIAL PRIMARY KEY,
    product_id INT REFERENCES products(id) ON DELETE CASCADE,
    image_url TEXT NOT NULL,
    sort_order INT DEFAULT 0
);

-- 6. ORDERS TABLE (Linked to users)
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE CASCADE,
    phone VARCHAR(50) NOT NULL,
    shipping_address TEXT NOT NULL,
    payment_method VARCHAR(50) DEFAULT 'cod',
    status VARCHAR(50) DEFAULT 'pending',
    total_price NUMERIC(20,2) DEFAULT 0,
    coupon_code VARCHAR(50) DEFAULT '',
    discount_amount NUMERIC(20,2) DEFAULT 0,
    points_used INT DEFAULT 0,
    points_earned INT DEFAULT 0,
    note TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. ORDER_ITEMS TABLE (Linked to orders and products)
CREATE TABLE order_items (
    id SERIAL PRIMARY KEY,
    order_id INT REFERENCES orders(id) ON DELETE CASCADE,
    product_id INT REFERENCES products(id) ON DELETE CASCADE,
    product_name VARCHAR(255) DEFAULT '',
    qty INT DEFAULT 1,
    unit_price NUMERIC(20,2) DEFAULT 0
);

-- 8. COUPONS TABLE
CREATE TABLE coupons (
    code VARCHAR(50) PRIMARY KEY,
    discount_percent INT DEFAULT 0,
    min_order NUMERIC(15,2) DEFAULT 0,
    description TEXT DEFAULT '',
    is_active BOOLEAN DEFAULT TRUE
);

-- 9. REVIEWS TABLE (Linked to products and users)
CREATE TABLE reviews (
    id SERIAL PRIMARY KEY,
    product_id INT REFERENCES products(id) ON DELETE CASCADE,
    user_id INT REFERENCES users(id) ON DELETE CASCADE,
    user_name VARCHAR(150) DEFAULT '',
    rating INT DEFAULT 5,
    comment TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 10. SUPPORT_TICKETS TABLE (Linked to users and orders)
CREATE TABLE support_tickets (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE CASCADE,
    user_name VARCHAR(150) DEFAULT '',
    order_id INT REFERENCES orders(id) ON DELETE CASCADE,
    subject VARCHAR(255) DEFAULT '',
    message TEXT DEFAULT '',
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
""")

    # Seed roles & categories
    sql.append("INSERT INTO roles (id, name) VALUES (1, 'admin'), (2, 'user') ON CONFLICT (id) DO NOTHING;")
    sql.append("INSERT INTO categories (id, name, parent_id) VALUES (1, 'Laptop', NULL), (2, 'PC', NULL), (3, 'Linh kiện', NULL) ON CONFLICT (id) DO NOTHING;")

    def escape_sql(val):
        if val is None:
            return 'NULL'
        s = str(val).replace("'", "''")
        return f"'{s}'"

    # Map category string to category_id
    cat_map = {
        'laptop': 1,
        'pc': 2,
        'linhkien': 3,
        'component': 3
    }

    # Users
    for u in data.get('users', []):
        u_id = u['id']
        email = escape_sql(u.get('email', ''))
        pwd = escape_sql(u.get('password', ''))
        name = escape_sql(u.get('full_name', ''))
        role = escape_sql(u.get('role', 'user'))
        role_id = 1 if u.get('role') == 'admin' else 2
        points = u.get('points', 0)
        phone = escape_sql(u.get('phone', ''))
        addr_json = escape_sql(json.dumps(u.get('addresses', [])))
        sql.append(f"INSERT INTO users (id, email, password_hash, full_name, role, role_id, points, phone, addresses) VALUES ({u_id}, {email}, {pwd}, {name}, {role}, {role_id}, {points}, {phone}, {addr_json}::jsonb) ON CONFLICT (id) DO UPDATE SET full_name = EXCLUDED.full_name, phone = EXCLUDED.phone, addresses = EXCLUDED.addresses, role_id = EXCLUDED.role_id;")

    # Products
    for p in data.get('products', []):
        p_id = p['id']
        sku = escape_sql(p.get('sku', f'SKU-{p_id}'))
        name = escape_sql(p.get('name', ''))
        raw_cat = p.get('category', 'linhkien')
        cat = escape_sql(raw_cat)
        cat_id = cat_map.get(raw_cat.lower(), 3)
        ptype = escape_sql(p.get('product_type', 'component'))
        ctype = escape_sql(p.get('component_type', ''))
        price = p.get('price', 0)
        stock = p.get('stock', 0)
        tech = escape_sql(json.dumps(p.get('technical_attributes', {})))
        watt = p.get('estimated_wattage', 0)
        imgs = escape_sql(json.dumps(p.get('image_urls', [])))
        desc = escape_sql(p.get('description', ''))
        sql.append(f"INSERT INTO products (id, sku, name, category, category_id, product_type, component_type, price, stock, technical_attributes, estimated_wattage, image_urls, description) VALUES ({p_id}, {sku}, {name}, {cat}, {cat_id}, {ptype}, {ctype}, {price}, {stock}, {tech}::jsonb, {watt}, {imgs}::jsonb, {desc}) ON CONFLICT (id) DO UPDATE SET stock = EXCLUDED.stock, price = EXCLUDED.price, category_id = EXCLUDED.category_id;")
        for idx, img in enumerate(p.get('image_urls', [])):
            img_esc = escape_sql(img)
            sql.append(f"INSERT INTO product_images (product_id, image_url, sort_order) VALUES ({p_id}, {img_esc}, {idx+1});")

    # Orders
    for o in data.get('orders', []):
        o_id = o['id']
        u_id = o.get('user_id') or 1
        phone = escape_sql(o.get('phone', ''))
        addr = escape_sql(o.get('shipping_address', ''))
        pm = escape_sql(o.get('payment_method', 'cod'))
        st = escape_sql(o.get('status', 'pending'))
        tot = o.get('total_price', 0)
        coupon = escape_sql(o.get('coupon_code', ''))
        disc = o.get('discount_amount', 0)
        pu = o.get('points_used', 0)
        pe = o.get('points_earned', 0)
        note = escape_sql(o.get('note', ''))
        sql.append(f"INSERT INTO orders (id, user_id, phone, shipping_address, payment_method, status, total_price, coupon_code, discount_amount, points_used, points_earned, note) VALUES ({o_id}, {u_id}, {phone}, {addr}, {pm}, {st}, {tot}, {coupon}, {disc}, {pu}, {pe}, {note}) ON CONFLICT (id) DO UPDATE SET status = EXCLUDED.status;")
        for it in o.get('items', []):
            p_id = it.get('product_id') or 1
            p_name = escape_sql(it.get('product_name', ''))
            qty = it.get('qty', 1)
            u_p = it.get('unit_price', 0)
            sql.append(f"INSERT INTO order_items (order_id, product_id, product_name, qty, unit_price) VALUES ({o_id}, {p_id}, {p_name}, {qty}, {u_p});")

    # Coupons
    for c in data.get('coupons', []):
        code = escape_sql(c.get('code', ''))
        dp = c.get('discount_percent', 0)
        mo = c.get('min_order', 0)
        desc = escape_sql(c.get('description', ''))
        sql.append(f"INSERT INTO coupons (code, discount_percent, min_order, description) VALUES ({code}, {dp}, {mo}, {desc}) ON CONFLICT (code) DO NOTHING;")

    # Reviews
    for r in data.get('reviews', []):
        r_id = r.get('id', 1)
        p_id = r.get('product_id', 1)
        u_id = r.get('user_id', 1)
        u_name = escape_sql(r.get('user_name', ''))
        rating = r.get('rating', 5)
        comment = escape_sql(r.get('comment', ''))
        sql.append(f"INSERT INTO reviews (id, product_id, user_id, user_name, rating, comment) VALUES ({r_id}, {p_id}, {u_id}, {u_name}, {rating}, {comment}) ON CONFLICT (id) DO NOTHING;")

    # Support tickets
    for st in data.get('support_tickets', []):
        st_id = st.get('id', 1)
        u_id = st.get('user_id', 1)
        u_name = escape_sql(st.get('user_name', ''))
        o_id = st.get('order_id', 1)
        subj = escape_sql(st.get('subject', ''))
        msg = escape_sql(st.get('message', ''))
        status = escape_sql(st.get('status', 'pending'))
        sql.append(f"INSERT INTO support_tickets (id, user_id, user_name, order_id, subject, message, status) VALUES ({st_id}, {u_id}, {u_name}, {o_id}, {subj}, {msg}, {status}) ON CONFLICT (id) DO NOTHING;")

    # Sequences
    sql.append("""
SELECT setval('roles_id_seq', (SELECT COALESCE(MAX(id), 1) FROM roles));
SELECT setval('categories_id_seq', (SELECT COALESCE(MAX(id), 1) FROM categories));
SELECT setval('users_id_seq', (SELECT COALESCE(MAX(id), 1) FROM users));
SELECT setval('products_id_seq', (SELECT COALESCE(MAX(id), 1) FROM products));
SELECT setval('orders_id_seq', (SELECT COALESCE(MAX(id), 1) FROM orders));
SELECT setval('order_items_id_seq', (SELECT COALESCE(MAX(id), 1) FROM order_items));
SELECT setval('reviews_id_seq', (SELECT COALESCE(MAX(id), 1) FROM reviews));
SELECT setval('support_tickets_id_seq', (SELECT COALESCE(MAX(id), 1) FROM support_tickets));
""")

    out_file = 'database/sync_postgres.sql'
    with open(out_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sql))

    print(f"Generated {out_file} with {len(sql)} SQL statements.")

if __name__ == '__main__':
    main()
