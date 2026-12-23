-- 企業營運項目管理模組 PostgreSQL 資料表定義
CREATE TABLE IF NOT EXISTS items (
    id SERIAL PRIMARY KEY,
    title VARCHAR(100) NOT NULL CHECK (LENGTH(TRIM(title)) > 0),
    owner_name VARCHAR(50) NOT NULL CHECK (LENGTH(TRIM(owner_name)) > 0),
    priority VARCHAR(10) NOT NULL DEFAULT 'MEDIUM' CHECK (priority IN ('HIGH', 'MEDIUM', 'LOW')),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_items_created_at_desc ON items (created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_items_status ON items (status);
