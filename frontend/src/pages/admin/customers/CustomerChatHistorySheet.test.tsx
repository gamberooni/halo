import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { CustomerChatHistorySheet } from "./CustomerChatHistorySheet";
import type { Customer, Conversation } from "./types";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
  },
}));

import api from "../../../api/axios-instance";

const makeCustomer = (overrides?: Partial<Customer>): Customer => ({
  id: "c1",
  name: "Alice",
  email: "alice@example.com",
  phone: null,
  is_active: true,
  preferred_channel: null,
  preferred_channel_manual: false,
  whatsapp_id: null,
  messenger_id: null,
  instagram_id: null,
  linked_to: null,
  ...overrides,
});

const makeConversation = (overrides?: Partial<Conversation>): Conversation => ({
  id: "cv1",
  customer_id: "c1",
  customer_name: "Alice",
  platform: "whatsapp",
  status: "resolved",
  updated_at: "2026-01-01T10:00:00Z",
  ...overrides,
});

describe("CustomerChatHistorySheet", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows 'No chat history' when conversations is empty", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    render(<CustomerChatHistorySheet customer={makeCustomer()} onClose={vi.fn()} />);
    await waitFor(() => {
      expect(screen.getByText(/no chat history for this customer/i)).toBeInTheDocument();
    });
  });

  it("renders the sheet title with customer name", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    render(<CustomerChatHistorySheet customer={makeCustomer()} onClose={vi.fn()} />);
    // Wait for the async api.get to settle so no state update fires outside act()
    await waitFor(() => {
      expect(screen.getByText(/chat history.*alice/i)).toBeInTheDocument();
    });
  });

  it("shows conversation list when data is loaded", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [makeConversation()] });
    render(<CustomerChatHistorySheet customer={makeCustomer()} onClose={vi.fn()} />);
    await waitFor(() => {
      // The conversation date is rendered
      expect(
        screen.getByText(new Date("2026-01-01T10:00:00Z").toLocaleString()),
      ).toBeInTheDocument();
    });
  });

  it("shows platform tabs when multiple platforms exist", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: [
        makeConversation({ id: "cv1", platform: "whatsapp" }),
        makeConversation({ id: "cv2", platform: "messenger" }),
      ],
    });
    render(<CustomerChatHistorySheet customer={makeCustomer()} onClose={vi.fn()} />);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /whatsapp/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /messenger/i })).toBeInTheDocument();
    });
  });

  it("loads messages when a conversation row is clicked", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get)
      .mockResolvedValueOnce({ data: [makeConversation()] })
      .mockResolvedValueOnce({
        data: [
          {
            id: "m1",
            role: "customer",
            content: "Hello",
            created_at: "2026-01-01T10:01:00Z",
          },
        ],
      });

    render(<CustomerChatHistorySheet customer={makeCustomer()} onClose={vi.fn()} />);
    await waitFor(() =>
      screen.getByText(new Date("2026-01-01T10:00:00Z").toLocaleString()),
    );

    // Click the conversation row to expand
    await user.click(screen.getByText("▼"));
    await waitFor(() => {
      expect(screen.getByText("Hello")).toBeInTheDocument();
    });
  });

  it("calls onClose when the sheet is closed", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    const onClose = vi.fn();
    render(<CustomerChatHistorySheet customer={makeCustomer()} onClose={onClose} />);
    const closeBtn = screen.getByRole("button", { name: /close/i });
    await user.click(closeBtn);
    expect(onClose).toHaveBeenCalled();
  });
});
