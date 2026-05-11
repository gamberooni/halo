import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../../lib/auth";
import LiveQueuePage from "./LiveQueuePage";
import React from "react";

// ── Mock axios ────────────────────────────────────────────────────────────────

vi.mock("../../../api/axios-instance");
import api from "../../../api/axios-instance";
const mockGet = vi.mocked(api.get);
const mockPatch = vi.mocked(api.patch);

// ── Fixtures ──────────────────────────────────────────────────────────────────

const makeConversation = (overrides: Partial<{
  id: string; customer_name: string | null; customer_email: string | null;
  customer_phone: string | null; platform: string; status: string;
  handover_summary: string | null; outlet_id: string | null; outlet_name: string | null;
}> = {}) => ({
  id: "conv-1",
  customer_name: "Alice Smith",
  customer_email: "alice@example.com",
  customer_phone: "+60123456789",
  platform: "whatsapp",
  status: "active",
  handover_summary: null,
  outlet_id: "outlet-1",
  outlet_name: "KLCC",
  updated_at: new Date().toISOString(),
  ...overrides,
});

// ── Helpers ───────────────────────────────────────────────────────────────────

function setAdminAuth() {
  localStorage.setItem("halo_auth_token", "test-token");
  localStorage.setItem(
    "halo_auth_user",
    JSON.stringify({ id: "u1", email: "admin@test.com", role: "admin", outlet_ids: [] }),
  );
  (window as unknown as Record<string, unknown>).__auth_token__ = "test-token";
}

