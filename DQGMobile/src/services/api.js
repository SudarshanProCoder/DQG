import axios from "axios";
import * as SecureStore from "expo-secure-store";

// ─── Change this to your backend IP/URL ─────────────────────────────────────
// For Android emulator use 10.0.2.2, for physical device use your PC's LAN IP
const BASE_URL = "http://10.10.25.65:3001/api";

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token to every request
api.interceptors.request.use(async (config) => {
  try {
    const token = await SecureStore.getItemAsync("auth_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  } catch (e) {
    // SecureStore might fail silently on web
  }
  return config;
});

// Handle 401 responses globally
let logoutCallback = null;
export const setLogoutCallback = (cb) => {
  logoutCallback = cb;
};

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401 && logoutCallback) {
      await SecureStore.deleteItemAsync("auth_token");
      logoutCallback();
    }
    return Promise.reject(error);
  },
);

// ─── Auth APIs ──────────────────────────────────────────────────────────────
export const authAPI = {
  login: (username, password) =>
    api.post("/auth/login", { username, password }),
  register: (data) => api.post("/auth/register", data),
};

// ─── Student APIs ───────────────────────────────────────────────────────────
export const studentAPI = {
  getDashboard: () => api.get("/student/dashboard"),
  getAssignments: () => api.get("/student/assignments"),
  getTest: (assignmentId) => api.get(`/student/test/${assignmentId}`),
  submitTest: (
    assignmentId,
    answers,
    timeTaken,
    tabSwitchCount = 0,
    tabSwitchLog = [],
  ) =>
    api.post(`/student/test/${assignmentId}/submit`, {
      answers,
      time_taken: timeTaken,
      tab_switch_count: tabSwitchCount,
      tab_switch_log: tabSwitchLog,
    }),
  getResults: () => api.get("/student/results"),
  getResult: (resultId) => api.get(`/student/result/${resultId}`),
  getRevision: () => api.get("/student/revision"),
  getLeaderboard: () => api.get("/student/leaderboard"),
  chat: (prompt, context = "") =>
    api.post("/student/chat", { prompt, context }),
};

// ─── Profile APIs ───────────────────────────────────────────────────────────
export const profileAPI = {
  getProfile: () => api.get("/student/profile"),
  updateProfile: (data) => api.put("/student/profile", data),
};

export default api;
