import { useEffect, useState, useCallback } from "react";
import { fetchCurrentUser, getStoredToken, setStoredToken } from "./api/authApi";
import { createItem, fetchItems } from "./api/itemsApi";
import AuthPage from "./components/AuthPage";

const STATUS_OPTIONS = [
  { value: "", label: "全部項目" },
  { value: "PENDING", label: "待處理 (PENDING)" },
  { value: "IN_PROGRESS", label: "進行中 (IN_PROGRESS)" },
  { value: "COMPLETED", label: "已完成 (COMPLETED)" },
];

const PRIORITY_OPTIONS = [
  { value: "HIGH", label: "高 (HIGH)" },
  { value: "MEDIUM", label: "中 (MEDIUM)" },
  { value: "LOW", label: "低 (LOW)" },
];

const PRIORITY_LABELS = {
  HIGH: "高",
  MEDIUM: "中",
  LOW: "低",
};

const STATUS_LABELS = {
  PENDING: "待處理",
  IN_PROGRESS: "進行中",
  COMPLETED: "已完成",
};

function formatDateTime(isoString) {
  if (!isoString) return "-";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString("zh-TW", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

export default function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);

  const [items, setItems] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState("");

  const [title, setTitle] = useState("");
  const [ownerName, setOwnerName] = useState("");
  const [priority, setPriority] = useState("MEDIUM");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  useEffect(() => {
    let active = true;
    const token = getStoredToken();
    if (!token) {
      setAuthChecking(false);
      return;
    }

    fetchCurrentUser(token)
      .then((user) => {
        if (!active) return;
        setCurrentUser(user);
        setOwnerName((prev) => prev || user.full_name || "");
      })
      .catch(() => {
        if (!active) return;
        setStoredToken("");
        setCurrentUser(null);
      })
      .finally(() => {
        if (active) setAuthChecking(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const loadItems = useCallback(async (status) => {
    setLoading(true);
    setListError("");
    try {
      const data = await fetchItems(status);
      setItems(data);
    } catch (err) {
      setListError(err.message || "無法載入營運項目列表");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (currentUser) {
      loadItems(statusFilter);
    }
  }, [currentUser, statusFilter, loadItems]);

  function handleAuthSuccess({ access_token, user }) {
    setStoredToken(access_token);
    setCurrentUser(user);
    setOwnerName(user.full_name || "");
  }

  function handleLogout() {
    setStoredToken("");
    setCurrentUser(null);
    setItems([]);
    setOwnerName("");
    setSuccessMessage("");
    setFormError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");
    setSuccessMessage("");

    const trimmedTitle = title.trim();
    const trimmedOwner = ownerName.trim();

    if (!trimmedTitle || !trimmedOwner) {
      setFormError("項目標題與負責人姓名為必填欄位，且不可為空白");
      return;
    }

    setSubmitting(true);
    try {
      await createItem({
        title: trimmedTitle,
        owner_name: trimmedOwner,
        priority,
      });
      setTitle("");
      setOwnerName("");
      setPriority("MEDIUM");
      setSuccessMessage("營運項目已成功建立");
      await loadItems(statusFilter);
    } catch (err) {
      setFormError(err.message || "新增營運項目失敗");
    } finally {
      setSubmitting(false);
    }
  }

  const highPriorityCount = items.filter((item) => item.priority === "HIGH").length;
  const pendingCount = items.filter((item) => item.status === "PENDING").length;

  if (authChecking) {
    return <div className="empty-state">驗證登入狀態中...</div>;
  }

  if (!currentUser) {
    return <AuthPage onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <div className="page-shell">
      <header className="page-header">
        <div>
          <p className="eyebrow">ENTERPRISE OPERATIONS</p>
          <h1>企業營運項目管理模組</h1>
        </div>
        <div className="header-actions">
          <div className="role-badge" title={currentUser.email}>
            {currentUser.full_name}（{currentUser.role}）
          </div>
          <button type="button" className="btn-secondary" onClick={handleLogout}>
            登出
          </button>
        </div>
      </header>

      <section className="kpi-grid" aria-label="營運項目統計">
        <div className="kpi-card">
          <span className="kpi-label">目前顯示項目</span>
          <strong className="kpi-value">{items.length}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">高優先級 (HIGH)</span>
          <strong className="kpi-value kpi-high">{highPriorityCount}</strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">待處理 (PENDING)</span>
          <strong className="kpi-value kpi-pending">{pendingCount}</strong>
        </div>
      </section>

      <main className="main-grid">
        <section className="panel form-panel">
          <h2>新增營運項目</h2>
          <form onSubmit={handleSubmit} className="item-form" noValidate>
            <div className="field">
              <label htmlFor="item-title">項目標題 *</label>
              <input
                id="item-title"
                type="text"
                maxLength={100}
                placeholder="例如：Q4 供應商合約審核"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                disabled={submitting}
              />
            </div>

            <div className="field">
              <label htmlFor="owner-name">負責人姓名 *</label>
              <input
                id="owner-name"
                type="text"
                maxLength={50}
                placeholder="例如：林雅婷"
                value={ownerName}
                onChange={(e) => setOwnerName(e.target.value)}
                disabled={submitting}
              />
            </div>

            <div className="field">
              <label htmlFor="priority">優先級</label>
              <select
                id="priority"
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                disabled={submitting}
              >
                {PRIORITY_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            {formError && (
              <div className="alert alert-error" role="alert">
                {formError}
              </div>
            )}
            {successMessage && (
              <div className="alert alert-success" role="status">
                {successMessage}
              </div>
            )}

            <button type="submit" className="btn-primary" disabled={submitting}>
              {submitting ? "建立中..." : "新增項目"}
            </button>
          </form>
        </section>

        <section className="panel list-panel">
          <div className="list-toolbar">
            <h2>營運項目列表</h2>
            <div className="filter-tabs" role="tablist" aria-label="狀態篩選">
              {STATUS_OPTIONS.map((opt) => (
                <button
                  key={opt.value || "ALL"}
                  type="button"
                  role="tab"
                  aria-selected={statusFilter === opt.value}
                  className={`filter-tab ${statusFilter === opt.value ? "active" : ""}`}
                  onClick={() => setStatusFilter(opt.value)}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {listError && (
            <div className="alert alert-error" role="alert">
              {listError}
            </div>
          )}

          {loading ? (
            <div className="empty-state">載入營運項目中...</div>
          ) : items.length === 0 ? (
            <div className="empty-state">目前沒有符合條件的營運項目</div>
          ) : (
            <div className="table-wrap">
              <table className="items-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>項目標題</th>
                    <th>負責人</th>
                    <th>優先級</th>
                    <th>執行狀態</th>
                    <th>建立時間</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id}>
                      <td className="col-id">#{item.id}</td>
                      <td className="col-title">{item.title}</td>
                      <td>{item.owner_name}</td>
                      <td>
                        <span className={`badge badge-priority-${item.priority.toLowerCase()}`}>
                          {PRIORITY_LABELS[item.priority] || item.priority}
                        </span>
                      </td>
                      <td>
                        <span className={`badge badge-status-${item.status.toLowerCase()}`}>
                          {STATUS_LABELS[item.status] || item.status}
                        </span>
                      </td>
                      <td className="col-time">{formatDateTime(item.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
