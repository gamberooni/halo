import axios from "axios";
import { getAuthToken } from "../lib/auth";

const api = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      // Token is cleared via auth.tsx clearToken() in the AuthProvider;
      // here we only need to redirect to the login page.
      if (
        !window.location.pathname.includes("/admin/login") &&
        !window.location.pathname.startsWith("/chat")
      ) {
        window.location.href = "/admin/login";
      }
    }
    return Promise.reject(err);
  },
);

export default api;
