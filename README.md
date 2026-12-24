# 企業營運項目與後台管理系統

採用 **Python / Flask + SQLAlchemy ORM + PostgreSQL (Supabase) + JS / React** 實作之全端模組，結合「企業營運項目管理模組」與「企業後台管理規格」。

## 目錄結構

- `backend/`：Flask API 服務、SQLAlchemy ORM 模型（`models.py`）、Session 與交易管理（`db.py`）、PostgreSQL Schema（`schema.sql`）、輸入驗證與 Pytest 測試
- `frontend/`：Vite + React 登入／註冊頁面與營運項目管理介面

---

## 一、環境設定與啟動指南

### 1. 資料庫設定（Supabase / PostgreSQL）

#### 方式 A：使用線上 Supabase（PostgreSQL）
1. 登入 [Supabase](https://supabase.com/) 建立專案後，可透過 SQLAlchemy 的 `init_db()`（呼叫 `Base.metadata.create_all`）自動建表，或進入 **SQL Editor** 貼上並執行 [schema.sql](file:///d:/codexProject/enterprise/backend/schema.sql) 建立 `users`、`items`、`audit_logs` 資料表與索引。
2. 至 Supabase 專案 **Connect**（或 **Settings → Database → Connection string**），複製 **Transaction pooler**（port `6543`，推薦用於 Flask 應用）或 **Direct connection**（port `5432`）的 URI。
3. 複製 `backend/.env.example` 為 `backend/.env`，將 `DATABASE_URL` 填入您的 Supabase PostgreSQL 連線字串（後端 `db.py` 會自動為遠端主機啟用 `sslmode=require`）：
   ```env
   DATABASE_URL=postgresql://postgres.[YOUR-PROJECT-REF]:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres?sslmode=require
   ```

#### 方式 B：使用本機 PostgreSQL
1. 建立資料庫（例如 `enterprise_ops`），並執行 `backend/schema.sql`：
   ```bash
   psql -U postgres -d enterprise_ops -f backend/schema.sql
   ```
2. 複製 `backend/.env.example` 為 `backend/.env`，設定本機 `DATABASE_URL`：
   ```env
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/enterprise_ops
   ```

### 2. 啟動後端（Flask）

#### 使用 Conda 環境
```bash
cd backend
conda activate base
pip install -r requirements.txt
python app.py
```

執行單元測試：
```bash
cd backend
pytest
```

### 3. 啟動前端（React + Vite）
```bash
cd frontend
npm install
npm run dev
```
前端預設運行於 `http://localhost:5173`，並透過 Vite proxy 將 `/api/*` 轉發至 `http://127.0.0.1:5000`。

---

## 二、系統規格書

### 1. 系統目標與角色權限（RBAC）

#### 1.1 模組目標
- **營運項目管理模組**：提供營運團隊新增、檢視與追蹤日常營運任務，所有資料透過後端 API 持久化儲存於 PostgreSQL 資料庫，確保資料一致性與可追蹤性。
- **企業後台管理模組**：在營運項目管理之上，提供多角色權限控管（RBAC）、營運項目全生命週期治理（編輯、改派、狀態流轉、軟刪除、多維度篩選與分頁）、營運統計總覽（Dashboard KPIs）以及不可竄改的操作稽核日誌（Audit Logs）。

#### 1.2 角色定義與權限矩陣

| 功能項目 | `Operator`（營運專員） | `Manager`（營運主管） | `Admin`（系統管理員） |
| :--- | :---: | :---: | :---: |
| 登入後台與檢視個人資訊 | ✓ | ✓ | ✓ |
| 新增營運項目（`POST /api/items`） | ✓ | ✓ | ✓ |
| 查詢營運項目（`GET /api/items` / 進階篩選分頁） | ✓（僅未刪除） | ✓ | ✓（可檢視已刪除） |
| 變更項目狀態（`PENDING` → `IN_PROGRESS` → `COMPLETED`） | 僅限本人負責項目 | ✓（全團隊） | ✓（全團隊） |
| 重開已完成項目（`COMPLETED` → `IN_PROGRESS` / `PENDING`） | ✗ | ✓ | ✓ |
| 修改項目標題、優先級或改派負責人 | ✗ | ✓ | ✓ |
| 軟刪除營運項目 | ✗ | ✓ | ✓ |
| 檢視營運統計總覽（Dashboard Summary） | 僅基本統計 | ✓ | ✓ |
| 檢視操作稽核日誌（Audit Logs） | ✗ | ✓ | ✓ |
| 管理使用者帳號、角色與啟停狀態 | ✗ | ✗ | ✓ |

---

### 2. 資料實體與欄位定義（PostgreSQL）

#### 2.1 營運項目資料表：`items`
| 欄位名稱 | 資料型別 | 約束條件 | 預設值 | 欄位說明 |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `SERIAL` | `PRIMARY KEY` | 自動遞增 | 營運項目唯一識別碼 |
| `title` | `VARCHAR(100)` | `NOT NULL` | 無 | 營運項目標題（不可為空字串） |
| `owner_name` | `VARCHAR(50)` | `NOT NULL` | 無 | 負責人姓名（不可為空字串） |
| `owner_id` | `INTEGER` | `REFERENCES users(id)` | `NULL` | 關聯負責人帳號 ID（後台權限校驗用，選填） |
| `priority` | `VARCHAR(10)` | `NOT NULL` | `'MEDIUM'` | 優先級（列舉值），僅允許 `'HIGH'`、`'MEDIUM'`、`'LOW'` |
| `status` | `VARCHAR(20)` | `NOT NULL` | `'PENDING'` | 執行狀態（列舉值），僅允許 `'PENDING'`、`'IN_PROGRESS'`、`'COMPLETED'` |
| `due_date` | `TIMESTAMP` | `NULL` | `NULL` | 預計完成期限（用於逾期統計） |
| `is_deleted` | `BOOLEAN` | `NOT NULL` | `FALSE` | 軟刪除旗標 |
| `deleted_at` | `TIMESTAMP` | `NULL` | `NULL` | 軟刪除時間 |
| `updated_by` | `INTEGER` | `REFERENCES users(id)` | `NULL` | 最後異動者 ID |
| `created_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | 資料建立時間 |
| `updated_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | 最後更新時間 |

#### 2.2 使用者資料表：`users`
| 欄位名稱 | 資料型別 | 約束條件 | 預設值 | 欄位說明 |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `SERIAL` | `PRIMARY KEY` | 自動遞增 | 使用者唯一識別碼 |
| `email` | `VARCHAR(120)` | `NOT NULL, UNIQUE` | 無 | 登入帳號（企業信箱） |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` | 無 | 密碼雜湊值（禁止明文儲存） |
| `full_name` | `VARCHAR(50)` | `NOT NULL` | 無 | 成員姓名（不可為空字串） |
| `role` | `VARCHAR(20)` | `NOT NULL` | `'OPERATOR'` | 角色列舉：`'ADMIN'`、`'MANAGER'`、`'OPERATOR'` |
| `is_active` | `BOOLEAN` | `NOT NULL` | `TRUE` | 帳號啟用狀態（`FALSE` 時禁止登入） |
| `is_deleted` | `BOOLEAN` | `NOT NULL` | `FALSE` | 軟刪除旗標 |
| `deleted_at` | `TIMESTAMP` | `NULL` | `NULL` | 軟刪除時間 |
| `created_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | 建立時間 |
| `updated_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | 最後更新時間 |

#### 2.3 操作稽核日誌表：`audit_logs`
| 欄位名稱 | 資料型別 | 約束條件 | 預設值 | 欄位說明 |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `SERIAL` | `PRIMARY KEY` | 自動遞增 | 稽核紀錄唯一識別碼 |
| `actor_id` | `INTEGER` | `REFERENCES users(id), NOT NULL` | 無 | 操作者使用者 ID |
| `action` | `VARCHAR(50)` | `NOT NULL` | 無 | 動作代碼（如 `CREATE_ITEM`、`UPDATE_ITEM`、`DELETE_ITEM`、`UPDATE_USER_ROLE`） |
| `target_type` | `VARCHAR(30)` | `NOT NULL` | 無 | 目標實體類型（`'ITEM'` 或 `'USER'`） |
| `target_id` | `INTEGER` | `NOT NULL` | 無 | 目標實體主鍵 ID |
| `before_data` | `JSONB` | `NULL` | `NULL` | 異動前資料快照 |
| `after_data` | `JSONB` | `NULL` | `NULL` | 異動後資料快照 |
| `is_deleted` | `BOOLEAN` | `NOT NULL` | `FALSE` | 軟刪除旗標 |
| `deleted_at` | `TIMESTAMP` | `NULL` | `NULL` | 軟刪除時間 |
| `created_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | 操作發生時間 |

---

### 3. API 合約規範

#### 3.1 營運模組核心 API（相容既有實作）

- **新增營運項目：`POST /api/items`**
  - **Request Body (JSON)**:
    ```json
    {
      "title": "Q4 供應商合約審核",
      "owner_name": "林雅婷",
      "priority": "HIGH"
    }
    ```
  - **Success Response (`201 Created`)**:
    ```json
    {
      "status": "success",
      "data": {
        "id": 1,
        "title": "Q4 供應商合約審核",
        "owner_name": "林雅婷",
        "priority": "HIGH",
        "status": "PENDING",
        "created_at": "2026-12-07T15:30:00.000Z"
      }
    }
    ```
  - **Validation Error Response (`400 Bad Request`)**:
    ```json
    {
      "status": "error",
      "message": "項目標題與負責人姓名為必填欄位，且不可為空白"
    }
    ```

- **取得營運項目列表：`GET /api/items`**
  - **Query Parameters**：`status`（選填，例如 `?status=PENDING`，未傳入則回傳全部未刪除項目）
  - **Success Response (`200 OK`)**:
    ```json
    {
      "status": "success",
      "data": [
        {
          "id": 1,
          "title": "Q4 供應商合約審核",
          "owner_name": "林雅婷",
          "priority": "HIGH",
          "status": "PENDING",
          "created_at": "2026-12-07T15:30:00.000Z"
        }
      ]
    }
    ```

#### 3.2 驗證與授權 API（Auth）
所有 `/api/admin/*` 端點皆須於 HTTP Header 帶入 `Authorization: Bearer <access_token>`。
- **`POST /api/auth/login`**：以 `email` 與 `password` 驗證身分，成功回傳 `200 OK`、JWT Token 及角色資訊；帳號停用或帳密錯誤回傳 `401 Unauthorized`。
- **`GET /api/auth/me`**：回傳目前登入者資料（不含 `password_hash`）。

#### 3.3 後台營運項目治理 API（Items Admin）
1. **`GET /api/admin/items`**：支援 `status`、`priority`、`keyword`（對 `title` 與 `owner_name` 模糊搜尋）、`include_deleted`（僅 `Admin`）、`page` / `page_size` 分頁與 `sort_by` / `order` 排序。
2. **`PATCH /api/admin/items/<id>`**：更新標題、負責人、優先級、截止日或狀態，依角色驗證權限與狀態流轉，並寫入 `audit_logs`。
3. **`DELETE /api/admin/items/<id>`**：軟刪除項目（`is_deleted = TRUE`、`deleted_at`），僅 `Manager` / `Admin` 可執行並寫入 `audit_logs`。
4. **`GET /api/admin/items/summary`**：回傳營運總覽統計（`total_active`、`by_status`、`by_priority`、`overdue_count`）。

#### 3.4 成員與權限管理 API（Users Admin，僅 `Admin`）
- **`GET /api/admin/users`**：取得成員列表（支援 `role`、`is_active`、`keyword` 篩選與分頁）。
- **`POST /api/admin/users`**：建立新後台帳號（驗證 Email 格式與唯一性、`role` 列舉值）。
- **`PATCH /api/admin/users/<id>`**：調整成員 `role` 或切換 `is_active` 狀態，異動必須寫入 `audit_logs`。

#### 3.5 稽核日誌查詢 API（Audit Logs，僅 `Manager` / `Admin`）
- **`GET /api/admin/audit-logs`**：支援 `actor_id`、`action`、`target_type`、`target_id`、`start_at`、`end_at` 與分頁參數，預設依 `created_at DESC` 排序。

---

### 4. 狀態流轉、安全與例外防呆規則

1. **空白字串過濾**：後端接收 `title`、`owner_name`、`full_name`、`email` 等文字欄位時，必須先執行 `.trim()`（Python `.strip()`）去除前後空白；若處理後為空字串或超過欄位長度上限，一律回傳 `400 Bad Request`。
2. **列舉值檢查**：若傳入的 `priority` 不在 `['HIGH', 'MEDIUM', 'LOW']` 範圍內，或 `status` 不在 `['PENDING', 'IN_PROGRESS', 'COMPLETED']` 範圍內，回傳 `400 Bad Request` 並提示合法選項。
3. **排序規則**：`GET /api/items` 與 `GET /api/admin/items` 回傳的陣列預設依 `created_at` 降冪（最新建立的項目排在最上方）排序。
4. **狀態機流轉限制（State Machine）**：
   - 允許流轉：`PENDING` → `IN_PROGRESS`、`IN_PROGRESS` → `COMPLETED`、`PENDING` → `COMPLETED`。
   - 重開項目：`COMPLETED` → `IN_PROGRESS` 或 `PENDING` 僅允許 `Manager` / `Admin` 執行。
   - 違反流轉規則回傳 `400 Bad Request`，權限不足回傳 `403 Forbidden`。
5. **最後管理員保護（Anti-Lockout）**：`Admin` 不可停用自身帳號（`is_active = FALSE`）或將自己降級為非 `Admin`；系統至少須保留一位啟用中的 `Admin`，否則回傳 `409 Conflict`。
6. **標準錯誤狀態碼**：`400`（參數驗證失敗）、`401`（未登入或 Token 失效）、`403`（權限不足）、`404`（資源不存在）、`409`（資源衝突，如 Email 重複或最後管理員保護）。

---

### 5. 前端介面規劃（React UI）

1. **營運端介面（既有模組）**：提供 `Operator` 快速新增營運項目、依狀態頁籤篩選與檢視最新列表。
2. **後台管理介面（Admin Portal）**：採左側固定導覽列 + 右側工作區配置，依登入者 `role` 動態顯示功能頁籤：
   - **營運總覽（Dashboard）**：統計 KPI 卡片（總項目、待處理、進行中、逾期警示）與高優先級待辦清單。
   - **項目管理控制台（Items Console）**：關鍵字搜尋、多條件篩選、行內狀態切換、編輯彈窗（改派負責人/設定截止日）、軟刪除確認與分頁器。
   - **成員與權限管理（Users & RBAC，僅 `Admin`）**：新增帳號表單、成員列表、角色切換與帳號啟停開關。
   - **稽核日誌（Audit Logs，僅 `Manager` / `Admin`）**：檢視每次異動的操作者、動作類型與前後資料快照（Before / After 比對）。
