import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../lib/auth";
import OutletServicesPage from "./services/OutletServicesPage";

vi.mock("../../api/axios-instance");
import mockApi from "../../api/axios-instance";

const makeQC = () =>
  new QueryClient({ defaultOptions: { queries: { retry: false } } });

function renderPage(outletId?: string) {
  return render(
    <QueryClientProvider client={makeQC()}>
      <MemoryRouter>
        <AuthProvider>
          <OutletServicesPage outletId={outletId} />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const SERVICES = [
  { id: "s1", name: "Facial", description: "Relaxing facial", duration_minutes: 60, outlet_is_active: true },
  { id: "s2", name: "Massage", description: null, duration_minutes: 90, outlet_is_active: false },
];

beforeEach(() => {
  vi.clearAllMocks();
  (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
    if (url.includes("/services")) return Promise.resolve({ data: SERVICES });
    return Promise.resolve({ data: [] });
  });
  (mockApi.patch as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("OutletServicesPage", () => {
  it("shows no outlet message when no outletId", () => {
    renderPage();
    expect(screen.getByText(/no outlet selected/i)).toBeInTheDocument();
  });

  it("renders heading", async () => {
    renderPage("o1");
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /^services$/i })).toBeInTheDocument();
    });
  });

  it("shows service names", async () => {
    renderPage("o1");
    await waitFor(() => {
      expect(screen.getByText("Facial")).toBeInTheDocument();
      expect(screen.getByText("Massage")).toBeInTheDocument();
    });
  });

  it("shows duration", async () => {
    renderPage("o1");
    await waitFor(() => {
      expect(screen.getByText("60 min")).toBeInTheDocument();
      expect(screen.getByText("90 min")).toBeInTheDocument();
    });
  });

  it("shows toggle switches for each service", async () => {
    renderPage("o1");
    await waitFor(() => {
      const switches = screen.getAllByRole("switch");
      expect(switches.length).toBe(2);
    });
  });

  it("Facial toggle is checked (active)", async () => {
    renderPage("o1");
    await waitFor(() => {
      const switches = screen.getAllByRole("switch");
      expect(switches[0]).toHaveAttribute("aria-checked", "true");
    });
  });

  it("Massage toggle is unchecked (inactive)", async () => {
    renderPage("o1");
    await waitFor(() => {
      const switches = screen.getAllByRole("switch");
      expect(switches[1]).toHaveAttribute("aria-checked", "false");
    });
  });

  it("shows Active/Inactive labels", async () => {
    renderPage("o1");
    await waitFor(() => {
      expect(screen.getByText("Active")).toBeInTheDocument();
      expect(screen.getByText("Inactive")).toBeInTheDocument();
    });
  });

  it("calls PATCH when toggle is clicked to enable", async () => {
    const user = userEvent.setup();
    renderPage("o1");
    await waitFor(() => screen.getAllByRole("switch"));

    const switches = screen.getAllByRole("switch");
    await user.click(switches[1]); // Toggle Massage on

    await waitFor(() => {
      expect(mockApi.patch).toHaveBeenCalledWith(
        "/outlets/o1/services/s2",
        expect.objectContaining({ is_active: true }),
      );
    });
  });

  it("calls PATCH when toggle is clicked to disable", async () => {
    const user = userEvent.setup();
    renderPage("o1");
    await waitFor(() => screen.getAllByRole("switch"));

    const switches = screen.getAllByRole("switch");
    await user.click(switches[0]); // Toggle Facial off

    await waitFor(() => {
      expect(mockApi.patch).toHaveBeenCalledWith(
        "/outlets/o1/services/s1",
        expect.objectContaining({ is_active: false }),
      );
    });
  });

  it("shows empty state when no services", async () => {
    (mockApi.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: [] });
    renderPage("o1");
    await waitFor(() => {
      expect(screen.getByText(/no services found/i)).toBeInTheDocument();
    });
  });
});
