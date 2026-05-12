import { useState } from "react";
import { Outlet, NavLink, useNavigate, useLocation } from "react-router-dom";
import {
  Building2,
  CalendarOff,
  Users,
  Briefcase,
  UserCircle,
  MessageSquareWarning,
  FileText,
  Megaphone,
  ShieldUser,
  CalendarCheck,
  CalendarClock,
  LogOut,
} from "lucide-react";
import { Toaster } from "sonner";
import { useAuth, type UserRole } from "../../../lib/auth";
import { useOutlet } from "../../../lib/outletContext";
import api from "../../../api/axios-instance";
import { Badge } from "../../../components/ui";
import { useSSE } from "../../../lib/useSSE";

interface NavItem {
  to: string;
  label: string;
  roles: UserRole[];
  Icon: React.ComponentType<{ className?: string }>;
}

const allNavItems: NavItem[] = [
  { to: "/admin/outlets",       label: "Outlets",      roles: ["admin"],                         Icon: Building2 },
  { to: "/admin/closures",      label: "Closures",     roles: ["admin"],                         Icon: CalendarOff },
  { to: "/admin/employees",     label: "Employees",    roles: ["admin", "outlet_admin"],          Icon: Users },
  { to: "/admin/services",      label: "Services",     roles: ["admin", "outlet_admin"],          Icon: Briefcase },
  { to: "/admin/customers",     label: "Customers",    roles: ["admin", "outlet_admin"],          Icon: UserCircle },
  { to: "/admin/live-queue",    label: "Live Queue",   roles: ["admin", "outlet_admin"],          Icon: MessageSquareWarning },
  { to: "/admin/templates",     label: "Templates",    roles: ["admin"],                         Icon: FileText },
  { to: "/admin/blasts",        label: "Blasts",       roles: ["admin"],                         Icon: Megaphone },
  { to: "/admin/users",         label: "Users",        roles: ["admin"],                         Icon: ShieldUser },
  // Outlet view items
  { to: "/outlet/appointments", label: "Appointments", roles: ["admin", "outlet_admin", "staff"],         Icon: CalendarCheck },
  { to: "/outlet/employees",    label: "Employees",    roles: ["admin", "outlet_admin"],                  Icon: Users },
  { to: "/outlet/services",     label: "Services",     roles: ["admin", "outlet_admin"],                  Icon: Briefcase },
  { to: "/outlet/customers",    label: "Customers",    roles: ["admin", "outlet_admin"],                  Icon: UserCircle },
  { to: "/outlet/availability", label: "Availability", roles: ["admin", "outlet_admin"],                  Icon: CalendarClock },
  { to: "/outlet/closures",    label: "Closures",     roles: ["admin", "outlet_admin"],                  Icon: CalendarOff },
  { to: "/outlet/live-queue",   label: "Live Queue",   roles: ["admin", "outlet_admin"],                  Icon: MessageSquareWarning },
  { to: "/staff/appointments",  label: "Appointments", roles: ["staff"],                         Icon: CalendarCheck },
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
      <label className="block text-xs text-muted-foreground mb-0.5">Outlet</label>
      <select
        value={selectedOutletId ?? ""}
        onChange={(e) => setSelectedOutletId(e.target.value)}
        className="w-full text-xs border border-border rounded px-2 py-1.5 bg-background focus:outline-none focus:ring-1 focus:ring-ring"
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
    <div className="flex items-center gap-2 px-6 py-2 bg-primary text-primary-foreground text-sm border-b border-primary/20 shrink-0">
      <span className="text-primary-foreground/60 text-xs uppercase tracking-wide font-medium">Outlet</span>
      <span className="font-semibold">{selectedOutletName}</span>
    </div>
  );
}

export default function AdminLayout() {
  const { user, clearToken } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const { pendingCount } = useSSE();
  const [collapsed, setCollapsed] = useState(false);
  const isOutlet = location.pathname.startsWith("/outlet");
  const isStaff  = location.pathname.startsWith("/staff");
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
    <div className="flex h-screen overflow-hidden bg-background">
      <aside
        className={`relative flex-shrink-0 flex flex-col h-full bg-card border-r border-border transition-all duration-200 ${
          collapsed ? "w-0 overflow-hidden border-r-0" : "w-60"
        }`}
      >
        <div className="flex items-center border-b border-border h-14 px-6">
          <h1 className="text-lg font-bold truncate">Halo</h1>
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
                  isActive ? "bg-primary/10 text-primary font-medium" : "text-muted-foreground hover:bg-muted"
                }`
              }
            >
              <item.Icon className="shrink-0 size-4" />
              <span>{item.label}</span>
              {item.label === "Live Queue" && pendingCount > 0 && (
                <Badge variant="destructive" className="ml-auto">
                  {pendingCount}
                </Badge>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="flex-shrink-0 border-t border-border p-3">
          <button
            onClick={handleLogout}
            className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
          >
            <LogOut className="shrink-0 size-4" />
            Sign Out
          </button>
        </div>
      </aside>

      <button
        onClick={() => setCollapsed((v) => !v)}
        title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        className="flex-shrink-0 self-center -ml-px z-10 flex h-8 w-4 items-center justify-center border border-border bg-card text-muted-foreground hover:text-foreground shadow-sm rounded-r-md text-xs"
      >
        {collapsed ? "›" : "‹"}
      </button>

      <div className="flex-1 flex flex-col overflow-hidden">
        {hasOutletContext && <OutletBanner />}
        <main className="flex-1 overflow-auto p-6">
          <Outlet />
        </main>
      </div>

      <Toaster position="bottom-right" />
    </div>
  );
}
