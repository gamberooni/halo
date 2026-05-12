import { type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth, type UserRole } from "../../../lib/auth";

function roleHome(role: UserRole): string {
  if (role === "admin") return "/admin";
  if (role === "outlet_admin") return "/outlet/appointments";
  if (role === "staff") return "/staff/appointments";
  return "/admin/login";
}

export default function ProtectedRoute({
  children,
  allowedRoles,
}: {
  children: ReactNode;
  allowedRoles?: UserRole[];
}) {
  const { token, user } = useAuth();
  const location = useLocation();
  if (!token) return <Navigate to="/admin/login" replace />;
  if (user?.must_change_password && location.pathname !== "/admin/change-password") {
    return <Navigate to="/admin/change-password" replace />;
  }
  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    return <Navigate to={roleHome(user.role)} replace />;
  }
  return <>{children}</>;
}
