import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../../../lib/auth";
import ServicesPage from "./ServicesPage";

vi.mock("../../../api/axios-instance");

import api from "../../../api/axios-instance";
const mockApi = api as unknown as {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
  patch: ReturnType<typeof vi.fn>;
  delete: ReturnType<typeof vi.fn>;
};

function makeQueryClient() {
  return new QueryClient({ defaultOptions: { queries: { retry: false } } });
}

function renderPage() {
  return render(
    <QueryClientProvider client={makeQueryClient()}>
      <MemoryRouter>
        <AuthProvider>
          <ServicesPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const SERVICES = [
  { id: "s1", name: "Deep Tissue Massage", description: "A deep massage", duration_minutes: 60, is_active: true },
  { id: "s2", name: "Facial", description: null, duration_minutes: 45, is_active: true },
  { id: "s3", name: "Old Treatment", description: "Deprecated", duration_minutes: 30, is_active: false },
];

const NO_IMPACT: { employees: []; appointments: [] } = { employees: [], appointments: [] };
const EMPLOYEE_IMPACT = { employees: [{ id: "e1", name: "Alice" }], appointments: [] };
const APPT_IMPACT = {
  employees: [],
  appointments: [{ id: "a1", title: "John Appointment", start_time: new Date("2026-06-01T10:00:00").toISOString(), status: "confirmed" }],
};

beforeEach(() => {
  vi.clearAllMocks();
  mockApi.get.mockImplementation((url: string) => {
    if (url === "/services") return Promise.resolve({ data: SERVICES });
    if (url.includes("/impact")) return Promise.resolve({ data: NO_IMPACT });
    return Promise.resolve({ data: [] });
  });
  mockApi.post.mockResolvedValue({ data: {} });
  mockApi.patch.mockResolvedValue({ data: {} });
  mockApi.delete.mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("ServicesPage — rendering", () => {
  it("renders heading and Add Service button", async () => {
    renderPage();
    await waitFor(() => expect(screen.queryByText("Deep Tissue Massage")).toBeInTheDocument());
    expect(screen.getByRole("heading", { name: /services/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add service/i })).toBeInTheDocument();
  });

  it("renders active service rows", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    expect(screen.getByText("Facial")).toBeInTheDocument();
  });

  it("shows service duration with 'min' suffix", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    expect(screen.getByText("60 min")).toBeInTheDocument();
    expect(screen.getByText("45 min")).toBeInTheDocument();
  });

  it("shows description or dash", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    expect(screen.getByText("A deep massage")).toBeInTheDocument();
    expect(screen.getByText("-")).toBeInTheDocument(); // Facial has no description
  });

  it("hides inactive services by default", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    expect(screen.queryByText("Old Treatment")).not.toBeInTheDocument();
  });

  it("shows Active badge for active service", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    expect(screen.getAllByText("Active").length).toBeGreaterThan(0);
  });

  it("shows Show inactive / Hide inactive toggle button", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    expect(screen.getByRole("button", { name: /show inactive/i })).toBeInTheDocument();
  });
});

describe("ServicesPage — Show Inactive toggle", () => {
  it("shows inactive services after toggling", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /show inactive/i }));
    await waitFor(() => {
      expect(screen.getByText("Old Treatment")).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /hide inactive/i })).toBeInTheDocument();
  });

  it("shows Inactive badge when inactive services shown", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /show inactive/i }));
    await waitFor(() => {
      expect(screen.getByText("Inactive")).toBeInTheDocument();
    });
  });

  it("shows Reactivate button for inactive services", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /show inactive/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /reactivate/i })).toBeInTheDocument();
    });
  });

  it("calls POST /reactivate when Reactivate clicked", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /show inactive/i }));
    await waitFor(() => screen.getByRole("button", { name: /reactivate/i }));
    await userEvent.click(screen.getByRole("button", { name: /reactivate/i }));
    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith("/services/s3/reactivate");
    });
  });
});

