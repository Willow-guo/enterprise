import { useState } from "react";
import { loginUser, registerUser } from "../api/authApi";

export default function AuthPage({ onAuthSuccess }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const isRegister = mode === "register";

  function switchMode(nextMode) {
    setMode(nextMode);
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    const trimmedEmail = email.trim();
    const trimmedName = fullName.trim();

    if (!trimmedEmail || !password) {
      setError("請輸入 Email 與密碼");
      return;
    }

    if (isRegister && !trimmedName) {
      setError("請輸入成員姓名");
      return;
    }

    if (isRegister && password.length < 6) {
      setError("密碼長度至少須為 6 個字元");
      return;
    }

    setSubmitting(true);
    try {
      const authData = isRegister
        ? await registerUser({
            email: trimmedEmail,
            password,
            full_name: trimmedName,
          })
        : await loginUser({
            email: trimmedEmail,
            password,
          });
      onAuthSuccess(authData);
    } catch (err) {
      setError(err.message || (isRegister ? "註冊失敗" : "登入失敗"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-header">
          <p className="eyebrow">ENTERPRISE OPERATIONS</p>
          <h1>{isRegister ? "建立營運系統帳號" : "企業營運系統登入"}</h1>
          <p className="auth-subtitle">
            {isRegister
              ? "註冊資料將寫入 PostgreSQL users 與 audit_logs 資料表"
              : "請輸入帳號與密碼以存取營運項目管理模組"}
          </p>
        </div>

        <div className="auth-tabs" role="tablist" aria-label="登入或註冊">
          <button
            type="button"
            role="tab"
            aria-selected={!isRegister}
            className={`auth-tab ${!isRegister ? "active" : ""}`}
            onClick={() => switchMode("login")}
          >
            帳號登入
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={isRegister}
            className={`auth-tab ${isRegister ? "active" : ""}`}
            onClick={() => switchMode("register")}
          >
            註冊新帳號
          </button>
        </div>

        <form onSubmit={handleSubmit} className="item-form" noValidate>
          {isRegister && (
            <div className="field">
              <label htmlFor="auth-full-name">成員姓名 *</label>
              <input
                id="auth-full-name"
                type="text"
                maxLength={50}
                placeholder="例如：林雅婷"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                disabled={submitting}
              />
            </div>
          )}

          <div className="field">
            <label htmlFor="auth-email">企業信箱 (Email) *</label>
            <input
              id="auth-email"
              type="email"
              maxLength={120}
              placeholder="name@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={submitting}
              autoComplete="email"
            />
          </div>

          <div className="field">
            <label htmlFor="auth-password">密碼 *</label>
            <input
              id="auth-password"
              type="password"
              placeholder={isRegister ? "至少 6 個字元" : "請輸入密碼"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={submitting}
              autoComplete={isRegister ? "new-password" : "current-password"}
            />
          </div>

          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}

          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting
              ? isRegister
                ? "建立帳號中..."
                : "登入驗證中..."
              : isRegister
                ? "註冊並登入"
                : "登入系統"}
          </button>
        </form>
      </div>
    </div>
  );
}
