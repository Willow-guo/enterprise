# 系統規格書：企業營運項目管理模組
## 1. 模組目標與角色定義
- **模組目標**：提供營運團隊新增、檢視與追蹤日常營運任務，所有資料必須透過後端 API 持久化儲存於 PostgreSQL 資料庫，確
- **使用角色**：營運團隊成員（`Operator`），目前開放存取本模組所有新增與查詢功能。

## 2. 資料實體與欄位定義（PostgreSQL Table: `items`）
| 欄位名稱 | 資料型別 | 約束條件 | 預設值 | 欄位說明 |
| :--- | :--- | :--- | :--- | :--- |
| id | SERIAL | PRIMARY KEY | 自動遞增 | 營運項目唯一識別碼 |
| title | VARCHAR(100) | NOT NULL | 無 | 營運項目標題（不可為空字串） |
| owner_name | VARCHAR(50) | NOT NULL | 無 | 負責人姓名（不可為空字串） |
| priority | VARCHAR(10) | NOT NULL | 'MEDIUM' | 優先級（列舉值），僅允許 `'HIGH'`、`'MEDIUM'`、`
| status | VARCHAR(20) | NOT NULL | 'PENDING' | 執行狀態（列舉值），僅允許 `'PENDING'`、`'IN_PROG
| created_at | TIMESTAMP | NOT NULL | CURRENT_TIMESTAMP | 資料建立時間 |

## 3. API 合約規範
### 3.1 新增營運項目
- **Endpoint**: POST /api/items
- **Request Body (JSON)**:
json
{
"title": "Q4 供應商合約審核",
"owner_name": "林雅婷",
"priority": "HIGH"
}
- **Success Response (`201 Created`)**:
json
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
- **Validation Error Response (`400 Bad Request`)**:
json
{
"status": "error",
"message": "項目標題與負責人姓名為必填欄位，且不可為空白"
}
### 3.2 取得營運項目列表
- **Endpoint**: GET /api/items
- **Query Parameters**: `status`（選填，例如 `?status=PENDING`，未傳入則回傳全部項目）
- **Success Response (`200 OK`)**:
json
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
## 4. 例外與邊界防呆規則
1. **空白字串過濾**：後端接收 title 與 owner_name 時，必須先執行 .trim() 去除前後空白；若處理後為空字串，一
2. **列舉值檢查**：若傳入的 priority 不在 ['HIGH', 'MEDIUM', 'LOW'] 範圍內，回傳 400 Bad Request 並提3. **排序規則**：`GET /api/items` 回傳的陣列預設依 created_at 降冪（最新建立的項目排在最上方）排序。