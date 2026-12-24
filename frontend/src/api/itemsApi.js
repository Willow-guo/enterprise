import { getStoredToken } from "./authApi";

const API_BASE = "/api/items";

function buildHeaders(extra = {}) {
  const token = getStoredToken();
  return {
    ...extra,
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function parseJsonResponse(response) {
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    const message = payload?.message || `請求失敗 (${response.status})`;
    throw new Error(message);
  }
  return payload;
}

export async function fetchItems(status = "") {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  const response = await fetch(`${API_BASE}${query}`, {
    headers: buildHeaders(),
  });
  const payload = await parseJsonResponse(response);
  return payload.data || [];
}

export async function createItem({ title, owner_name, priority }) {
  const response = await fetch(API_BASE, {
    method: "POST",
    headers: buildHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ title, owner_name, priority }),
  });
  const payload = await parseJsonResponse(response);
  return payload.data;
}
