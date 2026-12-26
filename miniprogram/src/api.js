import { createEventStream } from "./event-stream.mjs";

const base = __AIBOOK_API_BASE__;
const TOKEN_KEY = "aibook_token";
const USER_KEY = "aibook_user";

export const getToken = () => uni.getStorageSync(TOKEN_KEY) || "";
export const getUserCache = () => uni.getStorageSync(USER_KEY) || null;
export const setToken = (token) => uni.setStorageSync(TOKEN_KEY, token);
export const setUserCache = (user) => uni.setStorageSync(USER_KEY, user);

export function clearToken() {
  uni.removeStorageSync(TOKEN_KEY);
  uni.removeStorageSync(USER_KEY);
}

export const assetUrl = (value) => value?.startsWith("/api/") ? `${base}${value}` : value;

function headers(extra) {
  const token = getToken();
  return { ...extra, ...(token ? { Authorization: `Bearer ${token}` } : {}) };
}

function requestError(result) {
  let data = result.data;
  if (typeof data === "string") {
    try { data = JSON.parse(data); } catch { /* plain response text */ }
  }
  const detail = data?.detail || data?.message;
  const message = Array.isArray(detail) ? detail.map((entry) => entry.msg).filter(Boolean).join("，") : detail;
  const error = new Error(typeof message === "string" && message ? message : `请求失败（${result.statusCode}）`);
  error.status = result.statusCode;
  return error;
}

function networkError(error) {
  return new Error(error.errMsg?.includes("timeout") ? "连接超时，请重试" : "无法连接预约服务，请检查网络");
}

function receive(result, resolve, reject) {
  if (result.statusCode >= 200 && result.statusCode < 300) resolve(result.data);
  else reject(requestError(result));
}

function request(path, method = "GET", data, header = {}) {
  return new Promise((resolve, reject) => {
    uni.request({
      url: base + path, method, data,
      header: headers({ "Content-Type": "application/json", ...header }),
      timeout: 30000,
      success: (result) => receive(result, resolve, reject),
      fail: (error) => reject(networkError(error)),
    });
  });
}

function uploadFile(path, filePath) {
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: base + path,
      filePath,
      name: "file",
      header: headers(),
      timeout: 120000,
      success: (result) => {
        try {
          result.data = JSON.parse(result.data);
          receive(result, resolve, reject);
        } catch {
          reject(requestError(result));
        }
      },
      fail: (error) => reject(networkError(error)),
    });
  });
}

export const api = {
  login: (employee_no, password) => request("/api/auth/login", "POST", { employee_no, password }),
  register: (payload) => request("/api/auth/register", "POST", payload),
  changePassword: (payload) => request("/api/auth/change-password", "POST", payload),
  me: () => request("/api/me"),
  updateMe: (payload) => request("/api/me", "PATCH", payload),
  uploadAvatar: (file) => uploadFile("/api/me/avatar", file),
  rooms: (params) => request("/api/rooms", "GET", params),
  availability: (params) => request("/api/availability", "GET", params),
  bookings: () => request("/api/bookings"),
  createBooking: (payload, idempotencyKey) => request("/api/bookings", "POST", payload, {
    "Idempotency-Key": idempotencyKey,
  }),
  cancelBooking: (id) => request(`/api/bookings/${id}/cancel`, "POST"),
  rescheduleBooking: (id, payload) => request(`/api/bookings/${id}/reschedule`, "POST", payload),
  checkInBooking: (id) => request(`/api/bookings/${id}/check-in`, "POST"),
  myWaitlist: () => request("/api/bookings/waitlist"),
  joinWaitlist: (payload) => request("/api/bookings/waitlist", "POST", payload),
  confirmWaitlist: (id) => request(`/api/bookings/waitlist/${id}/confirm`, "POST"),
  adminRooms: () => request("/api/admin/rooms"),
  adminUsers: () => request("/api/admin/users"),
  handoffs: () => request("/api/admin/handoffs"),
  closeHandoff: (id) => request(`/api/admin/handoffs/${id}/close`, "POST"),
  analyticsRisks: () => request("/api/admin/analytics/risks"),
  userRegistrations: () => request("/api/admin/users/registrations"),
  userRoleChanges: () => request("/api/admin/users/role-changes"),
  changeUserRole: (id, role) => request(`/api/admin/users/${id}/role`, "PATCH", { role }),
  createRoom: (payload) => request("/api/admin/rooms", "POST", payload),
  updateRoom: (id, payload) => request(`/api/admin/rooms/${id}`, "PATCH", payload),
  deleteRoom: (id) => request(`/api/admin/rooms/${id}`, "DELETE"),
  uploadRoomImage: (id, file) => uploadFile(`/api/admin/rooms/${id}/image`, file),
  deleteRoomImage: (id) => request(`/api/admin/rooms/${id}/image`, "DELETE"),
  importRoomsPreview: (file) => uploadFile("/api/admin/rooms/import", file),
  importRoomsApply: (rooms) => request("/api/admin/rooms/import/apply", "POST", rooms),
  calendar: (date) => request("/api/admin/calendar", "GET", { date }),
  roomUtilization: (date) => request("/api/admin/utilization", "GET", { date }),
  adminWaitlist: () => request("/api/admin/waitlist"),
  roomNoShow: (days = 30) => request("/api/admin/no-show", "GET", { days }),
  releaseNoShows: () => request("/api/admin/no-show/release", "POST"),
  chatSessions: () => request("/api/chat/sessions"),
  chatSession: (id) => request(`/api/chat/sessions/${id}`),
  createChatSession: () => request("/api/chat/sessions", "POST"),
  deleteChatSession: (id) => request(`/api/chat/sessions/${id}`, "DELETE"),
};

export function chatStream(message, sessionId, onEvent, provider, conversationId) {
  return new Promise((resolve, reject) => {
    const stream = createEventStream(onEvent);
    let receivedChunks = false;
    const task = uni.request({
      url: `${base}/api/chat`,
      method: "POST",
      header: headers({ "Content-Type": "application/json", Accept: "text/event-stream" }),
      data: { message, session_id: sessionId, provider, conversation_id: conversationId },
      dataType: "text",
      enableChunked: true,
      timeout: 120000,
      success(result) {
        if (result.statusCode !== 200) return reject(requestError(result));
        try {
          if (!receivedChunks && typeof result.data === "string") stream.pushText(result.data);
          stream.finish();
          resolve();
        } catch (error) {
          reject(error);
        }
      },
      fail: (error) => reject(networkError(error)),
    });
    task.onChunkReceived?.(({ data }) => {
      if (!data?.byteLength) return;
      try {
        receivedChunks = true;
        stream.pushBytes(data);
      } catch (error) {
        reject(error);
      }
    });
  });
}