describe("ServicesPage — Add Service dialog", () => {
  it("opens dialog on Add Service click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add service/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add service/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /create service/i })).toBeInTheDocument();
  });

  it("calls POST /services on create submit", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add service/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add service/i }));
    await waitFor(() => expect(screen.getByRole("dialog")).toBeInTheDocument());

    const nameInput = screen.getByPlaceholderText(/deep tissue/i);
    const durationInput = document.querySelector("input[type='number']") as HTMLInputElement;
    fireEvent.change(nameInput, { target: { value: "Hot Stone Massage" } });
    fireEvent.change(durationInput, { target: { value: "90" } });

    const form = document.querySelector("dialog form, [role='dialog'] form") as HTMLFormElement;
    fireEvent.submit(form!);

    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith("/services", expect.objectContaining({
        name: "Hot Stone Massage",
        duration_minutes: 90,
      }));
    });
  });
});

describe("ServicesPage — Edit Service", () => {
  it("opens edit dialog with pre-filled values on Edit click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => expect(screen.getByRole("dialog")).toBeInTheDocument());
    expect(screen.getByDisplayValue("Deep Tissue Massage")).toBeInTheDocument();
    expect(screen.getByDisplayValue("60")).toBeInTheDocument();
  });

  it("shows Update Service button in edit dialog", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /update service/i })).toBeInTheDocument();
    });
  });

  it("shows Deactivate Service button in edit dialog", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /deactivate service/i })).toBeInTheDocument();
    });
  });

  it("calls PATCH /services/:id on update submit", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => expect(screen.getByRole("dialog")).toBeInTheDocument());

    const nameInput = screen.getByDisplayValue("Deep Tissue Massage");
    fireEvent.change(nameInput, { target: { value: "Deep Tissue Massage Updated" } });

    await userEvent.click(screen.getByRole("button", { name: /update service/i }));

    await waitFor(() => {
      expect(mockApi.patch).toHaveBeenCalledWith("/services/s1", expect.objectContaining({
        name: "Deep Tissue Massage Updated",
      }));
    });
  });
});

describe("ServicesPage — Deactivate flow", () => {
  it("opens impact dialog on Deactivate Service click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => expect(screen.getByRole("button", { name: /deactivate service/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /deactivate service/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /^deactivate$/i })).toBeInTheDocument();
    });
  });

  it("shows no-impact message when no employees or appointments affected", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /deactivate service/i }));
    await userEvent.click(screen.getByRole("button", { name: /deactivate service/i }));
    await waitFor(() => {
      expect(screen.getByText(/no employees or appointments are affected/i)).toBeInTheDocument();
    });
  });

  it("shows employee warning when service has employees", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/services") return Promise.resolve({ data: SERVICES });
      if (url.includes("/impact")) return Promise.resolve({ data: EMPLOYEE_IMPACT });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /deactivate service/i }));
    await userEvent.click(screen.getByRole("button", { name: /deactivate service/i }));
    await waitFor(() => {
      expect(screen.getByText(/affected employees/i)).toBeInTheDocument();
    });
    expect(screen.getByText("Alice")).toBeInTheDocument();
  });

  it("shows cannot-deactivate error and disables button when appointments exist", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/services") return Promise.resolve({ data: SERVICES });
      if (url.includes("/impact")) return Promise.resolve({ data: APPT_IMPACT });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /deactivate service/i }));
    await userEvent.click(screen.getByRole("button", { name: /deactivate service/i }));
    await waitFor(() => {
      expect(screen.getByText(/cannot deactivate/i)).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /^deactivate$/i })).toBeDisabled();
  });

  it("calls DELETE /services/:id when confirmed with no appointments", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Deep Tissue Massage")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /deactivate service/i }));
    await userEvent.click(screen.getByRole("button", { name: /deactivate service/i }));
    await waitFor(() => screen.getByRole("button", { name: /^deactivate$/i }));
    await userEvent.click(screen.getByRole("button", { name: /^deactivate$/i }));
    await waitFor(() => {
      expect(mockApi.delete).toHaveBeenCalledWith("/services/s1");
    });
  });
});

describe("ServicesPage — empty state", () => {
  it("shows empty state when no services", async () => {
    mockApi.get.mockImplementation(() => Promise.resolve({ data: [] }));
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("No services found")).toBeInTheDocument();
    });
  });
});
