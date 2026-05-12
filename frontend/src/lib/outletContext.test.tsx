import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider, _setAuthTokenForTesting } from "./auth";
import { OutletProvider, useOutlet } from "./outletContext";

// Mock axios-instance using vi.hoisted to avoid hoisting issues
const mockApi = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));
vi.mock("../api/axios-instance", () => ({ default: mockApi }));

// ── Helpers ───────────────────────────────────────────────────────────────────

const OUTLETS = [
  { id: "o1", name: "KLCC Branch", address: "KLCC, KL" },
  { id: "o2", name: "Bangsar Branch", address: "Bangsar, KL" },
];

function setAuth(role = "admin", outletIds: string[] = []) {
  const user = {
    id: "u1",
    email: "test@test.com",
    role,
    employee_id: null,
    employee_name: null,
    must_change_password: false,
    outlet_ids: outletIds,
  };
  localStorage.setItem("halo_auth_token", "tok");
  localStorage.setItem("halo_auth_user", JSON.stringify(user));
  _setAuthTokenForTesting("tok");
}

// Consumer component to inspect context
function OutletConsumer() {
  const { selectedOutletId, selectedOutletName, outletList, setSelectedOutletId } = useOutlet();
  return (
    <div>
      <span data-testid="outlet-id">{selectedOutletId ?? "null"}</span>
      <span data-testid="outlet-name">{selectedOutletName ?? "null"}</span>
      <span data-testid="outlet-count">{outletList.length}</span>
      <button onClick={() => setSelectedOutletId("o2")}>Select o2</button>
    </div>
  );
}

function renderWithOutlet(initialPath = "/outlet/appointments") {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <AuthProvider>
        <OutletProvider>
          <OutletConsumer />
        </OutletProvider>
      </AuthProvider>
    </MemoryRouter>,
  );
}

// ── Setup ─────────────────────────────────────────────────────────────────────

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  sessionStorage.clear();
  _setAuthTokenForTesting(null);
  mockApi.get.mockResolvedValue({ data: OUTLETS });
});

afterEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  _setAuthTokenForTesting(null);
});

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("OutletProvider", () => {
  describe("useOutlet throws outside provider", () => {
    it("throws when useOutlet used outside OutletProvider", () => {
      function BadConsumer() {
        useOutlet();
        return null;
      }

      const spy = vi.spyOn(console, "error").mockImplementation(() => {});
      expect(() =>
        render(
          <MemoryRouter>
            <AuthProvider>
              <BadConsumer />
            </AuthProvider>
          </MemoryRouter>,
        ),
      ).toThrow("useOutlet must be used within OutletProvider");
      spy.mockRestore();
    });
  });

  describe("outlet list loading", () => {
    it("fetches and populates outletList", async () => {
      setAuth("outlet_admin", ["o1"]);
      renderWithOutlet();
      await waitFor(() => {
        expect(screen.getByTestId("outlet-count").textContent).toBe("2");
      });
      expect(mockApi.get).toHaveBeenCalledWith("/outlets", {
        params: { include_inactive: false },
      });
    });

    it("handles fetch failure gracefully (console.warn)", async () => {
      setAuth("outlet_admin", ["o1"]);
      const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
      mockApi.get.mockRejectedValueOnce(new Error("Network error"));

      renderWithOutlet();

      await waitFor(() => {
        expect(warnSpy).toHaveBeenCalledWith(
          "Failed to fetch outlets",
          expect.any(Error),
        );
      });
      warnSpy.mockRestore();
    });
  });

  describe("selectedOutletId initialization", () => {
    it("uses sessionStorage admin_outlet_override if present (one-shot)", async () => {
      setAuth("admin", []);
      sessionStorage.setItem("admin_outlet_override", "o2");

      renderWithOutlet("/outlet/appointments");

      await waitFor(() => {
        expect(screen.getByTestId("outlet-id").textContent).toBe("o2");
      });
      // One-shot: removed from sessionStorage
      expect(sessionStorage.getItem("admin_outlet_override")).toBeNull();
    });

    it("falls back to first outlet_id when no override", async () => {
      setAuth("outlet_admin", ["o1", "o2"]);
      renderWithOutlet();

      await waitFor(() => {
        expect(screen.getByTestId("outlet-id").textContent).toBe("o1");
      });
    });

    it("restores last-visited outlet from localStorage for outlet_admin", async () => {
      setAuth("outlet_admin", ["o1", "o2"]);
      localStorage.setItem("halo_last_outlet_u1", "o2");

      renderWithOutlet();

      await waitFor(() => {
        expect(screen.getByTestId("outlet-id").textContent).toBe("o2");
      });
    });

    it("does NOT restore last-visited outlet if not in user's outlet_ids", async () => {
      setAuth("outlet_admin", ["o1"]);
      localStorage.setItem("halo_last_outlet_u1", "o3"); // o3 not in outlet_ids

      renderWithOutlet();

      await waitFor(() => {
        // falls back to first outlet_ids entry
        expect(screen.getByTestId("outlet-id").textContent).toBe("o1");
      });
    });

    it("restores any saved outlet for admin (no outlet_ids restriction)", async () => {
      setAuth("admin", []);
      localStorage.setItem("halo_last_outlet_u1", "o2");

      renderWithOutlet("/outlet/o2");

      await waitFor(() => {
        expect(screen.getByTestId("outlet-id").textContent).toBe("o2");
      });
    });
  });

  describe("setSelectedOutletId", () => {
    it("updates selectedOutletId state", async () => {
      setAuth("outlet_admin", ["o1", "o2"]);
      renderWithOutlet();

      await waitFor(() => {
        expect(screen.getByTestId("outlet-id").textContent).toBe("o1");
      });

      fireEvent.click(screen.getByRole("button", { name: "Select o2" }));

      await waitFor(() => {
        expect(screen.getByTestId("outlet-id").textContent).toBe("o2");
      });
    });

    it("persists selected outlet to localStorage", async () => {
      setAuth("outlet_admin", ["o1", "o2"]);
      renderWithOutlet();

      await waitFor(() => {
        expect(screen.getByTestId("outlet-id").textContent).toBe("o1");
      });

      fireEvent.click(screen.getByRole("button", { name: "Select o2" }));

      await waitFor(() => {
        expect(localStorage.getItem("halo_last_outlet_u1")).toBe("o2");
      });
    });
  });

  describe("selectedOutletName", () => {
    it("resolves outlet name from outletList", async () => {
      setAuth("outlet_admin", ["o1"]);
      renderWithOutlet();

      await waitFor(() => {
        expect(screen.getByTestId("outlet-name").textContent).toBe("KLCC Branch");
      });
    });

    it("returns null when outlet not found in list", async () => {
      setAuth("outlet_admin", ["o3"]);
      // outlets API doesn't have o3
      renderWithOutlet();

      await waitFor(() => {
        expect(screen.getByTestId("outlet-name").textContent).toBe("null");
      });
    });
  });
});
