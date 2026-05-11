import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/axios-instance";
import { useAuth, type UserOut } from "../lib/auth";
import { useAppConfig } from "../lib/appConfig";

interface DevUser {
  label: string;
  role: string;
  email: string;
  password: string;
}

// Dev passwords are read from VITE_DEV_PASSWORD (set in .env.local, gitignored).
// All dev users share the same seeded password. Never commit real credentials here.
const DEV_PASSWORD = import.meta.env.VITE_DEV_PASSWORD as string | undefined ?? "";

const DEV_USERS: DevUser[] = [
  {
    label: "Global Admin",
    role: "admin",
    email: "admin@glowspa.com",
    password: DEV_PASSWORD,
  },
  {
    label: "Outlet Admin — KLCC",
    role: "outlet_admin",
    email: "manager.klcc@glowspa.com",
    password: DEV_PASSWORD,
  },
  {
    label: "Outlet Admin — KLCC + Bangsar",
    role: "outlet_admin",
    email: "manager.multi@glowspa.com",
    password: DEV_PASSWORD,
  },
  {
    label: "Staff (Aisha)",
    role: "staff",
    email: "staff.aisha@glowspa.com",
    password: DEV_PASSWORD,
  },
];

const ROLE_COLORS: Record<string, string> = {
  admin: "bg-purple-600",
  outlet_admin: "bg-blue-600",
  staff: "bg-green-600",
};

export default function DevToolbar() {
  const { is_dev } = useAppConfig();
  const { user, setToken } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!is_dev) return null;

  async function switchTo(devUser: DevUser) {
    setLoading(devUser.email);
    setError(null);
    try {
      const res = await api.post("/auth/login", {
        email: devUser.email,
        password: devUser.password,
      });
      const token: string = res.data.access_token;
      const u: UserOut = res.data.user;
      setToken(token, u);

      // Navigate to role home
      if (u.role === "admin") {
        navigate("/admin");
      } else if (u.role === "outlet_admin") {
        navigate(u.outlet_ids?.length === 1 ? "/outlet/appointments" : "/outlet/select");
      } else {
        navigate("/staff/appointments");
      }
      setOpen(false);
    } catch {
      setError(`Login failed for ${devUser.email}`);
    } finally {
      setLoading(null);
    }
  }

  const currentRole = user?.role ?? null;
  const badgeColor = currentRole ? (ROLE_COLORS[currentRole] ?? "bg-gray-600") : "bg-gray-400";

  return (
    <div className="fixed bottom-4 right-4 z-[9999] flex flex-col items-end gap-2">
      {open && (
        <div className="bg-gray-900 text-white rounded-lg shadow-2xl border border-gray-700 w-64 overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-700 flex items-center justify-between">
            <span className="text-xs font-bold tracking-widest uppercase text-gray-400">
              Dev — Role Switcher
            </span>
            <button
              onClick={() => setOpen(false)}
              className="text-gray-500 hover:text-white text-sm leading-none"
            >
              ✕
            </button>
          </div>

          {user && (
            <div className="px-4 py-2 bg-gray-800 border-b border-gray-700">
              <p className="text-xs text-gray-400">Logged in as</p>
              <p className="text-sm font-medium truncate">{user.email}</p>
              <span className={`inline-block mt-0.5 text-xs px-2 py-0.5 rounded-full text-white font-medium ${badgeColor}`}>
                {user.role}
              </span>
            </div>
          )}

          {error && (
            <div className="px-4 py-2 bg-red-900/50 border-b border-red-800">
              <p className="text-xs text-red-300">{error}</p>
            </div>
          )}

          <div className="p-2 space-y-1">
            {DEV_USERS.map((du) => {
              const isActive = user?.email === du.email;
              const isLoading = loading === du.email;
              return (
                <button
                  key={du.email}
                  onClick={() => !isActive && switchTo(du)}
                  disabled={isLoading || isActive}
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-md text-left text-sm transition-colors ${
                    isActive
                      ? "bg-gray-700 text-white cursor-default"
                      : "text-gray-300 hover:bg-gray-700 hover:text-white"
                  }`}
                >
                  <span
                    className={`w-2 h-2 rounded-full shrink-0 ${ROLE_COLORS[du.role] ?? "bg-gray-500"}`}
                  />
                  <span className="flex-1 truncate">{du.label}</span>
                  {isLoading && (
                    <span className="text-xs text-gray-400 shrink-0">…</span>
                  )}
                  {isActive && (
                    <span className="text-xs text-gray-400 shrink-0">active</span>
                  )}
                </button>
              );
            })}
          </div>

          <div className="px-3 pb-3">
            <p className="text-xs text-gray-600 text-center">
              dev mode — not visible in prod
            </p>
          </div>
        </div>
      )}

      {/* Floating trigger button */}
      <button
        onClick={() => setOpen((v) => !v)}
        title="Dev role switcher"
        className={`flex items-center gap-2 px-3 py-2 rounded-full shadow-lg text-white text-xs font-bold transition-all ${
          open ? "bg-gray-700 ring-2 ring-gray-500" : `${badgeColor} hover:opacity-90`
        }`}
      >
        <span className="text-base leading-none">⚙</span>
        <span>{currentRole ?? "dev"}</span>
      </button>
    </div>
  );
}
