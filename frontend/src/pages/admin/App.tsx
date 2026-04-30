import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "../../lib/queryClient";
import { AuthProvider } from "../../lib/auth";
import AdminLayout from "./layout/AdminLayout";
import LoginPage from "./auth/LoginPage";
import ProtectedRoute from "./auth/ProtectedRoute";
import EmployeesPage from "./employees/EmployeesPage";
import ServicesPage from "./services/ServicesPage";
import CustomersPage from "./customers/CustomersPage";
import AppointmentsPage from "./appointments/AppointmentsPage";
import AvailabilityPage from "./availability/AvailabilityPage";
import LiveQueuePage from "./live-queue/LiveQueuePage";
import TemplatesPage from "./templates/TemplatesPage";
import BlastsPage from "./blasts/BlastsPage";
import OutletsPage from "./outlets/OutletsPage";
import "../../index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Navigate to="/admin" replace />} />
            <Route path="/admin/login" element={<LoginPage />} />
            <Route path="/admin" element={<ProtectedRoute><AdminLayout /></ProtectedRoute>}>
              <Route index element={<Navigate to="/admin/appointments" replace />} />
              <Route path="employees" element={<EmployeesPage />} />
              <Route path="services" element={<ServicesPage />} />
              <Route path="customers" element={<CustomersPage />} />
              <Route path="appointments" element={<AppointmentsPage />} />
              <Route path="availability" element={<AvailabilityPage />} />
              <Route path="live-queue" element={<LiveQueuePage />} />
              <Route path="templates" element={<TemplatesPage />} />
              <Route path="blasts" element={<BlastsPage />} />
              <Route path="outlets" element={<OutletsPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  </StrictMode>,
);
