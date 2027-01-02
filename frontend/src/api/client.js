import axios from "axios";

export const TOKEN_KEY = "lumen.token";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000",
  timeout: 130000,
});

export function setToken(token) {
  if (token) {
    api.defaults.headers.common.Authorization = `Bearer ${token}`;
  } else {
    delete api.defaults.headers.common.Authorization;
  }
}

export function mediaSrc(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${api.defaults.baseURL.replace(/\/$/, "")}${path}`;
}

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (!error.response) {
      const timedOut = error.code === "ECONNABORTED" || /timeout/i.test(error.message || "");
      const wrapped = new Error(
        timedOut ? "That request took too long. Try again." : "The studio API is not running on this machine."
      );
      wrapped.code = timedOut ? "timeout" : "network";
      wrapped.fields = {};
      return Promise.reject(wrapped);
    }
    const status = error.response.status;
    const payload = error.response.data?.error || {};
    const url = String(error.config?.url || "");
    if (status === 401 && !url.includes("/api/auth/")) {
      localStorage.removeItem(TOKEN_KEY);
      delete api.defaults.headers.common.Authorization;
      if (!window.location.pathname.startsWith("/login")) {
        window.location.assign("/login");
      }
    }
    const wrapped = new Error(payload.message || "Something went wrong. Please try again.");
    wrapped.code = payload.code;
    wrapped.status = status;
    wrapped.fields = payload.fields || {};
    return Promise.reject(wrapped);
  }
);

export default api;
