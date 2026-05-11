import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import TakeoverPanel from "./TakeoverPanel";
import React from "react";

// ── Mock axios ────────────────────────────────────────────────────────────────

vi.mock("../../../api/axios-instance");
import api from "../../../api/axios-instance";
const mockGet = vi.mocked(api.get);
const mockPost = vi.mocked(api.post);
const mockPatch = vi.mocked(api.patch);

// ── Fixtures ──────────────────────────────────────────────────────────────────

const makeMessage = (overrides: Partial<{ id: string; role: string; content: string }> = {}) => ({
  id: "msg-1",
  role: "customer",
  content: "Hello, I need help",
  created_at: new Date().toISOString(),
  ...overrides,
});

const makeConvDetails = (overrides: Partial<{ outlet_id: string | null; outlet_name: string | null; status: string }> = {}) => ({
  id: "conv-1",
  outlet_id: "outlet-1",
  outlet_name: "KLCC",
  customer_name: "Alice",
  status: "pending_human",
  ...overrides,
});

const makeSnippet = (overrides: Partial<{ id: string; title: string; content: string }> = {}) => ({
  id: "snip-1",
  title: "Greeting",
  category: "General",
  content: "Hello! How can I help you today?",
  ...overrides,
});

// ── Helpers ───────────────────────────────────────────────────────────────────

