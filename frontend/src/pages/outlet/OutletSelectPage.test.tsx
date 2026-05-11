import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../lib/auth";
import { OutletProvider } from "../../lib/outletContext";
import OutletSelectPage from "./OutletSelectPage";

vi.mock("../../api/axios-instance");
import mockApi from "../../api/axios-instance";

const makeQC = () =>
  new QueryClient({ defaultOptions: { queries: { retry: false } } });

const OUTLETS = [
  { id: "o1", name: "KLCC Branch", address: "KLCC, Kuala Lumpur", is_active: true },
  { id: "o2", name: "Bangsar Branch", address: "Bangsar, Kuala Lumpur", is_active: true },
];

function setAuth(role: string, outletIds: string[]) {
  localStorage.setItem("halo_auth_token", "test-token");
  localStorage.setItem(
    "halo_auth_user",
    JSON.stringify({
      id: "u1",
      email: "user@example.com",
      role,
      employee_id: null,
      employee_name: null,
      must_change_password: false,
      outlet_ids: outletIds,
    }),
  );
  (window as unknown as Record<string, unknown>).__auth_token__ = "test-token";
}

function renderPage() {
  return render(
    <QueryClientProvider client={makeQC()}>
      <MemoryRouter initialEntries={["/outlet/select"]}>
        <AuthProvider>
          <OutletProvider>
            <Routes>
              <Route path="/outlet/select" element={<OutletSelectPage />} />
              <Route path="/outlet/appointments" element={<div>Appointments</div>} />
            </Routes>
          </OutletProvider>
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
    if (url === "/outlets" || url.includes("outlets"))
      return Promise.resolve({ data: OUTLETS });
    return Promise.resolve({ data: [] });
  });
});

afterEach(() => {
  localStorage.clear();
  delete (window as unknown as Record<string, unknown>).__auth_token__;
  vi.clearAllMocks();
});

describe("OutletSelectPage", () => {
  it("renders heading", async () => {
    setAuth("admin", []);
    renderPage();
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /select outlet/i })).toBeInTheDocument();
    });
  });

  it("shows all outlets for admin after load", async () => {
    setAuth("admin", []);
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("KLCC Branch")).toBeInTheDocument();
      expect(screen.getByText("Bangsar Branch")).toBeInTheDocument();
    });
  });

  it("shows only assigned outlets for outlet_admin", async () => {
    setAuth("outlet_admin", ["o1"]);
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("KLCC Branch")).toBeInTheDocument();
    });
    // Bangsar is o2 but outlet_ids only has o1
    expect(screen.queryByText("Bangsar Branch")).not.toBeInTheDocument();
  });

  it("shows outlet address", async () => {
    setAuth("admin", []);
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("KLCC, Kuala Lumpur")).toBeInTheDocument();
    });
  });

  it("shows clickable outlet buttons", async () => {
    setAuth("admin", []);
    renderPage();
    await waitFor(() => {
      const buttons = screen.getAllByRole("button");
      expect(buttons.length).toBeGreaterThanOrEqual(2);
    });
  });
});
