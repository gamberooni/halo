import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent, act } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../lib/auth";
import { AppConfigProvider } from "../lib/appConfig";

// Mock axios-instance using vi.hoisted to avoid hoisting issues
const mockApi = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));
vi.mock("../api/axios-instance", () => ({ default: mockApi }));

// ── Helpers ───────────────────────────────────────────────────────────────────

function setAdminAuth(email = "admin@glowspa.com") {
  const user = {
    id: "u1",
    email,
    role: "admin",
    employee_id: null,
    employee_name: null,
    must_change_password: false,
    outlet_ids: [],
  };
  localStorage.setItem("halo_auth_token", "tok");
  localStorage.setItem("halo_auth_user", JSON.stringify(user));
  window.__auth_token__ = "tok";
}

async function renderDevToolbar(is_dev: boolean) {
  const { default: DevToolbar } = await import("./DevToolbar");

  mockApi.get.mockResolvedValue({ data: { app_env: is_dev ? "dev" : "prod", is_dev } });

  let result!: ReturnType<typeof render>;
  await act(async () => {
    result = render(
      <MemoryRouter>
        <AuthProvider>
          <AppConfigProvider>
            <DevToolbar />
          </AppConfigProvider>
        </AuthProvider>
      </MemoryRouter>,
    );
  });
  return result;
}

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  window.__auth_token__ = null;
});

afterEach(() => {
  localStorage.clear();
  window.__auth_token__ = null;
});

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("DevToolbar", () => {
  describe("visibility guard", () => {
    it("renders nothing when is_dev is false (prod mode)", async () => {
      const { container } = await renderDevToolbar(false);

      await waitFor(() => {
        expect(mockApi.get).toHaveBeenCalledWith("/app/config");
      });
      // Component returns null in prod mode
      expect(container.firstChild).toBeNull();
    });

    it("renders the floating button when is_dev is true", async () => {
      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
    });
  });

  describe("floating button", () => {
    it("shows 'dev' label when no user logged in", async () => {
      await renderDevToolbar(true);

      await waitFor(() => {
        const btn = screen.getByTitle("Dev role switcher");
        expect(btn.textContent).toMatch(/dev/i);
      });
    });

    it("shows current role when user is logged in", async () => {
      setAdminAuth();
      await renderDevToolbar(true);

      await waitFor(() => {
        const btn = screen.getByTitle("Dev role switcher");
        expect(btn.textContent).toMatch(/admin/i);
      });
    });
  });

  describe("role switcher panel", () => {
    it("opens panel when floating button is clicked", async () => {
      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });

      fireEvent.click(screen.getByTitle("Dev role switcher"));

      expect(screen.getByText(/dev.*role switcher/i)).toBeInTheDocument();
    });

    it("shows all dev users in the panel", async () => {
      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByTitle("Dev role switcher"));

      expect(screen.getByText("Global Admin")).toBeInTheDocument();
      expect(screen.getByText("Outlet Admin — KLCC")).toBeInTheDocument();
      expect(screen.getByText("Staff (Aisha)")).toBeInTheDocument();
    });

    it("shows 'Logged in as' section when user is logged in", async () => {
      setAdminAuth("admin@glowspa.com");
      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByTitle("Dev role switcher"));

      await waitFor(() => {
        expect(screen.getByText("Logged in as")).toBeInTheDocument();
        expect(screen.getByText("admin@glowspa.com")).toBeInTheDocument();
      });
    });

    it("closes panel when ✕ button is clicked", async () => {
      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByTitle("Dev role switcher"));
      expect(screen.getByText(/dev.*role switcher/i)).toBeInTheDocument();

      fireEvent.click(screen.getByText("✕"));
      expect(screen.queryByText(/dev.*role switcher/i)).not.toBeInTheDocument();
    });

    it("shows 'dev mode — not visible in prod' footer", async () => {
      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByTitle("Dev role switcher"));

      expect(screen.getByText(/dev mode.*not visible in prod/i)).toBeInTheDocument();
    });
  });

  describe("role switch action", () => {
    it("calls api.post /auth/login with correct credentials on switch", async () => {
      mockApi.post.mockResolvedValueOnce({
        data: {
          access_token: "new-token",
          user: {
            id: "u2",
            email: "admin@glowspa.com",
            role: "admin",
            employee_id: null,
            employee_name: null,
            must_change_password: false,
            outlet_ids: [],
          },
        },
      });

      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByTitle("Dev role switcher"));

      const globalAdminBtn = screen.getByText("Global Admin");
      fireEvent.click(globalAdminBtn);

      await waitFor(() => {
        // Password comes from VITE_DEV_PASSWORD env var (empty in test env)
        expect(mockApi.post).toHaveBeenCalledWith("/auth/login", {
          email: "admin@glowspa.com",
          password: import.meta.env.VITE_DEV_PASSWORD ?? "",
        });
      });
    });

    it("shows error message on login failure", async () => {
      mockApi.post.mockRejectedValueOnce(new Error("Login failed"));

      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByTitle("Dev role switcher"));

      fireEvent.click(screen.getByText("Global Admin"));

      await waitFor(() => {
        expect(screen.getByText(/login failed for admin@glowspa.com/i)).toBeInTheDocument();
      });
    });

    it("active user button is disabled", async () => {
      setAdminAuth("admin@glowspa.com");
      await renderDevToolbar(true);

      await waitFor(() => {
        expect(screen.getByTitle("Dev role switcher")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByTitle("Dev role switcher"));

      await waitFor(() => {
        // Global Admin uses admin@glowspa.com — should be "active"
        const globalAdminBtn = screen
          .getAllByRole("button")
          .find((b) => b.textContent?.includes("Global Admin"));
        expect(globalAdminBtn).toBeDisabled();
      });
    });
  });
});
