import { useState } from "react";
import { Outlet, NavLink, useNavigate, useLocation } from "react-router-dom";
import { useAuth, type UserRole } from "../../../lib/auth";
import { useOutlet } from "../../../lib/outletContext";
import api from "../../../api/axios-instance";
import { Badge, Toast } from "../../../components/ui";
import { useSSE } from "../../../lib/useSSE";

interface NavItem {
  to: string;
  label: string;
  roles: UserRole[];
}

const allNavItems: NavItem[] = [
  { to: "/admin/outlets",       label: "Outlets",      roles: ["admin"] },
  { to: "/admin/closures",      label: "Closures",     roles: ["admin"] },
  { to: "/admin/employees",     label: "Employees",    roles: ["admin", "outlet_admin"] },
  { to: "/admin/services",      label: "Services",     roles: ["admin", "outlet_admin"] },
  { to: "/admin/customers",     label: "Customers",    roles: ["admin", "outlet_admin"] },
  { to: "/admin/live-queue",    label: "Live Queue",   roles: ["admin", "outlet_admin"] },
  { to: "/admin/templates",     label: "Templates",    roles: ["admin"] },
  { to: "/admin/blasts",        label: "Blasts",       roles: ["admin"] },
  { to: "/admin/users",         label: "Users",        roles: ["admin"] },
  // Outlet view items
  { to: "/outlet/appointments", label: "Appointments", roles: ["outlet_admin", "staff"] },
  { to: "/outlet/employees",    label: "Employees",    roles: ["outlet_admin"] },
  { to: "/outlet/services",     label: "Services",     roles: ["outlet_admin"] },
  { to: "/outlet/customers",    label: "Customers",    roles: ["outlet_admin"] },
  { to: "/outlet/availability", label: "Availability", roles: ["outlet_admin"] },
  { to: "/outlet/live-queue",   label: "Live Queue",   roles: ["outlet_admin"] },
  { to: "/staff/appointments",  label: "Appointments", roles: ["staff"] },
];

/** Only rendered inside OutletProvider — safe to call useOutlet() here. */
function OutletSwitcher() {
  const { user } = useAuth();
  const { selectedOutletId, setSelectedOutletId, outletList } = useOutlet();

  const switchableOutlets =
    user?.role === "admin"
      ? outletList
      : outletList.filter((o) => user?.outlet_ids?.includes(o.id));

  if (switchableOutlets.length === 0) return null;

  return (
    <div className="px-3 pt-2">
      <label className="block text-xs text-gray-400 mb-0.5">Outlet</label>
      <select
        value={selectedOutletId ?? ""}
        onChange={(e) => setSelectedOutletId(e.target.value)}
        className="w-full text-xs border border-gray-300 rounded px-2 py-1.5 bg-white focus:outline-none focus:ring-1 focus:ring-gray-400"
      >
        {switchableOutlets.map((o) => (
          <option key={o.id} value={o.id}>
            {o.name}
          </option>
        ))}
      </select>
    </div>
  );
}

/** Only rendered inside OutletProvider when admin is in outlet view. */
function AdminReturnButton() {
  const navigate = useNavigate();
  const { user } = useAuth();
  if (user?.role !== "admin") return null;
  return (
    <div className="px-3 pt-2">
      <button
        onClick={() => navigate("/admin")}
        className="w-full text-xs text-blue-600 hover:text-blue-800 border border-blue-200 rounded px-2 py-1"
      >
        ← Return to Admin Dashboard
      </button>
    </div>
  );
}

/** Banner shown at the top of the main content area when in outlet view. */
function OutletBanner() {
  const { selectedOutletName } = useOutlet();
  if (!selectedOutletName) return null;
  return (
    <div className="flex items-center gap-2 px-6 py-2 bg-gray-900 text-white text-sm border-b border-gray-700 shrink-0">
      <span className="text-gray-400 text-xs uppercase tracking-wide font-medium">Outlet</span>
      <span className="font-semibold">{selectedOutletName}</span>
    </div>
  );
}

export default function AdminLayout() {
  const { user, clearToken } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const { pendingCount, toast } = useSSE();
  const [collapsed, setCollapsed] = useState(false);
  const isOutlet = location.pathname.startsWith("/outlet");
  const isStaff  = location.pathname.startsWith("/staff");
  // Both outlet and staff views have OutletProvider mounted and show outlet UI
  const hasOutletContext = isOutlet || isStaff;

  const visibleItems = allNavItems.filter((item) => {
    if (!user) return false;
    if (!item.roles.includes(user.role)) return false;
    if (user.role === "admin" && isOutlet) return item.to.startsWith("/outlet");
    if (user.role === "admin") return item.to.startsWith("/admin");
    if (user.role === "outlet_admin") return item.to.startsWith("/outlet");
    if (user.role === "staff") return item.to.startsWith("/staff");
    return false;
  });

  async function handleLogout() {
    await api.post("/auth/logout");
    clearToken();
    navigate("/admin/login");
  }

  return (
    <div className="flex h-screen overflow-hidden bg-gray-50">
      <aside
        className={`relative flex-shrink-0 flex flex-col h-full bg-white border-r border-gray-200 transition-all duration-200 ${
          collapsed ? "w-0 overflow-hidden border-r-0" : "w-60"
        }`}
      >
        <div className="flex items-center border-b border-gray-200 h-14 px-6">
          <h1 className="text-lg font-bold truncate">Booking Agent</h1>
        </div>

        {hasOutletContext && <AdminReturnButton />}
        {hasOutletContext && <OutletSwitcher />}

        <nav className="flex-1 overflow-y-auto p-2 space-y-1">
          {visibleItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.label === "Appointments"}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive ? "bg-gray-100 font-medium" : "text-gray-600 hover:bg-gray-50"
                }`
              }
            >
              <span>{item.label}</span>
              {item.label === "Live Queue" && pendingCount > 0 && (
                <Badge variant="destructive" className="ml-auto">
                  {pendingCount}
                </Badge>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="flex-shrink-0 border-t border-gray-200 p-3">
          <button
            onClick={handleLogout}
            className="text-sm text-gray-500 hover:text-gray-700"
          >
            Sign Out
          </button>
        </div>
      </aside>

      <button
        onClick={() => setCollapsed((v) => !v)}
        title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        className="flex-shrink-0 self-center -ml-px z-10 flex h-8 w-4 items-center justify-center border border-gray-200 bg-white text-gray-400 hover:text-gray-700 shadow-sm rounded-r-md text-xs"
      >
        {collapsed ? "›" : "‹"}
      </button>

      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Outlet name banner — visible in outlet and staff views */}
        {hasOutletContext && <OutletBanner />}

        <main className="flex-1 overflow-auto p-6">
          <Outlet />
        </main>
      </div>

      {toast && <Toast message={toast} onDismiss={() => {}} />}
    </div>
  );
}
