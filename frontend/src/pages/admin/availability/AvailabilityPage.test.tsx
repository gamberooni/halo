import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../../lib/auth";
import AvailabilityPage from "./AvailabilityPage";

// Mock FullCalendar to avoid DOM issues in jsdom
vi.mock("@fullcalendar/react", () => ({
  default: () => <div data-testid="fullcalendar">FullCalendar</div>,
}));
vi.mock("@fullcalendar/daygrid", () => ({ default: {} }));
vi.mock("@fullcalendar/timegrid", () => ({ default: {} }));
vi.mock("@fullcalendar/interaction", () => ({ default: {} }));
vi.mock("@fullcalendar/resource-timegrid", () => ({ default: {} }));

vi.mock("../../../api/axios-instance");
import mockApi from "../../../api/axios-instance";

const makeQC = () =>
  new QueryClient({ defaultOptions: { queries: { retry: false } } });

function renderWithProviders(ui: React.ReactElement) {
  return render(
    <QueryClientProvider client={makeQC()}>
      <MemoryRouter>
        <AuthProvider>{ui}</AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const EMPLOYEES = [
  { id: "e1", name: "Alice Chen", service_ids: ["s1", "s2"], is_active: true },
  { id: "e2", name: "Bob Tan", service_ids: ["s1"], is_active: true },
];

const SERVICES = [
  { id: "s1", name: "Facial", duration_minutes: 60 },
  { id: "s2", name: "Massage", duration_minutes: 90 },
];

const RULES = [
  {
    id: "r1",
    employee_id: "e1",
    employee_name: "Alice Chen",
    day_of_week: 1,
    start_time: "09:00",
    end_time: "17:00",
    service_ids: ["s1"],
  },
  {
    id: "r2",
    employee_id: null,
    employee_name: null,
    day_of_week: 2,
    start_time: "08:00",
    end_time: "16:00",
    service_ids: [],
  },
];

function setupMocks() {
  (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
    if (url === "/employees") return Promise.resolve({ data: EMPLOYEES });
    if (url === "/services") return Promise.resolve({ data: SERVICES });
    if (url.includes("/availability/rules")) return Promise.resolve({ data: RULES });
    if (url.includes("/availability/calendar")) return Promise.resolve({ data: [] });
    if (url.includes("/outlets")) return Promise.resolve({ data: [] });
    return Promise.resolve({ data: [] });
  });
  (mockApi.post as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
  (mockApi.delete as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
}

beforeEach(() => {
  vi.clearAllMocks();
  setupMocks();
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("AvailabilityPage", () => {
  describe("rendering", () => {
    it("renders at least one Availability heading", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        const headings = screen.getAllByRole("heading", { name: /availability/i });
        expect(headings.length).toBeGreaterThanOrEqual(1);
      });
    });

    it("shows Rules and Calendar tabs", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /^rules$/i })).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /^calendar$/i })).toBeInTheDocument();
      });
    });

    it("defaults to Rules tab", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() =>
        expect(screen.getByRole("button", { name: /add rule/i })).toBeInTheDocument(),
      );
    });
  });

  describe("Rules tab", () => {
    it("shows employee combobox with Global option", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        expect(screen.getByText(/global \(all employees\)/i)).toBeInTheDocument();
      });
    });

    it("shows Add Rule button", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() =>
        expect(screen.getByRole("button", { name: /add rule/i })).toBeInTheDocument(),
      );
    });

    it("renders employee name in rules group header", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        // Alice Chen appears in the employee select dropdown + group header
        const items = screen.getAllByText("Alice Chen");
        expect(items.length).toBeGreaterThanOrEqual(1);
      });
    });

    it("shows Global Rules group for rules with no employee", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        expect(screen.getByText("Global Rules")).toBeInTheDocument();
      });
    });

    it("shows rule count badge on group header", async () => {
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        // Each group has "N rule" / "N rules" badge
        const badges = screen.getAllByText(/1 rule/i);
        expect(badges.length).toBeGreaterThanOrEqual(1);
      });
    });

    it("reveals Edit button after expanding a group", async () => {
      const user = userEvent.setup();
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        const items = screen.getAllByText("Alice Chen");
        expect(items.length).toBeGreaterThanOrEqual(1);
      });

      // Find the group header button that contains Alice Chen text
      const allButtons = screen.getAllByRole("button");
      const aliceGroup = allButtons.find(
        (b) => b.textContent?.includes("Alice Chen") && b.textContent?.includes("rule"),
      );
      expect(aliceGroup).toBeTruthy();
      await user.click(aliceGroup!);

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /edit/i })).toBeInTheDocument();
      });
    });

    it("opens edit sheet when Edit button clicked after expanding group", async () => {
      const user = userEvent.setup();
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        const items = screen.getAllByText("Alice Chen");
        expect(items.length).toBeGreaterThanOrEqual(1);
      });

      // Expand Alice's group
      const allButtons = screen.getAllByRole("button");
      const aliceGroup = allButtons.find(
        (b) => b.textContent?.includes("Alice Chen") && b.textContent?.includes("rule"),
      )!;
      await user.click(aliceGroup);

      await waitFor(() => screen.getByRole("button", { name: /edit/i }));
      await user.click(screen.getByRole("button", { name: /edit/i }));

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /delete rule/i })).toBeInTheDocument();
      });
    });

    it("shows Delete Rule button in edit sheet", async () => {
      const user = userEvent.setup();
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        const items = screen.getAllByText("Alice Chen");
        expect(items.length).toBeGreaterThanOrEqual(1);
      });

      const allButtons = screen.getAllByRole("button");
      const aliceGroup = allButtons.find(
        (b) => b.textContent?.includes("Alice Chen") && b.textContent?.includes("rule"),
      )!;
      await user.click(aliceGroup);
      await waitFor(() => screen.getByRole("button", { name: /edit/i }));
      await user.click(screen.getByRole("button", { name: /edit/i }));

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /delete rule/i })).toBeInTheDocument();
      });
    });

    it("calls DELETE on Delete Rule", async () => {
      const user = userEvent.setup();
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => {
        const items = screen.getAllByText("Alice Chen");
        expect(items.length).toBeGreaterThanOrEqual(1);
      });

      const allButtons = screen.getAllByRole("button");
      const aliceGroup = allButtons.find(
        (b) => b.textContent?.includes("Alice Chen") && b.textContent?.includes("rule"),
      )!;
      await user.click(aliceGroup);
      await waitFor(() => screen.getByRole("button", { name: /edit/i }));
      await user.click(screen.getByRole("button", { name: /edit/i }));

      await waitFor(() => screen.getByRole("button", { name: /delete rule/i }));
      await user.click(screen.getByRole("button", { name: /delete rule/i }));

      await waitFor(() => {
        expect(mockApi.delete).toHaveBeenCalledWith("/availability/rules/r1");
      });
    });

    it("shows service checkboxes when employee is selected", async () => {
      const user = userEvent.setup();
      renderWithProviders(<AvailabilityPage />);
      await waitFor(() => screen.getByText(/global \(all employees\)/i));

      const selects = screen.getAllByRole("combobox");
      await user.selectOptions(selects[0], "e1");

      await waitFor(() => {
        expect(screen.getByText("Facial")).toBeInTheDocument();
        expect(screen.getByText("Massage")).toBeInTheDocument();
      });
    });
  });

  describe("Calendar tab", () => {
    it("switches to calendar tab", async () => {
      const user = userEvent.setup();
      renderWithProviders(<AvailabilityPage />);

      await user.click(screen.getByRole("button", { name: /^calendar$/i }));

      await waitFor(() => {
        expect(screen.getByTestId("fullcalendar")).toBeInTheDocument();
      });
    });

    it("hides Add Rule button on calendar tab", async () => {
      const user = userEvent.setup();
      renderWithProviders(<AvailabilityPage />);

      await user.click(screen.getByRole("button", { name: /^calendar$/i }));

      await waitFor(() => {
        expect(screen.queryByRole("button", { name: /add rule/i })).not.toBeInTheDocument();
      });
    });
  });
});
