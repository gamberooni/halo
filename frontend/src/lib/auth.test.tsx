import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import { AuthProvider, RequireRole, useAuth, getAuthToken, _setAuthTokenForTesting } from "./auth";

// ── Helpers ──────────────────────────────────────────────────────────────────

function TestConsumer() {
  const { user, token } = useAuth();
  return (
    <div>
      <span data-testid="token">{String(token)}</span>
      <span data-testid="user">{user ? user.email : "null"}</span>
      <span data-testid="role">{user ? user.role : "null"}</span>
    </div>
  );
}

function SetTokenButton({ token, email }: { token: string; email: string }) {
  const { setToken } = useAuth();
  return (
    <button
      onClick={() =>
        setToken(token, {
          id: "u1",
          email,
          role: "admin",
          employee_id: null,
          employee_name: null,
          must_change_password: false,
          outlet_ids: [],
        })
      }
    >
      set
    </button>
  );
}

function ClearTokenButton() {
  const { clearToken } = useAuth();
  return <button onClick={clearToken}>clear</button>;
}

// ── AuthProvider ──────────────────────────────────────────────────────────────

describe("AuthProvider", () => {
  beforeEach(() => {
    localStorage.clear();
    _setAuthTokenForTesting(null);
  });

  it("provides null token and user by default", () => {
    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );
    expect(screen.getByTestId("token").textContent).toBe("null");
    expect(screen.getByTestId("user").textContent).toBe("null");
  });

  it("restores token and user from localStorage on mount", () => {
    localStorage.setItem("halo_auth_token", "stored-token");
    localStorage.setItem(
      "halo_auth_user",
      JSON.stringify({
        id: "u1",
        email: "restore@test.com",
        role: "staff",
        employee_id: null,
        employee_name: null,
        must_change_password: false,
        outlet_ids: [],
      }),
    );
    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );
    expect(screen.getByTestId("token").textContent).toBe("stored-token");
    expect(screen.getByTestId("user").textContent).toBe("restore@test.com");
  });

  it("handles corrupted localStorage user gracefully", () => {
    localStorage.setItem("halo_auth_user", "not-json{{{");
    expect(() =>
      render(
        <AuthProvider>
          <TestConsumer />
        </AuthProvider>,
      ),
    ).not.toThrow();
    expect(screen.getByTestId("user").textContent).toBe("null");
  });
});

// ── setToken ──────────────────────────────────────────────────────────────────

describe("setToken", () => {
  beforeEach(() => {
    localStorage.clear();
    _setAuthTokenForTesting(null);
  });

  it("persists token to localStorage and module-level auth token", async () => {
    render(
      <AuthProvider>
        <TestConsumer />
        <SetTokenButton token="tok123" email="set@test.com" />
      </AuthProvider>,
    );
    await act(async () => {
      screen.getByRole("button", { name: "set" }).click();
    });
    expect(localStorage.getItem("halo_auth_token")).toBe("tok123");
    expect(getAuthToken()).toBe("tok123");
    expect(screen.getByTestId("token").textContent).toBe("tok123");
    expect(screen.getByTestId("user").textContent).toBe("set@test.com");
  });

  it("removes token from localStorage when called with null", async () => {
    localStorage.setItem("halo_auth_token", "tok-to-remove");
    render(
      <AuthProvider>
        <TestConsumer />
        <ClearTokenButton />
      </AuthProvider>,
    );
    await act(async () => {
      screen.getByRole("button", { name: "clear" }).click();
    });
    expect(localStorage.getItem("halo_auth_token")).toBeNull();
    expect(getAuthToken()).toBeNull();
    expect(screen.getByTestId("token").textContent).toBe("null");
    expect(screen.getByTestId("user").textContent).toBe("null");
  });
});

// ── clearToken ────────────────────────────────────────────────────────────────

describe("clearToken", () => {
  beforeEach(() => {
    localStorage.clear();
    _setAuthTokenForTesting(null);
  });

  it("clears both token and user from localStorage", async () => {
    localStorage.setItem("halo_auth_token", "tok");
    localStorage.setItem("halo_auth_user", JSON.stringify({ id: "u1", email: "e@e.com" }));
    render(
      <AuthProvider>
        <TestConsumer />
        <ClearTokenButton />
      </AuthProvider>,
    );
    await act(async () => {
      screen.getByRole("button", { name: "clear" }).click();
    });
    expect(localStorage.getItem("halo_auth_token")).toBeNull();
    expect(localStorage.getItem("halo_auth_user")).toBeNull();
    expect(getAuthToken()).toBeNull();
  });
});

// ── useAuth outside provider ──────────────────────────────────────────────────

describe("useAuth", () => {
  it("throws when used outside AuthProvider", () => {
    // Suppress React's error boundary console.error noise in tests
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    expect(() => render(<TestConsumer />)).toThrow(
      "useAuth must be used within AuthProvider",
    );
    spy.mockRestore();
  });
});

// ── RequireRole ───────────────────────────────────────────────────────────────

describe("RequireRole", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("renders nothing when there is no user", () => {
    const { container } = render(
      <AuthProvider>
        <RequireRole role="admin">
          <span>Admin content</span>
        </RequireRole>
      </AuthProvider>,
    );
    expect(container.textContent).toBe("");
  });

  it("renders children when role matches", async () => {
    render(
      <AuthProvider>
        <SetTokenButton token="tok" email="a@a.com" />
        <RequireRole role="admin">
          <span>Admin content</span>
        </RequireRole>
      </AuthProvider>,
    );
    await act(async () => {
      screen.getByRole("button", { name: "set" }).click();
    });
    expect(screen.getByText("Admin content")).toBeInTheDocument();
  });

  it("renders nothing when role does not match", async () => {
    render(
      <AuthProvider>
        <SetTokenButton token="tok" email="a@a.com" />
        <RequireRole role="staff">
          <span>Staff only</span>
        </RequireRole>
      </AuthProvider>,
    );
    await act(async () => {
      screen.getByRole("button", { name: "set" }).click();
    });
    expect(screen.queryByText("Staff only")).not.toBeInTheDocument();
  });
});
