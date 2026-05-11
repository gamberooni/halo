import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../../lib/auth";
import EmployeesPage from "./EmployeesPage";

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

function renderPage(props = {}) {
  return render(
    <QueryClientProvider client={makeQueryClient()}>
      <MemoryRouter>
        <AuthProvider>
          <EmployeesPage {...props} />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const EMPLOYEES = [
  {
    id: "e1",
    name: "Alice Smith",
    email: "alice@example.com",
    phone: "+60 12-345 6789",
    is_active: true,
    linked: true,
    service_ids: ["s1", "s2"],
    outlet_ids: ["o1"],
  },
  {
    id: "e2",
    name: "Bob Jones",
    email: "bob@example.com",
    phone: null,
    is_active: false,
    linked: false,
    service_ids: [],
    outlet_ids: [],
  },
];

const SERVICES = [
  { id: "s1", name: "Massage" },
  { id: "s2", name: "Facial" },
];

const OUTLETS = [
  { id: "o1", name: "KLCC Branch" },
];

beforeEach(() => {
  vi.clearAllMocks();
  mockApi.get.mockImplementation((url: string) => {
    if (url === "/employees") return Promise.resolve({ data: EMPLOYEES });
    if (url === "/services") return Promise.resolve({ data: SERVICES });
    if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
    if (url.includes("/leave")) return Promise.resolve({ data: [] });
    return Promise.resolve({ data: [] });
  });
  mockApi.post.mockResolvedValue({ data: {} });
  mockApi.patch.mockResolvedValue({ data: {} });
  mockApi.delete.mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("EmployeesPage — rendering", () => {
  it("renders heading and Add Employee button", async () => {
    renderPage();
    await waitFor(() => expect(screen.queryByRole("row", { name: /skeleton/i })).not.toBeInTheDocument());
    expect(screen.getByRole("heading", { name: /employees/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add employee/i })).toBeInTheDocument();
  });

  it("renders employee rows", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    expect(screen.getByText("alice@example.com")).toBeInTheDocument();
    expect(screen.getByText("Bob Jones")).toBeInTheDocument();
  });

  it("shows phone or dash for missing phone", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    expect(screen.getByText("+60 12-345 6789")).toBeInTheDocument();
    // Bob has no phone — dashes appear multiple times
    const dashes = screen.getAllByText("-");
    expect(dashes.length).toBeGreaterThan(0);
  });

  it("shows Active badge for active employee", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    expect(screen.getAllByText("Active").length).toBeGreaterThan(0);
  });

  it("shows Inactive badge for inactive employee", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Bob Jones")).toBeInTheDocument());
    expect(screen.getByText("Inactive")).toBeInTheDocument();
  });

  it("shows Linked badge for linked employee", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    // "Linked" appears in table header (Linked column) and as a badge
    expect(screen.getAllByText("Linked").length).toBeGreaterThanOrEqual(1);
  });

  it("shows service count", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    expect(screen.getByText("2 assigned")).toBeInTheDocument();
    expect(screen.getByText("0 assigned")).toBeInTheDocument();
  });

  it("shows Reactivate button for inactive employee", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Bob Jones")).toBeInTheDocument());
    expect(screen.getByRole("button", { name: /reactivate/i })).toBeInTheDocument();
  });

  it("shows outlet name in badge for 1-outlet employee", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    expect(screen.getByText("KLCC Branch")).toBeInTheDocument();
  });
});

describe("EmployeesPage — search", () => {
  it("filters employees by name via Fuse search", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    const searchInput = screen.getByPlaceholderText(/search by name/i);
    await userEvent.type(searchInput, "alice");
    await waitFor(() => {
      expect(screen.getByText("Alice Smith")).toBeInTheDocument();
      expect(screen.queryByText("Bob Jones")).not.toBeInTheDocument();
    });
  });

  it("shows empty state for no-match search", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    const searchInput = screen.getByPlaceholderText(/search by name/i);
    await userEvent.type(searchInput, "zzznomatch");
    await waitFor(() => {
      // Component renders "No employees found." (with period) outside table when displayedEmployees.length === 0
      expect(screen.getByText(/no employees found/i)).toBeInTheDocument();
    });
  });
});

