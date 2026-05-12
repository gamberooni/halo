import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider, _setAuthTokenForTesting } from "../../../lib/auth";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import AppointmentsPage from "./AppointmentsPage";

// ── Mocks ──────────────────────────────────────────────────────────────────────

vi.mock("@fullcalendar/react", () => ({
  default: vi.fn(() => <div data-testid="fullcalendar" />),
}));
vi.mock("@fullcalendar/daygrid", () => ({ default: {} }));
vi.mock("@fullcalendar/timegrid", () => ({ default: {} }));
vi.mock("@fullcalendar/interaction", () => ({ default: {} }));

const mockApi = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  delete: vi.fn(),
}));
vi.mock("../../../api/axios-instance", () => ({ default: mockApi }));

// ── Fixtures ──────────────────────────────────────────────────────────────────

const EMPLOYEES = [
  { id: "e1", name: "Alice", service_ids: ["s1"], is_active: true },
  { id: "e2", name: "Bob", service_ids: ["s2"], is_active: true },
];
const CUSTOMERS = [
  { id: "c1", name: "John Doe", email: "john@example.com", phone: "555-0001" },
];
const SERVICES = [
  { id: "s1", name: "Massage", duration_minutes: 60 },
  { id: "s2", name: "Facial", duration_minutes: 45 },
];

const APPT_CONFIRMED = {
  id: "a1",
  title: "Appointment",
  start_time: "2026-05-11T10:00:00Z",
  end_time: "2026-05-11T11:00:00Z",
  status: "confirmed",
  employee_id: "e1",
  customer_id: "c1",
  service_id: "s1",
  customer_name: "John Doe",
  customer_email: "john@example.com",
  customer_phone: "555-0001",
  employee_name: "Alice",
  service_name: "Massage",
};

const APPT_PENDING = {
  id: "a2",
  title: "Appointment 2",
  start_time: "2026-05-11T14:00:00Z",
  end_time: "2026-05-11T15:00:00Z",
  status: "pending_confirmation",
  employee_id: "e2",
  customer_id: "c1",
  service_id: "s2",
  customer_name: "John Doe",
  customer_email: "john@example.com",
  customer_phone: null,
  employee_name: "Bob",
  service_name: "Facial",
};

const APPT_CANCELLED = {
  id: "a3",
  title: "Cancelled Appt",
  start_time: "2026-05-11T16:00:00Z",
  end_time: "2026-05-11T17:00:00Z",
  status: "cancelled",
  employee_id: null,
  customer_id: null,
  service_id: null,
  customer_name: null,
  customer_email: null,
  customer_phone: null,
  employee_name: null,
  service_name: null,
};

// ── Helpers ───────────────────────────────────────────────────────────────────

function makeQC() {
  return new QueryClient({ defaultOptions: { queries: { retry: false } } });
}

function setAdminAuth() {
  const user = {
    id: "u1",
    email: "admin@test.com",
    role: "admin",
    employee_id: null,
    employee_name: null,
    must_change_password: false,
    outlet_ids: [],
  };
  localStorage.setItem("halo_auth_token", "tok");
  localStorage.setItem("halo_auth_user", JSON.stringify(user));
  _setAuthTokenForTesting("tok");
}

function setStaffAuth(employeeId = "e1") {
  const user = {
    id: "u2",
    email: "staff@test.com",
    role: "staff",
    employee_id: employeeId,
    employee_name: "Alice",
    must_change_password: false,
    outlet_ids: ["o1"],
  };
  localStorage.setItem("halo_auth_token", "tok");
  localStorage.setItem("halo_auth_user", JSON.stringify(user));
  _setAuthTokenForTesting("tok");
}

function renderPage(
  props: { employeeId?: string; outletId?: string; hideEmployeeFilter?: boolean } = {},
  path = "/appointments",
) {
  const qc = makeQC();
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <AuthProvider>
          <AppointmentsPage {...props} />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

// ── Setup / Teardown ──────────────────────────────────────────────────────────

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  _setAuthTokenForTesting(null);

  mockApi.get.mockImplementation((url: string) => {
    if (url === "/employees") return Promise.resolve({ data: EMPLOYEES });
    if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
    if (url === "/services") return Promise.resolve({ data: SERVICES });
    if (url === "/appointments") return Promise.resolve({ data: [APPT_CONFIRMED, APPT_PENDING, APPT_CANCELLED] });
    return Promise.resolve({ data: [] });
  });
  mockApi.post.mockResolvedValue({ data: {} });
  mockApi.patch.mockResolvedValue({ data: { ...APPT_CONFIRMED, title: "Updated" } });
  mockApi.delete.mockResolvedValue({ data: {} });
});

