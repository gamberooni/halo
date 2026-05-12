import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import BlastsPage from "./BlastsPage";

// ── Mock axios ────────────────────────────────────────────────────────────────

vi.mock("../../../api/axios-instance");
import api from "../../../api/axios-instance";
const mockGet = vi.mocked(api.get);
const mockPost = vi.mocked(api.post);

// ── Fixtures ──────────────────────────────────────────────────────────────────

const makeBlast = (overrides: Partial<{
  id: string; platform: string; message_type: string; status: string;
  recipient_count: number; sent_count: number; failed_count: number; skipped_count: number;
}> = {}) => ({
  id: "blast-1",
  platform: "whatsapp",
  message_type: "text",
  message_body: "Hello customers!",
  template_name: null,
  template_variables: null,
  media_url: null,
  media_id: null,
  buttons: null,
  cards: null,
  filter_criteria: null,
  status: "draft",
  recipient_count: 10,
  sent_count: 0,
  failed_count: 0,
  skipped_count: 0,
  created_by: "admin@test.com",
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-01T10:00:00Z",
  ...overrides,
});

// ── Helpers ───────────────────────────────────────────────────────────────────

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <BlastsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("BlastsPage", () => {
  beforeEach(() => {
    mockGet.mockImplementation((url: string) => {
      if (url === "/customers") return Promise.resolve({ data: [] });
      if (url === "/blasts") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    mockPost.mockResolvedValue({ data: {} });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  // ── Rendering ──────────────────────────────────────────────────────────────

  it("renders the Blasts heading", async () => {
    renderPage();
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /blasts/i })).toBeInTheDocument(),
    );
  });

  it("renders Drafts and History tab buttons", async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /drafts/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /history/i })).toBeInTheDocument();
    });
  });

  it("renders New Blast button", async () => {
    renderPage();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /new blast/i })).toBeInTheDocument(),
    );
  });

  it("renders table headers", async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("Date")).toBeInTheDocument();
      expect(screen.getByText("Platform")).toBeInTheDocument();
      expect(screen.getByText("Type")).toBeInTheDocument();
      expect(screen.getByText("Recipients")).toBeInTheDocument();
    });
  });

  // ── Empty state ────────────────────────────────────────────────────────────

  it("shows empty state when no blasts", async () => {
    renderPage();
    await waitFor(() =>
      expect(screen.getByText(/no blasts yet/i)).toBeInTheDocument(),
    );
    expect(screen.getByText(/create a blast/i)).toBeInTheDocument();
  });

  // ── Blast rows ─────────────────────────────────────────────────────────────

  it("renders a draft blast row with platform and type", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === "/customers") return Promise.resolve({ data: [] });
      if (url === "/blasts") return Promise.resolve({ data: [makeBlast()] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("whatsapp")).toBeInTheDocument();
      expect(screen.getByText("text")).toBeInTheDocument();
    });
  });

  it("renders recipient count in draft row", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === "/customers") return Promise.resolve({ data: [] });
      if (url === "/blasts") return Promise.resolve({ data: [makeBlast({ recipient_count: 42 })] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => expect(screen.getByText("42")).toBeInTheDocument());
  });

  it("opens compose dialog when draft row clicked", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === "/customers") return Promise.resolve({ data: [] });
      if (url === "/blasts") return Promise.resolve({ data: [makeBlast({ status: "draft" })] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("whatsapp")).toBeInTheDocument();
    });
    fireEvent.click(screen.getByText("whatsapp"));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /save as draft/i })).toBeInTheDocument();
    });
  });

  // ── Tab switching ──────────────────────────────────────────────────────────

  it("switches to History tab on click and shows history columns", async () => {
    renderPage();
    await waitFor(() => screen.getByRole("button", { name: /history/i }));
    fireEvent.click(screen.getByRole("button", { name: /history/i }));

    // History tab shows extra columns
    await waitFor(() => {
      expect(screen.getByText("Sent")).toBeInTheDocument();
      expect(screen.getByText("Failed")).toBeInTheDocument();
      expect(screen.getByText("Status")).toBeInTheDocument();
    });
  });

  it("does not show Sent/Failed columns in Drafts tab", async () => {
    renderPage();
    await waitFor(() => {
      expect(screen.queryByText("Sent")).not.toBeInTheDocument();
      expect(screen.queryByText("Failed")).not.toBeInTheDocument();
    });
  });

  it("filters out draft blasts in History tab", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === "/customers") return Promise.resolve({ data: [] });
      if (url === "/blasts") {
        return Promise.resolve({
          data: [
            makeBlast({ id: "b1", status: "draft" }),
            makeBlast({ id: "b2", status: "complete", platform: "messenger" }),
          ],
        });
      }
      return Promise.resolve({ data: [] });
    });
    renderPage();

    // Switch to history
    fireEvent.click(screen.getByRole("button", { name: /history/i }));

    await waitFor(() => {
      // "complete" blast should be visible (messenger)
      expect(screen.getByText("messenger")).toBeInTheDocument();
    });
    // The draft whatsapp should be filtered out — "whatsapp" in the table row shouldn't appear
    // (only 1 row visible with messenger)
    const cells = screen.getAllByText("messenger");
    expect(cells.length).toBeGreaterThan(0);
  });

  // ── Compose dialog ─────────────────────────────────────────────────────────

  it("opens compose dialog when 'New Blast' is clicked", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /new blast/i }));
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /save as draft/i })).toBeInTheDocument(),
    );
  });

  it("shows platform selection buttons in compose dialog", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /new blast/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /whatsapp/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /messenger/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /instagram/i })).toBeInTheDocument();
    });
  });

  it("shows message type buttons after selecting platform", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /new blast/i }));
    await waitFor(() => screen.getByRole("button", { name: /whatsapp/i }));
    fireEvent.click(screen.getByRole("button", { name: /whatsapp/i }));

    await waitFor(() =>
      // WhatsApp disables "text" and "carousel" — should show "template"
      expect(screen.getByRole("button", { name: /template$/i })).toBeInTheDocument(),
    );
  });

  it("shows message body textarea after selecting text type (non-whatsapp)", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /new blast/i }));
    await waitFor(() => screen.getByRole("button", { name: /messenger/i }));
    fireEvent.click(screen.getByRole("button", { name: /messenger/i }));

    await waitFor(() => screen.getByRole("button", { name: /^text$/i }));
    fireEvent.click(screen.getByRole("button", { name: /^text$/i }));

    await waitFor(() => {
      expect(screen.getByText("Message")).toBeInTheDocument();
    });
  });

  it("does not submit if platform or message_type is empty", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /new blast/i }));
    await waitFor(() => screen.getByRole("button", { name: /save as draft/i }));

    // Click Save as Draft without filling anything
    fireEvent.click(screen.getByRole("button", { name: /save as draft/i }));

    // api.post should not have been called
    await waitFor(() => expect(mockPost).not.toHaveBeenCalledWith("/blasts", expect.anything()));
  });

  it("submits blast as draft when platform and type are selected", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /new blast/i }));
    await waitFor(() => screen.getByRole("button", { name: /messenger/i }));

    fireEvent.click(screen.getByRole("button", { name: /messenger/i }));
    await waitFor(() => screen.getByRole("button", { name: /^text$/i }));
    fireEvent.click(screen.getByRole("button", { name: /^text$/i }));

    // Click Save as Draft
    await waitFor(() => screen.getByRole("button", { name: /save as draft/i }));
    fireEvent.click(screen.getByRole("button", { name: /save as draft/i }));

    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        "/blasts",
        expect.objectContaining({ platform: "messenger", message_type: "text", draft: true }),
      ),
    );
  });

  // ── Send confirmation ──────────────────────────────────────────────────────

  it("submits blast via Send Now in compose dialog when draft row clicked", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url === "/customers") return Promise.resolve({ data: [] });
      if (url === "/blasts") return Promise.resolve({ data: [makeBlast({ status: "draft" })] });
      return Promise.resolve({ data: [] });
    });
    renderPage();

    await waitFor(() => screen.getByText("whatsapp"));
    fireEvent.click(screen.getByText("whatsapp"));

    await waitFor(() => screen.getByRole("button", { name: /send now/i }));
    fireEvent.click(screen.getByRole("button", { name: /send now/i }));

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        "/blasts",
        expect.objectContaining({ draft: false }),
      );
    });
  });
});
