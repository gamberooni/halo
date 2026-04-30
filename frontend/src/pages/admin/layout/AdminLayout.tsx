import { useState } from "react";
import { Outlet, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../../lib/auth";
import api from "../../../api/axios-instance";
import { Badge, Toast } from "../../../components/ui";
import { useSSE } from "../../../lib/useSSE";

const navItems = [
  { to: "/admin/appointments", label: "Appointments" },
  { to: "/admin/employees", label: "Employees" },
  { to: "/admin/services", label: "Services" },
  { to: "/admin/customers", label: "Customers" },
  { to: "/admin/availability", label: "Availability" },
  { to: "/admin/live-queue", label: "Live Queue" },
  { to: "/admin/templates", label: "Templates" },
  { to: "/admin/blasts", label: "Blasts" },
  { to: "/admin/outlets", label: "Outlets" },
];

export default function AdminLayout() {
  const { clearToken } = useAuth();
  const navigate = useNavigate();
  const { pendingCount, toast } = useSSE();
  const [collapsed, setCollapsed] = useState(false);

  async function handleLogout() {
    await api.post("/auth/logout");
    clearToken();
    navigate("/admin/login");
  }

  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      {/* Sidebar */}
      <aside
        className={`relative flex-shrink-0 flex flex-col h-full bg-white border-r border-gray-200 transition-all duration-200 ${collapsed ? "w-0 overflow-hidden border-r-0" : "w-60"}`}
      >
        {/* Logo / title */}
        <div className="flex items-center border-b border-gray-200 h-14 px-6">
          <h1 className="text-lg font-bold truncate">Booking Agent</h1>
        </div>

        {/* Nav links */}
        <nav className="flex-1 overflow-y-auto p-2 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive ? "bg-gray-100 font-medium" : "text-gray-600 hover:bg-gray-50"
                }`
              }
            >
              <span>{item.label}</span>
              {item.label === "Live Queue" && pendingCount > 0 && (
                <Badge variant="destructive" className="ml-auto">{pendingCount}</Badge>
              )}
            </NavLink>
          ))}
        </nav>

        {/* Sign out — always visible at the bottom */}
        <div className="flex-shrink-0 border-t border-gray-200 p-3">
          <button
            onClick={handleLogout}
            className="text-sm text-gray-500 hover:text-gray-700"
          >
            Sign Out
          </button>
        </div>
      </aside>

      {/* Collapse / expand toggle tab on the edge */}
      <button
        onClick={() => setCollapsed((v) => !v)}
        title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        className="flex-shrink-0 self-center -ml-px z-10 flex h-8 w-4 items-center justify-center border border-gray-200 bg-white text-gray-400 hover:text-gray-700 shadow-sm rounded-r-md text-xs"
      >
        {collapsed ? "›" : "‹"}
      </button>

      {/* Main content — only this scrolls */}
      <main className="flex-1 overflow-auto p-6">
        <Outlet />
      </main>

      {toast && <Toast message={toast} onDismiss={() => {}} />}
    </div>
  );
}