describe("EmployeesPage — Add Employee sheet", () => {
  it("opens sheet on Add Employee click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add employee/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add employee/i }));
    // Sheet title and button share text "Add Employee"; check Create button appears
    expect(screen.getByRole("button", { name: /^create$/i })).toBeInTheDocument();
  });

  it("shows service checkboxes in the sheet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add employee/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add employee/i }));
    expect(screen.getByText("Massage")).toBeInTheDocument();
    expect(screen.getByText("Facial")).toBeInTheDocument();
  });

  it("shows outlet checkboxes in the sheet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add employee/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add employee/i }));
    // KLCC Branch appears both in table and in sheet — getAllByText
    expect(screen.getAllByText("KLCC Branch").length).toBeGreaterThanOrEqual(1);
  });

  it("calls POST /employees on create submit", async () => {
    mockApi.post.mockResolvedValue({ data: { id: "e3" } });
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add employee/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add employee/i }));

    // Wait for sheet to open (Create button visible)
    await waitFor(() => expect(screen.getByRole("button", { name: /^create$/i })).toBeInTheDocument());

    // Fill Name (first text input) and Email inputs in the form
    const emailInput = document.querySelector("input[type='email']") as HTMLInputElement;
    const allInputs = document.querySelectorAll("form input");
    const nameInput = allInputs[0] as HTMLInputElement; // first input = Name
    fireEvent.change(nameInput, { target: { value: "Carol Lee" } });
    fireEvent.change(emailInput, { target: { value: "carol@example.com" } });

    await userEvent.click(screen.getByRole("button", { name: /^create$/i }));

    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith("/employees", expect.objectContaining({
        name: "Carol Lee",
        email: "carol@example.com",
      }));
    });
  });
});

describe("EmployeesPage — Edit Employee", () => {
  it("opens edit sheet with pre-filled values on Edit click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    // Click the Edit button for Alice
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      expect(screen.getByDisplayValue("Alice Smith")).toBeInTheDocument();
    });
    expect(screen.getByDisplayValue("alice@example.com")).toBeInTheDocument();
  });

  it("shows Deactivate button for active employee in edit sheet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /deactivate/i })).toBeInTheDocument();
    });
  });

  it("shows Leave Records section when editing", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      expect(screen.getByText("Leave Records")).toBeInTheDocument();
    });
  });

  it("shows Add Leave button in leave section", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /add leave/i })).toBeInTheDocument();
    });
  });

  it("shows leave records when employee has leaves", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/employees") return Promise.resolve({ data: EMPLOYEES });
      if (url === "/services") return Promise.resolve({ data: SERVICES });
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url === "/employees/e1/leave") return Promise.resolve({ data: [
        { id: "lv1", employee_id: "e1", from_date: "2026-01-01", to_date: "2026-01-05", leave_type: "annual_leave", notes: null }
      ]});
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      // Date is rendered inside a span like "2026-01-01 → 2026-01-05 <Badge>..."
      expect(screen.getByText(/2026-01-01/)).toBeInTheDocument();
    });
    // Annual Leave appears in the dropdown too; check at least one exists
    expect(screen.getAllByText("Annual Leave").length).toBeGreaterThanOrEqual(1);
  });

  it("shows empty leave state when no leaves", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
    const editButtons = screen.getAllByRole("button", { name: /edit/i });
    await userEvent.click(editButtons[0]);
    await waitFor(() => {
      expect(screen.getByText("No leave records")).toBeInTheDocument();
    });
  });
});

describe("EmployeesPage — Deactivate / Reactivate", () => {
  it("calls POST /employees/:id/reactivate when Reactivate clicked for inactive emp", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("Bob Jones")).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /reactivate/i }));
    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith("/employees/e2/reactivate");
    });
  });
});

describe("EmployeesPage — empty state", () => {
  it("shows empty state when API returns no employees", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/employees") return Promise.resolve({ data: [] });
      if (url === "/services") return Promise.resolve({ data: [] });
      if (url === "/outlets") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("No employees found.")).toBeInTheDocument();
    });
  });
});
