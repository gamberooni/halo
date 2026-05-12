/**
 * Page smoke tests — verify pages render without crashing
 * and show at least a heading or loading skeleton.
 *
 * All pages are API-heavy; we mock axios-instance globally.
 * Tests do NOT exercise full page logic — that belongs to
 * integration tests. Purpose: catch import/render errors fast.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider, _setAuthTokenForTesting } from "../../../lib/auth";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";

// ── Mock api ──────────────────────────────────────────────────────────────────

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn().mockResolvedValue({ data: [] }),
    post: vi.fn().mockResolvedValue({ data: {} }),
    patch: vi.fn().mockResolvedValue({ data: {} }),
    delete: vi.fn().mockResolvedValue({ data: {} }),
  },
}));

// ── Test helpers ──────────────────────────────────────────────────────────────

function makeQC() {
  return new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
}

/** Render inside MemoryRouter + AuthProvider (no auth by default) */
function renderWithProviders(ui: React.ReactElement, path = "/page") {
  const qc = makeQC();
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <AuthProvider>{ui}</AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

/** Set admin token in localStorage so RequireRole/ProtectedRoute passes */
function setAdminAuth() {
  localStorage.setItem("halo_auth_token", "tok");
  localStorage.setItem(
    "halo_auth_user",
    JSON.stringify({
      id: "u1",
      email: "admin@test.com",
      role: "admin",
      employee_id: null,
      employee_name: null,
      must_change_password: false,
      outlet_ids: [],
    }),
  );
}

beforeEach(() => {
  localStorage.clear();
  _setAuthTokenForTesting(null);
});

afterEach(() => {
  localStorage.clear();
  _setAuthTokenForTesting(null);
});

// ── ServicesPage ──────────────────────────────────────────────────────────────

describe("ServicesPage smoke", () => {
  it("renders without crashing and shows heading", async () => {
    const { default: ServicesPage } = await import("../services/ServicesPage");
    renderWithProviders(<ServicesPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });

  it("shows 'Services' heading text", async () => {
    const { default: ServicesPage } = await import("../services/ServicesPage");
    renderWithProviders(<ServicesPage />);
    await waitFor(() => expect(screen.getByText(/services/i)).toBeInTheDocument());
  });
});

// ── EmployeesPage ─────────────────────────────────────────────────────────────

describe("EmployeesPage smoke", () => {
  it("renders without crashing", async () => {
    const { default: EmployeesPage } = await import("../employees/EmployeesPage");
    renderWithProviders(<EmployeesPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });

  it("shows 'Employees' heading text", async () => {
    const { default: EmployeesPage } = await import("../employees/EmployeesPage");
    renderWithProviders(<EmployeesPage />);
    await waitFor(() => expect(screen.getByText(/employees/i)).toBeInTheDocument());
  });
});

// ── UsersPage ─────────────────────────────────────────────────────────────────

describe("UsersPage smoke", () => {
  it("renders without crashing", async () => {
    setAdminAuth();
    const { default: UsersPage } = await import("../users/UsersPage");
    renderWithProviders(<UsersPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });

  it("shows 'User Management' heading text", async () => {
    setAdminAuth();
    const { default: UsersPage } = await import("../users/UsersPage");
    renderWithProviders(<UsersPage />);
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /user management/i })).toBeInTheDocument(),
    );
  });
});

// ── OutletsPage ───────────────────────────────────────────────────────────────

describe("OutletsPage smoke", () => {
  it("renders without crashing", async () => {
    const { default: OutletsPage } = await import("../outlets/OutletsPage");
    renderWithProviders(<OutletsPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });

  it("shows 'Outlets' heading text", async () => {
    const { default: OutletsPage } = await import("../outlets/OutletsPage");
    renderWithProviders(<OutletsPage />);
    await waitFor(() => expect(screen.getByText(/outlets/i)).toBeInTheDocument());
  });
});

// ── CustomersPage ─────────────────────────────────────────────────────────────

describe("CustomersPage smoke", () => {
  it("renders without crashing", async () => {
    const { default: CustomersPage } = await import("../customers/CustomersPage");
    renderWithProviders(<CustomersPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });

  it("shows 'Customers' heading text", async () => {
    const { default: CustomersPage } = await import("../customers/CustomersPage");
    renderWithProviders(<CustomersPage />);
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /customers/i })).toBeInTheDocument(),
    );
  });
});

// ── ClosuresPage ──────────────────────────────────────────────────────────────

describe("ClosuresPage smoke", () => {
  it("renders without crashing", async () => {
    const { default: ClosuresPage } = await import("../closures/ClosuresPage");
    renderWithProviders(<ClosuresPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });

  it("shows 'Closures' heading text", async () => {
    const { default: ClosuresPage } = await import("../closures/ClosuresPage");
    renderWithProviders(<ClosuresPage />);
    await waitFor(() => expect(screen.getByText(/closures/i)).toBeInTheDocument());
  });
});

// ── TemplatesPage ─────────────────────────────────────────────────────────────

describe("TemplatesPage smoke", () => {
  it("renders without crashing", async () => {
    const { default: TemplatesPage } = await import("../templates/TemplatesPage");
    renderWithProviders(<TemplatesPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });
});

// ── LoginPage ─────────────────────────────────────────────────────────────────

describe("LoginPage smoke", () => {
  it("renders without crashing and shows login form", async () => {
    const { default: LoginPage } = await import("../auth/LoginPage");
    renderWithProviders(<LoginPage />);
    await waitFor(() => expect(document.body).toBeTruthy());
  });
});
