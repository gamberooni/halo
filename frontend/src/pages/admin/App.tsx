/* eslint-disable react-refresh/only-export-components */
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { queryClient } from "../../lib/queryClient";
import { AuthProvider, useRefreshAuth } from "../../lib/auth";
import { OutletProvider } from "../../lib/outletContext";
import { AppConfigProvider } from "../../lib/appConfig";
import DevToolbar from "../../components/DevToolbar";
import AdminLayout from "./layout/AdminLayout";
import LoginPage from "./auth/LoginPage";
import ProtectedRoute from "./auth/ProtectedRoute";
import EmployeesPage from "./employees/EmployeesPage";
import ServicesPage from "./services/ServicesPage";
import CustomersPage from "./customers/CustomersPage";
import LiveQueuePage from "./live-queue/LiveQueuePage";
import TemplatesPage from "./templates/TemplatesPage";
import BlastsPage from "./blasts/BlastsPage";
import OutletsPage from "./outlets/OutletsPage";
import ClosuresPage from "./closures/ClosuresPage";
import ChangePasswordPage from "./auth/ChangePasswordPage";
import UsersPage from "./users/UsersPage";
import {
  OutletAppointmentsPage,
  OutletEmployeesPage,
  OutletServicesPageWrapper,
  OutletCustomersPage,
  OutletAvailabilityPage,
  OutletLiveQueuePage,
  OutletClosuresPage,
} from "../../pages/outlet/OutletPages";
import { StaffAppointmentsPage } from "../../pages/staff/StaffPages";
import OutletSelectPage from "../../pages/outlet/OutletSelectPage";
import "../../index.css";

function AdminShell() {
  useRefreshAuth();
  return (
    <ProtectedRoute allowedRoles={["admin"]}>
      <AdminLayout />
    </ProtectedRoute>
  );
}

function OutletShell() {
  useRefreshAuth();
  return (
    <ProtectedRoute allowedRoles={["admin", "outlet_admin"]}>
      <OutletProvider>
        <AdminLayout />
      </OutletProvider>
    </ProtectedRoute>
  );
}

function StaffShell() {
  useRefreshAuth();
  return (
    <ProtectedRoute allowedRoles={["admin", "outlet_admin", "staff"]}>
      <OutletProvider>
        <AdminLayout />
      </OutletProvider>
    </ProtectedRoute>
  );
}

const rootEl = document.getElementById("root");
if (!rootEl) throw new Error("Root element not found");
createRoot(rootEl).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <AppConfigProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
            <Route path="/" element={<Navigate to="/admin" replace />} />
            <Route path="/admin/login" element={<LoginPage />} />
            <Route path="/admin/change-password" element={<ProtectedRoute><ChangePasswordPage /></ProtectedRoute>} />

            <Route path="/admin" element={<AdminShell />}>
              <Route index element={<Navigate to="/admin/outlets" replace />} />
              <Route path="employees" element={<EmployeesPage />} />
              <Route path="services" element={<ServicesPage />} />
              <Route path="customers" element={<CustomersPage />} />
              <Route path="live-queue" element={<LiveQueuePage />} />
              <Route path="templates" element={<TemplatesPage />} />
              <Route path="blasts" element={<BlastsPage />} />
              <Route path="outlets" element={<OutletsPage />} />
              <Route path="closures" element={<ClosuresPage />} />
              <Route path="users" element={<UsersPage />} />
            </Route>

            <Route path="/outlet" element={<OutletShell />}>
              <Route path="select" element={<OutletSelectPage />} />
              <Route index element={<Navigate to="/outlet/appointments" replace />} />
              <Route path="appointments" element={<OutletAppointmentsPage />} />
              <Route path="employees" element={<OutletEmployeesPage />} />
              <Route path="services" element={<OutletServicesPageWrapper />} />
              <Route path="customers" element={<OutletCustomersPage />} />
              <Route path="availability" element={<OutletAvailabilityPage />} />
              <Route path="live-queue" element={<OutletLiveQueuePage />} />
              <Route path="closures" element={<OutletClosuresPage />} />
            </Route>

            <Route path="/staff" element={<StaffShell />}>
              <Route index element={<Navigate to="/staff/appointments" replace />} />
              <Route path="appointments" element={<StaffAppointmentsPage />} />
            </Route>
          </Routes>
            <DevToolbar />
            <Toaster />
          </BrowserRouter>
        </AuthProvider>
      </AppConfigProvider>
    </QueryClientProvider>
  </StrictMode>,
);