function renderPanel(props: Partial<Parameters<typeof TakeoverPanel>[0]> = {}) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const onClose = vi.fn();
  const utils = render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <TakeoverPanel
          conversationId="conv-1"
          onClose={onClose}
          {...props}
        />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return { ...utils, onClose };
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("TakeoverPanel", () => {
  beforeEach(() => {
    // Default: empty messages, no snippets, no conv details
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) return Promise.resolve({ data: [] });
      if (url.includes("/snippets")) return Promise.resolve({ data: [] });
      if (url.includes("/conversations")) return Promise.resolve({ data: [makeConvDetails()] });
      return Promise.resolve({ data: [] });
    });
    mockPost.mockResolvedValue({ data: {} });
    mockPatch.mockResolvedValue({ data: {} });
  });

  afterEach(() => {
    vi.clearAllMocks();
    vi.useRealTimers();
  });

  // ── Rendering ──────────────────────────────────────────────────────────────

  it("renders 'Conversation' heading", async () => {
    renderPanel();
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /conversation/i })).toBeInTheDocument(),
    );
  });

  it("renders 'Reply' heading", async () => {
    renderPanel();
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /reply/i })).toBeInTheDocument(),
    );
  });

  it("renders send reply button", async () => {
    renderPanel();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /send reply/i })).toBeInTheDocument(),
    );
  });

  it("renders return to agent button", async () => {
    renderPanel();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /return to agent/i })).toBeInTheDocument(),
    );
  });

  it("renders mark resolved button", async () => {
    renderPanel();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /mark resolved/i })).toBeInTheDocument(),
    );
  });

  it("renders back to queue button", async () => {
    renderPanel();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /back to queue/i })).toBeInTheDocument(),
    );
  });

  it("renders snippets button", async () => {
    renderPanel();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /snippets/i })).toBeInTheDocument(),
    );
  });

  // ── Messages ───────────────────────────────────────────────────────────────

  it("shows skeleton while messages are loading", () => {
    // Keep the promise pending
    mockGet.mockImplementation(() => new Promise(() => {}));
    renderPanel();
    // Skeletons are rendered as divs with animate-pulse; check for their presence
    // The component renders 4 Skeleton elements while loading
    const skeletons = document.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it("renders message content after loading", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) {
        return Promise.resolve({ data: [makeMessage({ content: "I need a haircut" })] });
      }
      if (url.includes("/snippets")) return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [makeConvDetails()] });
    });
    renderPanel();
    await waitFor(() => expect(screen.getByText("I need a haircut")).toBeInTheDocument());
  });

  it("renders message role label", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) {
        return Promise.resolve({ data: [makeMessage({ role: "customer", content: "Hi" })] });
      }
      if (url.includes("/snippets")) return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [makeConvDetails()] });
    });
    renderPanel();
    await waitFor(() => expect(screen.getByText("customer")).toBeInTheDocument());
  });

  it("renders multiple messages", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) {
        return Promise.resolve({
          data: [
            makeMessage({ id: "m1", role: "customer", content: "Hello" }),
            makeMessage({ id: "m2", role: "assistant", content: "Hi there!" }),
            makeMessage({ id: "m3", role: "staff", content: "Let me check that." }),
          ],
        });
      }
      if (url.includes("/snippets")) return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [makeConvDetails()] });
    });
    renderPanel();
    await waitFor(() => {
      expect(screen.getByText("Hello")).toBeInTheDocument();
      expect(screen.getByText("Hi there!")).toBeInTheDocument();
      expect(screen.getByText("Let me check that.")).toBeInTheDocument();
    });
  });

  // ── Send reply ─────────────────────────────────────────────────────────────

  it("sends a reply on form submit and clears the textarea", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) return Promise.resolve({ data: [] });
      if (url.includes("/snippets")) return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [makeConvDetails()] });
    });
    renderPanel();

    const textarea = screen.getByPlaceholderText(/type your reply/i);
    fireEvent.change(textarea, { target: { value: "I can help you!" } });
    expect(textarea).toHaveValue("I can help you!");

    fireEvent.submit(textarea.closest("form")!);

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        "/chat/staff-message",
        expect.objectContaining({ content: "I can help you!" }),
      );
    });
    expect(textarea).toHaveValue("");
  });

  it("does not send an empty reply", async () => {
    renderPanel();

    const textarea = screen.getByPlaceholderText(/type your reply/i);
    // Leave textarea empty
    fireEvent.submit(textarea.closest("form")!);

    await waitFor(() => expect(mockPost).not.toHaveBeenCalled());
  });

  // ── Back to queue ──────────────────────────────────────────────────────────

  it("calls onClose when 'Back to Queue' is clicked", async () => {
    // <Button variant="outline" onClick={onClose}>Back to Queue</Button>
    const { onClose } = renderPanel();
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /back to queue/i })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /back to queue/i }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  // ── Return to agent ────────────────────────────────────────────────────────

  it("calls return-to-agent API and then onClose", async () => {
    const { onClose } = renderPanel();
    fireEvent.click(screen.getByRole("button", { name: /return to agent/i }));
    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        expect.stringContaining("/return-to-agent"),
      );
      expect(onClose).toHaveBeenCalled();
    });
  });

  // ── Resolve ────────────────────────────────────────────────────────────────

  it("opens resolve confirmation dialog when 'Mark Resolved' is clicked", async () => {
    renderPanel();
    fireEvent.click(screen.getByRole("button", { name: /mark resolved/i }));
    await waitFor(() =>
      expect(screen.getByText(/mark this conversation as resolved/i)).toBeInTheDocument(),
    );
  });

  it("calls resolve API when confirm button is clicked in dialog", async () => {
    const { onClose } = renderPanel();
    fireEvent.click(screen.getByRole("button", { name: /mark resolved/i }));

    await waitFor(() => screen.getByText(/mark this conversation as resolved/i));

    // Click the "Resolve" confirm button in the AlertDialog
    fireEvent.click(screen.getByRole("button", { name: /^resolve$/i }));

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        expect.stringContaining("/resolve"),
      );
      expect(onClose).toHaveBeenCalled();
    });
  });

  // ── Snippets ───────────────────────────────────────────────────────────────

  it("opens snippets dialog when Snippets button is clicked", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) return Promise.resolve({ data: [] });
      if (url.includes("/snippets")) {
        return Promise.resolve({ data: [makeSnippet()] });
      }
      return Promise.resolve({ data: [makeConvDetails()] });
    });
    renderPanel();

    fireEvent.click(screen.getByRole("button", { name: /snippets/i }));

    await waitFor(() =>
      expect(screen.getByText("Reply Snippets")).toBeInTheDocument(),
    );
    expect(screen.getByText("Greeting")).toBeInTheDocument();
  });

  it("shows 'No snippets available' when snippet list is empty", async () => {
    renderPanel(); // default: no snippets

    fireEvent.click(screen.getByRole("button", { name: /snippets/i }));

    await waitFor(() =>
      expect(screen.getByText(/no snippets available/i)).toBeInTheDocument(),
    );
  });

  it("fills reply textarea with snippet content when snippet is clicked", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) return Promise.resolve({ data: [] });
      if (url.includes("/snippets")) {
        return Promise.resolve({
          data: [makeSnippet({ content: "Hello! How can I help you today?" })],
        });
      }
      return Promise.resolve({ data: [makeConvDetails()] });
    });
    renderPanel();

    fireEvent.click(screen.getByRole("button", { name: /snippets/i }));
    await waitFor(() => screen.getByText("Greeting"));

    fireEvent.click(screen.getByText("Greeting").closest("button")!);

    // Dialog should close and textarea should have the snippet content
    const textarea = screen.getByPlaceholderText(/type your reply/i);
    expect(textarea).toHaveValue("Hello! How can I help you today?");
  });

  // ── Outlet display ─────────────────────────────────────────────────────────

  it("shows outlet name when conversation has outlet", async () => {
    renderPanel(); // default conv has outlet_name: "KLCC"
    await waitFor(() => expect(screen.getByText(/klcc/i)).toBeInTheDocument());
  });

  it("shows 'Unassigned' when conversation has no outlet", async () => {
    mockGet.mockImplementation((url: string) => {
      if (url.includes("/messages")) return Promise.resolve({ data: [] });
      if (url.includes("/snippets")) return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [makeConvDetails({ outlet_id: null, outlet_name: null })] });
    });
    renderPanel();
    await waitFor(() => expect(screen.getByText(/unassigned/i)).toBeInTheDocument());
  });
});
