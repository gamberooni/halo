import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../../../lib/auth";
import OutletsPage from "./OutletsPage";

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
          <OutletsPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const OUTLETS = [
  {
    id: "o1",
    name: "KLCC Branch",
    address: "88 Jalan Ampang",
    phone: "+60 3-2345 6789",
    is_active: true,
    outlet_admin_email: "manager@example.com",
    created_at: "2025-01-01",
    updated_at: "2025-01-01",
  },
  {
    id: "o2",
    name: "Bangsar Branch",
    address: null,
    phone: null,
    is_active: false,
    outlet_admin_email: null,
    created_at: "2025-01-01",
    updated_at: "2025-01-01",
  },
];

const EMPLOYEES = [
  { id: "emp1", name: "Alice Smith" },
  { id: "emp2", name: "Bob Jones" },
];

beforeEach(() => {
  vi.clearAllMocks();
  mockApi.get.mockImplementation((url: string) => {
    if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
    if (url === "/employees") return Promise.resolve({ data: EMPLOYEES });
    if (url.includes("/employees")) return Promise.resolve({ data: ["emp1"] }); // assigned employees
    if (url === "/admin/users") return Promise.resolve({ data: [] });
    return Promise.resolve({ data: [] });
  });
  mockApi.post.mockResolvedValue({ data: {} });
  mockApi.patch.mockResolvedValue({ data: {} });
  mockApi.delete.mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("OutletsPage — rendering", () => {
  it("renders heading and Add Outlet button", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    expect(screen.getByRole("heading", { name: /outlets/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add outlet/i })).toBeInTheDocument();
  });

  it("renders outlet rows", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    expect(screen.getByText("Bangsar Branch")).toBeInTheDocument();
  });

  it("shows address and phone", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    expect(screen.getByText("88 Jalan Ampang")).toBeInTheDocument();
    expect(screen.getByText("+60 3-2345 6789")).toBeInTheDocument();
  });

  it("shows dash for null address and phone", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Bangsar Branch")).toBeInTheDocument());
    expect(screen.getAllByText("-").length).toBeGreaterThan(0);
  });

  it("shows outlet admin email", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    expect(screen.getByText("manager@example.com")).toBeInTheDocument();
  });

  it("shows Active and Inactive status badges", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    expect(screen.getByText("Active")).toBeInTheDocument();
    expect(screen.getByText("Inactive")).toBeInTheDocument();
  });

  it("shows Enter outlet view and Manage action buttons", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    expect(screen.getAllByRole("button", { name: /enter outlet view/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0);
  });
});

describe("OutletsPage — search", () => {
  it("filters by name", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    await userEvent.type(screen.getByPlaceholderText(/search by name/i), "KLCC");
    await waitFor(() => {
      expect(screen.getByText("KLCC Branch")).toBeInTheDocument();
      expect(screen.queryByText("Bangsar Branch")).not.toBeInTheDocument();
    });
  });

  it("shows empty state for no matches", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("KLCC Branch")).toBeInTheDocument());
    await userEvent.type(screen.getByPlaceholderText(/search by name/i), "zzznomatch");
    await waitFor(() => {
      expect(screen.getByText("No outlets found")).toBeInTheDocument();
    });
  });
});

describe("OutletsPage — Enter outlet view", () => {
  it("sets sessionStorage and navigates on Enter outlet view click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /enter outlet view/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /enter outlet view/i })[0]);
    expect(sessionStorage.getItem("admin_outlet_override")).toBe("o1");
  });
});

describe("OutletsPage — Manage sheet", () => {
  it("opens manage sheet with outlet name on Manage click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[0]);
    await waitFor(() => {
      expect(screen.getByText(/manage: klcc branch/i)).toBeInTheDocument();
    });
  });

  it("shows edit form with pre-filled name and address", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[0]);
    await waitFor(() => {
      expect(screen.getByDisplayValue("KLCC Branch")).toBeInTheDocument();
    });
    expect(screen.getByDisplayValue("88 Jalan Ampang")).toBeInTheDocument();
  });

  it("shows Save Changes button", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /save changes/i })).toBeInTheDocument();
    });
  });

  it("shows Deactivate Outlet for active outlet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /deactivate outlet/i })).toBeInTheDocument();
    });
  });

  it("shows Reactivate Outlet for inactive outlet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    // Click Manage for Bangsar (second)
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[1]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /reactivate outlet/i })).toBeInTheDocument();
    });
  });

  it("shows assigned employees count", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[0]);
    await waitFor(() => {
      // Assigned Employees (1) — from mocked GET /outlets/o1/employees returning ["emp1"]
      expect(screen.getByText(/assigned employees \(1\)/i)).toBeInTheDocument();
    });
  });

  it("shows assigned employee name with Remove button", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[0]);
    await waitFor(() => {
      expect(screen.getByText("Alice Smith")).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /remove/i })).toBeInTheDocument();
  });

  it("calls PATCH /outlets/:id on Save Changes", async () => {
    renderPage();
    await waitFor(() => expect(screen.getAllByRole("button", { name: /manage/i }).length).toBeGreaterThan(0));
    await userEvent.click(screen.getAllByRole("button", { name: /manage/i })[0]);
    await waitFor(() => expect(screen.getByDisplayValue("KLCC Branch")).toBeInTheDocument());

    await userEvent.click(screen.getByRole("button", { name: /save changes/i }));

    await waitFor(() => {
      expect(mockApi.patch).toHaveBeenCalledWith("/outlets/o1", expect.objectContaining({
        name: "KLCC Branch",
      }));
    });
  });
});

describe("OutletsPage — Add Outlet sheet", () => {
  it("opens create sheet on Add Outlet click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add outlet/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add outlet/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /create outlet/i })).toBeInTheDocument();
    });
  });

  it("calls POST /outlets on create", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add outlet/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add outlet/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /create outlet/i })).toBeInTheDocument());

    const nameInput = screen.getByPlaceholderText(/orchard branch/i);
    await userEvent.type(nameInput, "New Branch");
    await userEvent.click(screen.getByRole("button", { name: /create outlet/i }));

    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith("/outlets", expect.objectContaining({
        name: "New Branch",
      }));
    });
  });
});

describe("OutletsPage — empty state", () => {
  it("shows empty state when no outlets returned", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: [] });
      if (url === "/employees") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("No outlets found")).toBeInTheDocument();
    });
  });
});
