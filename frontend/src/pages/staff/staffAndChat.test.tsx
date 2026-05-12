import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider, _setAuthTokenForTesting } from "../../lib/auth";
import { OutletProvider } from "../../lib/outletContext";
import { useWebSocket } from "../../lib/useWebSocket";
import { StaffAppointmentsPage } from "./StaffPages";
import ChatApp from "../chat/App";

// ── Mocks ──────────────────────────────────────────────────────────────────────

const mockApi = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));
vi.mock("../../api/axios-instance", () => ({ default: mockApi }));

// Mock useWebSocket so chat tests don't require actual WS
const mockSendMessage = vi.fn();
vi.mock("../../lib/useWebSocket", () => ({
  useWebSocket: vi.fn(() => ({
    messages: [],
    sendMessage: mockSendMessage,
    connected: true,
    terminated: false,
  })),
}));

// Mock AppointmentsPage (used by StaffPages)
vi.mock("../admin/appointments/AppointmentsPage", () => ({
  default: vi.fn(({ employeeId, hideEmployeeFilter }: { employeeId: string; hideEmployeeFilter?: boolean }) => (
    <div data-testid="appointments-page">
      employeeId={employeeId} hideEmployee={String(hideEmployeeFilter)}
    </div>
  )),
}));

// ── Helpers ───────────────────────────────────────────────────────────────────

function setStaffAuth(employeeId: string | null = "e1") {
  const user = {
    id: "u1",
    email: "staff@test.com",
    role: "staff",
    employee_id: employeeId,
    employee_name: employeeId ? "Alice" : null,
    must_change_password: false,
    outlet_ids: ["o1"],
  };
  localStorage.setItem("halo_auth_token", "tok");
  localStorage.setItem("halo_auth_user", JSON.stringify(user));
  _setAuthTokenForTesting("tok");
}

function renderStaffPage() {
  return render(
    <MemoryRouter initialEntries={["/staff/appointments"]}>
      <AuthProvider>
        <OutletProvider>
          <StaffAppointmentsPage />
        </OutletProvider>
      </AuthProvider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  _setAuthTokenForTesting(null);
  mockApi.get.mockResolvedValue({ data: [] });
  // Reset useWebSocket mock to defaults
  vi.mocked(useWebSocket).mockReturnValue({
    messages: [],
    sendMessage: mockSendMessage,
    connected: true,
    terminated: false,
  });
});

afterEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  _setAuthTokenForTesting(null);
});

// ── StaffPages Tests ──────────────────────────────────────────────────────────

describe("StaffAppointmentsPage", () => {
  it("shows 'No Employee Linked' when user has no employee_id", async () => {
    setStaffAuth(null);
    renderStaffPage();
    await waitFor(() => {
      expect(screen.getByText(/no employee linked/i)).toBeInTheDocument();
      expect(
        screen.getByText(/your account is not linked to an employee record/i),
      ).toBeInTheDocument();
    });
  });

  it("renders AppointmentsPage with employeeId when user has employee_id", async () => {
    setStaffAuth("e1");
    renderStaffPage();
    await waitFor(() => {
      expect(screen.getByTestId("appointments-page")).toBeInTheDocument();
      expect(screen.getByText(/employeeId=e1/)).toBeInTheDocument();
    });
  });

  it("passes hideEmployeeFilter=true to AppointmentsPage", async () => {
    setStaffAuth("e1");
    renderStaffPage();
    await waitFor(() => {
      expect(screen.getByText(/hideEmployee=true/)).toBeInTheDocument();
    });
  });
});

// ── ChatApp Tests ─────────────────────────────────────────────────────────────

describe("ChatApp", () => {
  function setupWS(overrides: {
    messages?: { id: string; role: string; content: string }[];
    connected?: boolean;
    terminated?: boolean;
  } = {}) {
    vi.mocked(useWebSocket).mockReturnValue({
      messages: overrides.messages ?? [],
      sendMessage: mockSendMessage,
      connected: overrides.connected ?? true,
      terminated: overrides.terminated ?? false,
    });
  }

  function renderChatApp() {
    return render(
      <MemoryRouter>
        <ChatApp />
      </MemoryRouter>,
    );
  }

  beforeEach(() => {
    sessionStorage.clear();
  });

  afterEach(() => {
    sessionStorage.clear();
  });

  it("shows EmailGate when no conversationId in sessionStorage", async () => {
    sessionStorage.clear();
    setupWS();
    renderChatApp();
    // EmailGate renders an email input
    await waitFor(() => {
      expect(document.querySelector("input[type='email']")).toBeInTheDocument();
    });
  });

  it("shows chat interface when conversationId is in sessionStorage", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: true });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByText("Booking Assistant")).toBeInTheDocument();
    });
  });

  it("shows 'Connected' status when connected=true", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: true, terminated: false });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByText("Connected")).toBeInTheDocument();
    });
  });

  it("shows 'Reconnecting...' status when not connected and not terminated", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: false, terminated: false });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByText("Reconnecting...")).toBeInTheDocument();
    });
  });

  it("shows 'Session ended' status when terminated", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: false, terminated: true });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByText("Session ended")).toBeInTheDocument();
    });
  });

  it("shows 'This conversation has ended' message when terminated", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: false, terminated: true });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByText(/this conversation has ended/i)).toBeInTheDocument();
    });
  });

  it("shows 'Start a new one' link when terminated", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: false, terminated: true });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /start a new one/i })).toBeInTheDocument();
    });
  });

  it("clicking 'Start a new one' clears sessionStorage and shows EmailGate", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: false, terminated: true });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /start a new one/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /start a new one/i }));

    await waitFor(() => {
      expect(sessionStorage.getItem("conversation_id")).toBeNull();
      // After clearing, EmailGate should appear
      expect(document.querySelector("input[type='email']")).toBeInTheDocument();
    });
  });

  it("shows ChatInput (textarea) when connected and not terminated", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: true, terminated: false });
    renderChatApp();

    await waitFor(() => {
      expect(document.querySelector("textarea")).toBeInTheDocument();
    });
  });

  it("does NOT show ChatInput when terminated", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    setupWS({ connected: false, terminated: true });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByText(/this conversation has ended/i)).toBeInTheDocument();
    });

    expect(document.querySelector("textarea")).not.toBeInTheDocument();
  });

  it("renders message from messages array", async () => {
    sessionStorage.setItem("conversation_id", "conv-123");
    const msgs = [{ id: "m1", role: "assistant", content: "Hello there!" }];
    setupWS({ connected: true, messages: msgs });
    renderChatApp();

    await waitFor(() => {
      expect(screen.getByText("Hello there!")).toBeInTheDocument();
    });
  });
});
