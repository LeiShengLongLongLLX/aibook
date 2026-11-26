const TOKEN_KEY = "aibook_token";
const USER_KEY = "aibook_user";

function randomId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = [...bytes].map((b) => b.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function setUserCache(user) {
  localStorage.setItem(USER_KEY, JSON.stringify(user || null));
}

export function getUserCache() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || "null");
  } catch {
    return null;
  }
}

async function request(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const resp = await fetch(path, { ...options, headers });
  const text = await resp.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!resp.ok) {
    const detail = data?.detail || data?.message || text || "请求失败";
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

export const api = {
  login: (employee_no, password) =>
    request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ employee_no, password }),
    }),
  register: (payload) =>
    request("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  changePassword: (payload) =>
    request("/api/auth/change-password", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => request("/api/me"),
  updateMe: (payload) => request("/api/me", { method: "PATCH", body: JSON.stringify(payload) }),
  uploadAvatar: (file) => uploadFile("/api/me/avatar", file),
  rooms: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`/api/rooms${q ? `?${q}` : ""}`);
  },
  availability: (params) => {
    const q = new URLSearchParams(params).toString();
    return request(`/api/availability?${q}`);
  },
  bookings: () => request("/api/bookings"),
  createBooking: (payload, idempotencyKey) =>
    request("/api/bookings", {
      method: "POST",
      body: JSON.stringify(payload),
      headers: { "Idempotency-Key": idempotencyKey || randomId() },
    }),
  cancelBooking: (id) => request(`/api/bookings/${id}/cancel`, { method: "POST" }),
  adminRooms: () => request("/api/admin/rooms"),
  createRoom: (payload) =>
    request("/api/admin/rooms", { method: "POST", body: JSON.stringify(payload) }),
  updateRoom: (id, payload) =>
    request(`/api/admin/rooms/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteRoom: (id) => request(`/api/admin/rooms/${id}`, { method: "DELETE" }),
  uploadRoomImage: (id, file) => uploadFile(`/api/admin/rooms/${id}/image`, file),
  deleteRoomImage: (id) => request(`/api/admin/rooms/${id}/image`, { method: "DELETE" }),
  importRoomsPreview: (file) => uploadFile("/api/admin/rooms/import", file),
  importRoomsApply: (rooms) =>
    request("/api/admin/rooms/import/apply", {
      method: "POST",
      body: JSON.stringify(rooms),
    }),
  calendar: (date) => request(`/api/admin/calendar?date=${date}`),
  chatSessions: () => request("/api/chat/sessions"),
  chatSession: (id) => request(`/api/chat/sessions/${id}`),
  createChatSession: () => request("/api/chat/sessions", { method: "POST" }),
  deleteChatSession: (id) => request(`/api/chat/sessions/${id}`, { method: "DELETE" }),
};

async function uploadFile(path, file) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const body = new FormData();
  body.append("file", file);
  const resp = await fetch(path, { method: "POST", headers, body });
  const text = await resp.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!resp.ok) {
    const detail = data?.detail || data?.message || text || "请求失败";
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

export async function chatStream(message, sessionId, onEvent, provider, conversationId) {
  const resp = await fetch("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getToken()}`,
    },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      provider: provider || "deepseek",
      ...(conversationId ? { conversation_id: conversationId } : {}),
    }),
  });
  if (!resp.ok) {
    throw new Error("对话接口失败");
  }
  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";
    for (const chunk of chunks) {
      const lines = chunk.split("\n");
      let event = "message";
      let data = "";
      for (const line of lines) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (data) onEvent(event, JSON.parse(data));
    }
  }
}