afterEach(() => {
  localStorage.clear();
  _setAuthTokenForTesting(null);
});

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("AppointmentsPage", () => {
  describe("rendering", () => {
    it("renders heading and view mode buttons", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByText("Appointments")).toBeInTheDocument();
      });
      expect(screen.getByText("Calendar")).toBeInTheDocument();
      expect(screen.getByText("Table")).toBeInTheDocument();
    });

    it("renders FullCalendar in calendar view by default", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByTestId("fullcalendar")).toBeInTheDocument();
      });
    });

    it("renders New Appointment button for admin", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /new appointment/i })).toBeInTheDocument();
      });
    });

    it("does NOT render New Appointment button for staff", async () => {
      setStaffAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.queryByRole("button", { name: /new appointment/i })).not.toBeInTheDocument();
      });
    });

    it("renders filter buttons (Customers, Services)", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /customers/i })).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /services/i })).toBeInTheDocument();
      });
    });

    it("renders Employees filter when hideEmployeeFilter is false", async () => {
      setAdminAuth();
      renderPage({ hideEmployeeFilter: false });
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /employees/i })).toBeInTheDocument();
      });
    });

    it("does NOT render Employees filter when hideEmployeeFilter is true", async () => {
      setAdminAuth();
      renderPage({ hideEmployeeFilter: true });
      await waitFor(() => {
        expect(screen.queryByRole("button", { name: /employees/i })).not.toBeInTheDocument();
      });
    });
  });

  describe("view mode toggle", () => {
    it("switches to table view when Table button clicked", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByTestId("fullcalendar")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByText("Table"));
      await waitFor(() => {
        expect(screen.queryByTestId("fullcalendar")).not.toBeInTheDocument();
      });
    });

    it("shows Hide Agenda button in calendar mode", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /hide agenda/i })).toBeInTheDocument();
      });
    });

    it("hides Agenda button when in table mode", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByText("Table")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByText("Table"));
      await waitFor(() => {
        expect(screen.queryByRole("button", { name: /hide agenda/i })).not.toBeInTheDocument();
        expect(screen.queryByRole("button", { name: /agenda/i })).not.toBeInTheDocument();
      });
    });
  });

  describe("pending confirmations banner", () => {
    it("shows pending banner when there are pending appointments", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByText(/1 appointment.*pending confirmation/i)).toBeInTheDocument();
      });
    });

    it("shows Confirm and Decline buttons in banner for admin", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        const confirmBtns = screen.getAllByRole("button", { name: /confirm/i });
        expect(confirmBtns.length).toBeGreaterThan(0);
        expect(screen.getByRole("button", { name: /decline/i })).toBeInTheDocument();
      });
    });

    it("shows View button but not Confirm for staff", async () => {
      setStaffAuth("e2"); // matches pending appt employee_id
      renderPage();
      await waitFor(() => {
        expect(screen.getByText(/pending confirmation/i)).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /view/i })).toBeInTheDocument();
        // staff doesn't see Confirm/Decline in pending banner
        expect(screen.queryByRole("button", { name: /decline/i })).not.toBeInTheDocument();
      });
    });

    it("staff only sees their own pending appointments", async () => {
      // Staff e1 does not match pending appt's employee_id (e2)
      setStaffAuth("e1");
      renderPage();
      await waitFor(() => {
        expect(screen.getByText("Appointments")).toBeInTheDocument();
      });
      // No pending banner for e1 (pending appt belongs to e2)
      expect(screen.queryByText(/pending confirmation/i)).not.toBeInTheDocument();
    });
  });

  describe("show cancelled toggle", () => {
    it("shows Show cancelled button", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByText("Show cancelled")).toBeInTheDocument();
      });
    });

    it("toggles to Hide cancelled when clicked", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByText("Show cancelled")).toBeInTheDocument();
      });
      fireEvent.click(screen.getByText("Show cancelled"));
      expect(screen.getByText("Hide cancelled")).toBeInTheDocument();
    });
  });

  // Helper: open detail sheet for the first confirmed appointment (sorted by time)
  async function openConfirmedDetailSheet() {
    setAdminAuth();
    renderPage();
    // Wait for agenda to load — confirmed appt (10:00) sorts before pending (14:00)
    await waitFor(() => {
      const buttons = screen.getAllByRole("button");
      const apptBtn = buttons.find((b) => b.textContent?.includes("John Doe"));
      expect(apptBtn).toBeTruthy();
    });
    // Click the first "John Doe" button (confirmed, 10:00 < 14:00)
    const buttons = screen.getAllByRole("button");
    const apptBtn = buttons.find((b) => b.textContent?.includes("John Doe"));
    fireEvent.click(apptBtn!);
    await waitFor(() => {
      expect(screen.getByText("Appointment Details")).toBeInTheDocument();
    });
  }

  describe("appointment detail sheet", () => {
    it("selecting an appointment via agenda opens detail sheet", async () => {
      await openConfirmedDetailSheet();
      expect(screen.getByText("Appointment Details")).toBeInTheDocument();
    });

    it("shows Edit and Cancel Appointment for confirmed appointments", async () => {
      await openConfirmedDetailSheet();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /^edit$/i })).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /cancel appointment/i })).toBeInTheDocument();
      });
    });
  });

  describe("edit flow", () => {
    async function openEditSheet() {
      await openConfirmedDetailSheet();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /^edit$/i })).toBeInTheDocument();
      });
      fireEvent.click(screen.getByRole("button", { name: /^edit$/i }));
      await waitFor(() => {
        expect(screen.getByText("Edit Appointment")).toBeInTheDocument();
      });
    }

    it("opens edit form when Edit button clicked", async () => {
      await openEditSheet();
      expect(screen.getByRole("button", { name: /^save$/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /^cancel$/i })).toBeInTheDocument();
    });

    it("shows 'No changes to save' error when nothing changed", async () => {
      await openEditSheet();
      fireEvent.click(screen.getByRole("button", { name: /^save$/i }));
      await waitFor(() => {
        expect(screen.getByText("No changes to save.")).toBeInTheDocument();
      });
    });

    it("calls api.patch when title is changed and saved", async () => {
      await openEditSheet();
      const titleInput = screen.getByDisplayValue("Appointment");
      fireEvent.change(titleInput, { target: { value: "Updated Appt" } });
      fireEvent.click(screen.getByRole("button", { name: /^save$/i }));
      await waitFor(() => {
        expect(mockApi.patch).toHaveBeenCalledWith(
          "/appointments/a1",
          expect.objectContaining({ title: "Updated Appt" }),
        );
      });
    });

    it("Cancel button in edit mode returns to detail view", async () => {
      await openEditSheet();
      fireEvent.click(screen.getByRole("button", { name: /^cancel$/i }));
      await waitFor(() => {
        expect(screen.getByText("Appointment Details")).toBeInTheDocument();
      });
    });
  });

  describe("cancel appointment flow", () => {
    it("Cancel Appointment button opens AlertDialog", async () => {
      await openConfirmedDetailSheet();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /cancel appointment/i })).toBeInTheDocument();
      });
      fireEvent.click(screen.getByRole("button", { name: /cancel appointment/i }));
      await waitFor(() => {
        expect(screen.getByText(/cancel this appointment/i)).toBeInTheDocument();
      });
    });

    it("confirms cancel calls api.delete", async () => {
      await openConfirmedDetailSheet();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /cancel appointment/i })).toBeInTheDocument();
      });
      fireEvent.click(screen.getByRole("button", { name: /cancel appointment/i }));
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /^confirm$/i })).toBeInTheDocument();
      });
      fireEvent.click(screen.getByRole("button", { name: /^confirm$/i }));
      await waitFor(() => {
        expect(mockApi.delete).toHaveBeenCalledWith("/appointments/a1");
      });
    });
  });

  describe("confirm appointment", () => {
    it("clicking Confirm on pending appt calls api.post confirm", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        // Find the Confirm button in pending banner (first one)
        const confirmBtns = screen.getAllByRole("button", { name: /confirm/i });
        // First confirm is inline in pending banner
        fireEvent.click(confirmBtns[0]);
      });
      await waitFor(() => {
        expect(mockApi.post).toHaveBeenCalledWith("/appointments/a2/confirm");
      });
    });
  });

  describe("New Appointment sheet", () => {
    it("clicking New Appointment opens booking sheet", async () => {
      setAdminAuth();
      renderPage();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /new appointment/i })).toBeInTheDocument();
      });
      fireEvent.click(screen.getByRole("button", { name: /new appointment/i }));
      await waitFor(() => {
        // Sheet title is a heading; use getByRole to distinguish from the button
        expect(screen.getByRole("heading", { name: /new appointment/i })).toBeInTheDocument();
      });
    });
  });

  describe("outlet-scoped requests", () => {
    it("fetches appointments from outlet-specific URL when outletId provided", async () => {
      setAdminAuth();
      mockApi.get.mockImplementation((url: string) => {
        if (url === "/outlets/o1/appointments") return Promise.resolve({ data: [] });
        if (url === "/outlets/o1/customers") return Promise.resolve({ data: [] });
        if (url === "/outlets/o1/services") return Promise.resolve({ data: [] });
        if (url === "/employees") return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });
      renderPage({ outletId: "o1" });
      await waitFor(() => {
        expect(mockApi.get).toHaveBeenCalledWith(
          "/outlets/o1/appointments",
          expect.anything(),
        );
      });
    });
  });
});
