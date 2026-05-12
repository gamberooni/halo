import axios from "axios";
import type { AxiosRequestConfig } from "axios";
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

export const customInstance = <T>(config: AxiosRequestConfig): Promise<T> => {
  return api({ ...config }).then(({ data }: { data: T }) => data);
};

export default api;
