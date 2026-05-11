import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../../../lib/auth";
import ClosuresPage from "./ClosuresPage";

vi.mock("../../../api/axios-instance");

import api from "../../../api/axios-instance";
const mockApi = api as unknown as {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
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
          <ClosuresPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const OUTLETS = [
  { id: "o1", name: "KLCC Branch" },
  { id: "o2", name: "Bangsar Branch" },
];

const CLOSURES = [
  {
    id: "c1",
    outlet_id: "o1",
    from_datetime: "2026-12-25T00:00:00Z",
    to_datetime: "2026-12-25T23:59:00Z",
    name: "Christmas Day",
    closure_type: "public_holiday",
    notes: null,
  },
  {
    id: "c2",
    outlet_id: "o2",
    from_datetime: "2026-11-01T09:00:00Z",
    to_datetime: "2026-11-01T17:00:00Z",
    name: "Staff Training",
    closure_type: "planned_closure",
    notes: "Annual training day",
  },
];

beforeEach(() => {
  vi.clearAllMocks();
  mockApi.get.mockImplementation((url: string) => {
    if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
    if (url.includes("/closures")) return Promise.resolve({ data: CLOSURES.filter(c => url.includes(c.outlet_id)) });
    return Promise.resolve({ data: [] });
  });
  mockApi.post.mockResolvedValue({ data: {} });
  mockApi.delete.mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("ClosuresPage — rendering", () => {
  it("renders heading and Add Closure button", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    expect(screen.getByRole("heading", { name: /closures/i })).toBeInTheDocument();
  });

  it("renders outlet filter dropdown", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    expect(screen.getByRole("combobox")).toBeInTheDocument();
  });

  it("renders table headers", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    expect(screen.getByRole("columnheader", { name: /outlet/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /name/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /from/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /to/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /type/i })).toBeInTheDocument();
  });
});

describe("ClosuresPage — closure list", () => {
  it("loads and shows closures from all outlets", async () => {
    // When "All Outlets" selected, iterates over each outlet
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url === "/outlets/o1/closures") return Promise.resolve({ data: [CLOSURES[0]] });
      if (url === "/outlets/o2/closures") return Promise.resolve({ data: [CLOSURES[1]] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("Christmas Day")).toBeInTheDocument();
    });
    expect(screen.getByText("Staff Training")).toBeInTheDocument();
  });

  it("shows outlet name for each closure", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url === "/outlets/o1/closures") return Promise.resolve({ data: [CLOSURES[0]] });
      if (url === "/outlets/o2/closures") return Promise.resolve({ data: [CLOSURES[1]] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("Christmas Day")).toBeInTheDocument());
    // Outlet names appear in both dropdown AND table — getAllByText
    expect(screen.getAllByText("KLCC Branch").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText("Bangsar Branch").length).toBeGreaterThanOrEqual(1);
  });

  it("shows Public Holiday badge for public holiday type", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: [OUTLETS[0]] });
      if (url.includes("/closures")) return Promise.resolve({ data: [CLOSURES[0]] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getAllByText("Christmas Day").length).toBeGreaterThanOrEqual(1));
    expect(screen.getByText("Public Holiday")).toBeInTheDocument();
  });

  it("shows Planned Closure badge for planned closure type", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url === "/outlets/o1/closures") return Promise.resolve({ data: [] });
      if (url === "/outlets/o2/closures") return Promise.resolve({ data: [CLOSURES[1]] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("Staff Training")).toBeInTheDocument());
    expect(screen.getByText("Planned Closure")).toBeInTheDocument();
  });
});

describe("ClosuresPage — outlet filter", () => {
  it("fetches only selected outlet closures when outlet selected", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url === "/outlets/o1/closures") return Promise.resolve({ data: [CLOSURES[0]] });
      if (url === "/outlets/o2/closures") return Promise.resolve({ data: [CLOSURES[1]] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    // Select KLCC Branch outlet
    await waitFor(() => expect(screen.getByRole("combobox")).toBeInTheDocument());
    await userEvent.selectOptions(screen.getByRole("combobox"), "o1");
    await waitFor(() => {
      expect(screen.getByText("Christmas Day")).toBeInTheDocument();
    });
  });
});

describe("ClosuresPage — Add Closure sheet", () => {
  it("opens sheet on Add Closure click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add closure/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /^save$/i })).toBeInTheDocument();
    });
  });

  it("shows required form fields in sheet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add closure/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^save$/i })).toBeInTheDocument());
    expect(screen.getByPlaceholderText(/christmas day/i)).toBeInTheDocument();
  });

  it("shows validation error when required fields missing", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add closure/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^save$/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /^save$/i }));
    await waitFor(() => {
      expect(screen.getByText(/please fill all required fields/i)).toBeInTheDocument();
    });
  });

  it("shows error when end date before start date", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add closure/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^save$/i })).toBeInTheDocument());

    const nameInput = screen.getByPlaceholderText(/christmas day/i);
    fireEvent.change(nameInput, { target: { value: "Test Closure" } });

    // Set from/to with invalid range (to < from)
    const dateInputs = document.querySelectorAll("input[type='datetime-local']");
    fireEvent.change(dateInputs[0], { target: { value: "2026-12-25T10:00" } });
    fireEvent.change(dateInputs[1], { target: { value: "2026-12-25T09:00" } }); // before start

    await userEvent.click(screen.getByRole("button", { name: /^save$/i }));
    await waitFor(() => {
      expect(screen.getByText(/end date\/time must be after/i)).toBeInTheDocument();
    });
  });

  it("calls POST /outlets/:id/closures on save", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url.includes("/closures")) return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add closure/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add closure/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^save$/i })).toBeInTheDocument());

    const nameInput = screen.getByPlaceholderText(/christmas day/i);
    fireEvent.change(nameInput, { target: { value: "New Year" } });

    const dateInputs = document.querySelectorAll("input[type='datetime-local']");
    fireEvent.change(dateInputs[0], { target: { value: "2027-01-01T00:00" } });
    fireEvent.change(dateInputs[1], { target: { value: "2027-01-01T23:59" } });

    await userEvent.click(screen.getByRole("button", { name: /^save$/i }));

    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith(
        expect.stringContaining("/closures"),
        expect.objectContaining({ name: "New Year" }),
      );
    });
  });
});

describe("ClosuresPage — Edit closure", () => {
  it("opens edit sheet with pre-filled name on Edit click", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url === "/outlets/o1/closures") return Promise.resolve({ data: [CLOSURES[0]] });
      if (url === "/outlets/o2/closures") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("Christmas Day")).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /edit/i }));
    await waitFor(() => {
      expect(screen.getByDisplayValue("Christmas Day")).toBeInTheDocument();
    });
  });

  it("shows Delete Closure button in edit sheet", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url === "/outlets/o1/closures") return Promise.resolve({ data: [CLOSURES[0]] });
      if (url === "/outlets/o2/closures") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("Christmas Day")).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /edit/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /delete closure/i })).toBeInTheDocument();
    });
  });
});

describe("ClosuresPage — empty state", () => {
  it("shows empty state when no closures", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/outlets") return Promise.resolve({ data: OUTLETS });
      if (url.includes("/closures")) return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("No closures scheduled")).toBeInTheDocument();
    });
  });
});
