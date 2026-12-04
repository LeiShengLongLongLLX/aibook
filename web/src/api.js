const TOKEN_KEY = "aibook_token";
const USER_KEY = "aibook_user";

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
      headers: { "Idempotency-Key": idempotencyKey || crypto.randomUUID() },
    }),
  cancelBooking: (id) => request(`/api/bookings/${id}/cancel`, { method: "POST" }),
  rescheduleBooking: (id, payload) =>
    request(`/api/bookings/${id}/reschedule`, { method: "POST", body: JSON.stringify(payload) }),
  checkInBooking: (id) => request(`/api/bookings/${id}/check-in`, { method: "POST" }),
  myWaitlist: () => request("/api/bookings/waitlist"),
  joinWaitlist: (payload) => request("/api/bookings/waitlist", { method: "POST", body: JSON.stringify(payload) }),
  confirmWaitlist: (id) => request(`/api/bookings/waitlist/${id}/confirm`, { method: "POST" }),
  adminRooms: () => request("/api/admin/rooms"),
  adminUsers: () => request("/api/admin/users"),
  handoffs: () => request("/api/admin/handoffs"),
  closeHandoff: (id) => request(`/api/admin/handoffs/${id}/close`, { method: "POST" }),
  analyticsRisks: () => request("/api/admin/analytics/risks"),
  userRegistrations: () => request("/api/admin/users/registrations"),
  userRoleChanges: () => request("/api/admin/users/role-changes"),
  changeUserRole: (id, role) =>
    request(`/api/admin/users/${id}/role`, {
      method: "PATCH",
      body: JSON.stringify({ role }),
    }),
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
  roomUtilization: (date) => request(`/api/admin/utilization?date=${date}`),
  adminWaitlist: () => request("/api/admin/waitlist"),
  roomNoShow: (days = 30) => request(`/api/admin/no-show?days=${days}`),
  releaseNoShows: () => request("/api/admin/no-show/release", { method: "POST" }),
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
