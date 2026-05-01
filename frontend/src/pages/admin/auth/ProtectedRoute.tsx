import { type ReactNode } from "react";
import { Navigate } from "react-router-dom";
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
  if (!token) return <Navigate to="/admin/login" replace />;
  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    return <Navigate to={roleHome(user.role)} replace />;
  }
  return <>{children}</>;
}
