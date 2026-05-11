import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { PreferredChannelSection } from "./PreferredChannelSection";
import type { Customer } from "./types";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    patch: vi.fn(),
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

describe("PreferredChannelSection", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows 'Not set' when no preferred channel", () => {
    render(
      <PreferredChannelSection
        customer={makeCustomer()}
        onCustomerUpdate={vi.fn()}
      />,
    );
    expect(screen.getByText(/not set/i)).toBeInTheDocument();
  });

  it("shows channel badge when preferred_channel is set", () => {
    render(
      <PreferredChannelSection
        customer={makeCustomer({ preferred_channel: "whatsapp" })}
        onCustomerUpdate={vi.fn()}
      />,
    );
    expect(screen.getByText("WhatsApp")).toBeInTheDocument();
  });

  it("shows (manual) label when preferred_channel_manual is true", () => {
    render(
      <PreferredChannelSection
        customer={makeCustomer({ preferred_channel: "whatsapp", preferred_channel_manual: true })}
        onCustomerUpdate={vi.fn()}
      />,
    );
    expect(screen.getByText("(manual)")).toBeInTheDocument();
  });

  it("opens dropdown when edit button is clicked", async () => {
    const user = userEvent.setup();
    render(
      <PreferredChannelSection
        customer={makeCustomer()}
        onCustomerUpdate={vi.fn()}
      />,
    );
    await user.click(screen.getByRole("button", { name: /edit preferred channel/i }));
    expect(screen.getByText("WhatsApp")).toBeInTheDocument();
    expect(screen.getByText("Messenger")).toBeInTheDocument();
    expect(screen.getByText("Instagram")).toBeInTheDocument();
  });

  it("calls patch API when a platform is selected", async () => {
    const user = userEvent.setup();
    const updatedCustomer = makeCustomer({ preferred_channel: "whatsapp" });
    vi.mocked(api.patch).mockResolvedValue({ data: updatedCustomer });
    const onCustomerUpdate = vi.fn();

    render(
      <PreferredChannelSection
        customer={makeCustomer()}
        onCustomerUpdate={onCustomerUpdate}
      />,
    );

    await user.click(screen.getByRole("button", { name: /edit preferred channel/i }));
    await user.click(screen.getByText("WhatsApp"));

    await waitFor(() => {
      expect(api.patch).toHaveBeenCalledWith("/customers/c1", {
        preferred_channel: "whatsapp",
      });
      expect(onCustomerUpdate).toHaveBeenCalledWith(updatedCustomer);
    });
  });

  it("calls patch with clear_preferred_channel when Clear is clicked", async () => {
    const user = userEvent.setup();
    const updatedCustomer = makeCustomer();
    vi.mocked(api.patch).mockResolvedValue({ data: updatedCustomer });
    const onCustomerUpdate = vi.fn();

    render(
      <PreferredChannelSection
        customer={makeCustomer({ preferred_channel: "whatsapp" })}
        onCustomerUpdate={onCustomerUpdate}
      />,
    );

    await user.click(screen.getByRole("button", { name: /edit preferred channel/i }));
    await user.click(screen.getByText("Clear"));

    await waitFor(() => {
      expect(api.patch).toHaveBeenCalledWith("/customers/c1", {
        clear_preferred_channel: true,
      });
    });
  });
});
