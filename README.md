# 企業營運項目管理模組

依據 `spec_dashboard.md` 實作之全端模組（Python / Flask + PostgreSQL + JS / React）。

## 目錄結構

- `backend/`：Flask API 服務、PostgreSQL Schema、輸入驗證與 Pytest 測試
- `frontend/`：Vite + React 營運項目管理介面

## 1. 資料庫設定（PostgreSQL）

1. 建立資料庫（例如 `enterprise_ops`）。
2. 執行 `backend/schema.sql` 建立 `items` 資料表與索引：
   ```bash
   psql -U postgres -d enterprise_ops -f backend/schema.sql
   ```
3. 複製 `backend/.env.example` 為 `backend/.env`，並填入您的 `DATABASE_URL`。

## 2. 啟動後端（Flask）

### 方式 A：使用 Conda 環境（推薦）
```bash
cd backend
conda activate base
pip install -r requirements.txt
python app.py
```

### 方式 B：使用 Python venv
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

執行單元測試：
```bash
cd backend
pytest
```

## 3. 啟動前端（React + Vite）

```bash
cd frontend
npm install
npm run dev
```

前端預設運行於 `http://localhost:5173`，並透過 Vite proxy 將 `/api/*` 轉發至 `http://127.0.0.1:5000`。