function renderPage(props: { outletId?: string } = {}) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AuthProvider>
          <LiveQueuePage {...props} />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("LiveQueuePage", () => {
  beforeEach(() => {
    mockGet.mockResolvedValue({ data: [] });
    mockPatch.mockResolvedValue({ data: {} });
  });

  afterEach(() => {
    localStorage.clear();
    (window as unknown as Record<string, unknown>).__auth_token__ = null;
    vi.clearAllMocks();
    vi.useRealTimers();
  });

  // ── Rendering ──────────────────────────────────────────────────────────────

  it("renders the heading", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("heading", { name: /live queue/i })).toBeInTheDocument());
  });

  it("renders search input", async () => {
    renderPage();
    await waitFor(() =>
      expect(screen.getByPlaceholderText(/search by name/i)).toBeInTheDocument(),
    );
  });

  it("renders status filter buttons", async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Active" })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Pending" })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "In Progress" })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Resolved" })).toBeInTheDocument();
    });
  });

  // ── Empty state ────────────────────────────────────────────────────────────

  it("shows empty state when no conversations", async () => {
    mockGet.mockResolvedValue({ data: [] });
    renderPage();
    await waitFor(() =>
      expect(screen.getByText(/no conversations/i)).toBeInTheDocument(),
    );
    expect(screen.getByText(/all caught up/i)).toBeInTheDocument();
  });

  // ── Conversation cards ─────────────────────────────────────────────────────

  it("renders a conversation card with customer name", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation()] });
    renderPage();
    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());
  });

  it("shows customer email on card", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation()] });
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
  });

  it("shows 'Unknown' when customer_name is null", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ customer_name: null })] });
    renderPage();
    await waitFor(() => expect(screen.getByText("Unknown")).toBeInTheDocument());
  });

  it("shows 'Take Over' button for pending_human conversations", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ status: "pending_human" })] });
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /take over/i })).toBeInTheDocument());
  });

  it("shows 'View' button for non-pending conversations", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ status: "active" })] });
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /^view$/i })).toBeInTheDocument());
  });

  it("shows outlet name on card", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ outlet_name: "KLCC Branch" })] });
    renderPage();
    await waitFor(() => expect(screen.getByText(/klcc branch/i)).toBeInTheDocument());
  });

  it("shows handover_summary when present", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ handover_summary: "Customer is angry" })] });
    renderPage();
    await waitFor(() => expect(screen.getByText(/customer is angry/i)).toBeInTheDocument());
  });

  it("renders multiple conversations", async () => {
    mockGet.mockResolvedValue({
      data: [
        makeConversation({ id: "c1", customer_name: "Alice" }),
        makeConversation({ id: "c2", customer_name: "Bob" }),
        makeConversation({ id: "c3", customer_name: "Carol" }),
      ],
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("Alice")).toBeInTheDocument();
      expect(screen.getByText("Bob")).toBeInTheDocument();
      expect(screen.getByText("Carol")).toBeInTheDocument();
    });
  });

  // ── Status badge labels ────────────────────────────────────────────────────

  it("shows 'Active' badge for active status", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ status: "active" })] });
    renderPage();
    await waitFor(() => expect(screen.getAllByText("Active").length).toBeGreaterThan(0));
  });

  it("shows 'Pending' badge for pending_human status", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ status: "pending_human" })] });
    renderPage();
    // "Pending" appears in both the filter button and the badge
    await waitFor(() => expect(screen.getAllByText("Pending").length).toBeGreaterThanOrEqual(2));
  });

  it("shows 'In Progress' badge for human_active status", async () => {
    mockGet.mockResolvedValue({ data: [makeConversation({ status: "human_active" })] });
    renderPage();
    await waitFor(() => expect(screen.getAllByText("In Progress").length).toBeGreaterThan(0));
  });

  // ── Status filter toggle ───────────────────────────────────────────────────

  it("toggles status filter button active state on click", async () => {
    mockGet.mockResolvedValue({ data: [] });
    renderPage();

    const activeBtn = screen.getByRole("button", { name: "Active" });
    expect(activeBtn.className).not.toMatch(/bg-primary text-primary-foreground/);

    fireEvent.click(activeBtn);
    await waitFor(() =>
      expect(activeBtn.className).toMatch(/bg-primary text-primary-foreground/),
    );

    // Second click removes the active state
    fireEvent.click(activeBtn);
    await waitFor(() =>
      expect(activeBtn.className).not.toMatch(/bg-primary text-primary-foreground/),
    );
  });

  it("passes status filter as query param when single status selected", async () => {
    mockGet.mockResolvedValue({ data: [] });
    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Pending" }));
    await waitFor(() => {
      // Finds the call that includes a status param
      const calls = mockGet.mock.calls;
      const filtered = calls.find(
        (c) => c[1]?.params?.status === "pending_human",
      );
      expect(filtered).toBeTruthy();
    });
  });

  // ── Unassigned outlet warning ──────────────────────────────────────────────

  it("shows unassigned warning for admin when outlet_id is null", async () => {
    setAdminAuth();
    // isGlobalAdmin = admin role + no outletId prop
    mockGet.mockResolvedValue({ data: [makeConversation({ outlet_id: null, outlet_name: null })] });
    renderPage();
    await waitFor(() =>
      expect(screen.getByText(/unassigned.*routing/i)).toBeInTheDocument(),
    );
  });

  // ── Polling interval ───────────────────────────────────────────────────────

  it("polls for conversations every 10 seconds", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    mockGet.mockResolvedValue({ data: [] });
    renderPage();

    await waitFor(() => expect(mockGet).toHaveBeenCalledTimes(1));

    // Advance 10 seconds to trigger interval
    await act(async () => {
      vi.advanceTimersByTime(10000);
    });
    await waitFor(() => expect(mockGet).toHaveBeenCalledTimes(2));
    vi.useRealTimers();
  });

  // ── Search ─────────────────────────────────────────────────────────────────

  it("filters conversations by customer name via search", async () => {
    mockGet.mockResolvedValue({
      data: [
        makeConversation({ id: "c1", customer_name: "Alice Smith" }),
        makeConversation({ id: "c2", customer_name: "Bob Jones" }),
      ],
    });
    renderPage();

    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());

    fireEvent.change(screen.getByPlaceholderText(/search by name/i), {
      target: { value: "Bob" },
    });

    await waitFor(() => {
      expect(screen.getByText("Bob Jones")).toBeInTheDocument();
      expect(screen.queryByText("Alice Smith")).not.toBeInTheDocument();
    });
  });

  it("shows no results empty state after filtering with no match", async () => {
    mockGet.mockResolvedValue({
      data: [makeConversation({ customer_name: "Alice Smith" })],
    });
    renderPage();

    await waitFor(() => expect(screen.getByText("Alice Smith")).toBeInTheDocument());

    fireEvent.change(screen.getByPlaceholderText(/search by name/i), {
      target: { value: "zzznomatch" },
    });

    await waitFor(() =>
      expect(screen.getByText(/no conversations/i)).toBeInTheDocument(),
    );
  });
});
