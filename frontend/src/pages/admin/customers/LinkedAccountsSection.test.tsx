import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { LinkedAccountsSection } from "./LinkedAccountsSection";
import type { Customer } from "./types";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));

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

describe("LinkedAccountsSection", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows 'No linked accounts' when list is empty", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    render(
      <LinkedAccountsSection
        customer={makeCustomer()}
        refreshKey={0}
        onRefresh={vi.fn()}
      />,
    );
    await waitFor(() => {
      expect(screen.getByText(/no linked accounts/i)).toBeInTheDocument();
    });
  });

  it("displays linked customer names", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: [
        makeCustomer({ id: "c2", name: "Bob", email: "bob@example.com" }),
      ],
    });
    render(
      <LinkedAccountsSection
        customer={makeCustomer()}
        refreshKey={0}
        onRefresh={vi.fn()}
      />,
    );
    await waitFor(() => {
      expect(screen.getByText("Bob")).toBeInTheDocument();
      expect(screen.getByText("bob@example.com")).toBeInTheDocument();
    });
  });

  it("calls delete API when Unlink is confirmed", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({
      data: [makeCustomer({ id: "c2", name: "Bob", email: "bob@example.com" })],
    });
    vi.mocked(api.delete).mockResolvedValue({ data: {} });
    const onRefresh = vi.fn();

    render(
      <LinkedAccountsSection
        customer={makeCustomer()}
        refreshKey={0}
        onRefresh={onRefresh}
      />,
    );

    // Wait for list to load and click Unlink icon
    await waitFor(() => screen.getByTitle("Unlink"));
    await user.click(screen.getByTitle("Unlink"));

    // Confirm in alert dialog
    await waitFor(() => screen.getByRole("button", { name: /^unlink$/i }));
    await user.click(screen.getByRole("button", { name: /^unlink$/i }));

    await waitFor(() => {
      expect(api.delete).toHaveBeenCalledWith("/customers/merge/c2");
      expect(onRefresh).toHaveBeenCalled();
    });
  });

  it("reloads when refreshKey changes", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    const { rerender } = render(
      <LinkedAccountsSection
        customer={makeCustomer()}
        refreshKey={0}
        onRefresh={vi.fn()}
      />,
    );
    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(1));

    rerender(
      <LinkedAccountsSection
        customer={makeCustomer()}
        refreshKey={1}
        onRefresh={vi.fn()}
      />,
    );
    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(2));
  });
});
