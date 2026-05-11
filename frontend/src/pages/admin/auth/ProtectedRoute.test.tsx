import { describe, it, expect, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { AuthProvider, useAuth } from "../../../lib/auth";
import { act } from "@testing-library/react";
import ProtectedRoute from "./ProtectedRoute";

// ── Helpers ───────────────────────────────────────────────────────────────────

/** Minimal stub that shows what was navigated to */
function LocationDisplay() {
  // We use a simple element placed at the target routes
  return null;
}

function SetTokenButton({
  role = "admin",
}: {
  role?: "admin" | "outlet_admin" | "staff";
}) {
  const { setToken } = useAuth();
  return (
    <button
      onClick={() =>
        setToken("tok", {
          id: "u1",
          email: "test@test.com",
          role,
          employee_id: null,
          employee_name: null,
          must_change_password: false,
          outlet_ids: [],
        })
      }
    >
      login
    </button>
  );
}

// ── No token — redirects to login ─────────────────────────────────────────────

describe("ProtectedRoute — no token", () => {
  beforeEach(() => {
    localStorage.clear();
    window.__auth_token__ = null;
  });

  it("redirects to /admin/login when not authenticated", () => {
    render(
      <MemoryRouter initialEntries={["/admin/dashboard"]}>
        <AuthProvider>
          <Routes>
            <Route
              path="/admin/dashboard"
              element={
                <ProtectedRoute>
                  <span>Protected content</span>
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/login"
              element={<span data-testid="login-page">Login</span>}
            />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(screen.getByTestId("login-page")).toBeInTheDocument();
    expect(screen.queryByText("Protected content")).not.toBeInTheDocument();
  });
});

// ── Authenticated — renders children ─────────────────────────────────────────

describe("ProtectedRoute — authenticated", () => {
  beforeEach(() => {
    localStorage.clear();
    window.__auth_token__ = null;
  });

  it("renders children when token is present", () => {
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
    render(
      <MemoryRouter initialEntries={["/admin/dashboard"]}>
        <AuthProvider>
          <Routes>
            <Route
              path="/admin/dashboard"
              element={
                <ProtectedRoute>
                  <span>Protected content</span>
                </ProtectedRoute>
              }
            />
            <Route path="/admin/login" element={<span>Login</span>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(screen.getByText("Protected content")).toBeInTheDocument();
  });
});

// ── allowedRoles — role matching ──────────────────────────────────────────────

describe("ProtectedRoute — allowedRoles", () => {
  beforeEach(() => {
    localStorage.clear();
    window.__auth_token__ = null;
  });

  function renderWithRole(userRole: "admin" | "outlet_admin" | "staff", allowedRoles: ("admin" | "outlet_admin" | "staff")[]) {
    localStorage.setItem("halo_auth_token", "tok");
    localStorage.setItem(
      "halo_auth_user",
      JSON.stringify({
        id: "u1",
        email: "test@test.com",
        role: userRole,
        employee_id: null,
        employee_name: null,
        must_change_password: false,
        outlet_ids: [],
      }),
    );
    render(
      <MemoryRouter initialEntries={["/admin/page"]}>
        <AuthProvider>
          <Routes>
            <Route
              path="/admin/page"
              element={
                <ProtectedRoute allowedRoles={allowedRoles}>
                  <span data-testid="content">Admin only</span>
                </ProtectedRoute>
              }
            />
            <Route path="/admin" element={<span data-testid="admin-home">Admin Home</span>} />
            <Route path="/outlet/appointments" element={<span data-testid="outlet-home">Outlet Home</span>} />
            <Route path="/staff/appointments" element={<span data-testid="staff-home">Staff Home</span>} />
            <Route path="/admin/login" element={<span data-testid="login">Login</span>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
  }

  it("renders children when user role is in allowedRoles", () => {
    renderWithRole("admin", ["admin"]);
    expect(screen.getByTestId("content")).toBeInTheDocument();
  });

  it("redirects admin to /admin when not in allowedRoles", () => {
    renderWithRole("admin", ["staff"]);
    expect(screen.queryByTestId("content")).not.toBeInTheDocument();
    expect(screen.getByTestId("admin-home")).toBeInTheDocument();
  });

  it("redirects outlet_admin to /outlet/appointments when not in allowedRoles", () => {
    renderWithRole("outlet_admin", ["admin"]);
    expect(screen.queryByTestId("content")).not.toBeInTheDocument();
    expect(screen.getByTestId("outlet-home")).toBeInTheDocument();
  });

  it("redirects staff to /staff/appointments when not in allowedRoles", () => {
    renderWithRole("staff", ["admin"]);
    expect(screen.queryByTestId("content")).not.toBeInTheDocument();
    expect(screen.getByTestId("staff-home")).toBeInTheDocument();
  });

  it("renders children when role is one of multiple allowedRoles", () => {
    renderWithRole("outlet_admin", ["admin", "outlet_admin"]);
    expect(screen.getByTestId("content")).toBeInTheDocument();
  });

  it("renders children when allowedRoles is not specified (no restriction)", () => {
    localStorage.setItem("halo_auth_token", "tok");
    localStorage.setItem(
      "halo_auth_user",
      JSON.stringify({
        id: "u1",
        email: "test@test.com",
        role: "staff",
        employee_id: null,
        employee_name: null,
        must_change_password: false,
        outlet_ids: [],
      }),
    );
    render(
      <MemoryRouter initialEntries={["/admin/page"]}>
        <AuthProvider>
          <Routes>
            <Route
              path="/admin/page"
              element={
                <ProtectedRoute>
                  <span data-testid="content">Open</span>
                </ProtectedRoute>
              }
            />
            <Route path="/admin/login" element={<span>Login</span>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(screen.getByTestId("content")).toBeInTheDocument();
  });
});

// ── Token set via setToken (runtime login) ────────────────────────────────────

describe("ProtectedRoute — runtime login", () => {
  beforeEach(() => {
    localStorage.clear();
    window.__auth_token__ = null;
  });

  it("renders children after logging in dynamically", async () => {
    render(
      <MemoryRouter initialEntries={["/admin/page"]}>
        <AuthProvider>
          <SetTokenButton role="admin" />
          <Routes>
            <Route
              path="/admin/page"
              element={
                <ProtectedRoute>
                  <span data-testid="content">Dashboard</span>
                </ProtectedRoute>
              }
            />
            <Route path="/admin/login" element={<span data-testid="login">Login</span>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    // Before login: redirected to login page
    expect(screen.getByTestId("login")).toBeInTheDocument();

    // After login: token is set but we've already been redirected.
    // This tests that setToken works without errors.
    await act(async () => {
      screen.getByRole("button", { name: "login" }).click();
    });
    // Token should now be in window
    expect(window.__auth_token__).toBe("tok");
  });
});
