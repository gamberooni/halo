import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { MergeDialog } from "./MergeDialog";
import type { Customer } from "./types";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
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

describe("MergeDialog", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders search input on first step", () => {
    render(
      <MergeDialog
        customer={makeCustomer()}
        onRefresh={vi.fn()}
        onClose={vi.fn()}
      />,
    );
    expect(
      screen.getByPlaceholderText(/search by name, email, or phone/i),
    ).toBeInTheDocument();
  });

  it("shows search results after typing 2+ chars", async () => {
    const user = userEvent.setup();
    const result = makeCustomer({ id: "c2", name: "Bob", email: "bob@example.com" });
    vi.mocked(api.get).mockResolvedValue({ data: [result] });

    render(
      <MergeDialog
        customer={makeCustomer()}
        onRefresh={vi.fn()}
        onClose={vi.fn()}
      />,
    );

    await user.type(screen.getByPlaceholderText(/search by name/i), "Bo");
    await waitFor(() => {
      expect(screen.getByText("Bob")).toBeInTheDocument();
    });
  });

  it("shows merge preview when a result is selected", async () => {
    const user = userEvent.setup();
    const result = makeCustomer({ id: "c2", name: "Bob", email: "bob@example.com" });
    vi.mocked(api.get).mockResolvedValue({ data: [result] });
    vi.mocked(api.post).mockResolvedValue({
      data: {
        primary: { id: "c1", name: "Alice", email: "alice@example.com", phone: null },
        linked: { id: "c2", name: "Bob", email: "bob@example.com", phone: null },
        appointments: 3,
        conversations: 1,
        notes: 2,
        blasts: 0,
      },
    });

    render(
      <MergeDialog
        customer={makeCustomer()}
        onRefresh={vi.fn()}
        onClose={vi.fn()}
      />,
    );

    await user.type(screen.getByPlaceholderText(/search by name/i), "Bo");
    await waitFor(() => screen.getByText("Bob"));
    await user.click(screen.getByText("Select →"));
    await waitFor(() => {
      expect(screen.getByText("Merge Preview")).toBeInTheDocument();
    });
    expect(screen.getByText("Appointments: 3")).toBeInTheDocument();
  });

  it("calls onClose when close button is clicked", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(
      <MergeDialog
        customer={makeCustomer()}
        onRefresh={vi.fn()}
        onClose={onClose}
      />,
    );
    const closeBtn = screen.getByRole("button", { name: /close/i });
    await user.click(closeBtn);
    expect(onClose).toHaveBeenCalled();
  });

  it("calls onRefresh and onClose after successful execute", async () => {
    const user = userEvent.setup();
    const onRefresh = vi.fn();
    const onClose = vi.fn();
    const result = makeCustomer({ id: "c2", name: "Bob", email: "bob@example.com" });
    vi.mocked(api.get).mockResolvedValue({ data: [result] });
    vi.mocked(api.post)
      .mockResolvedValueOnce({
        data: {
          primary: { id: "c1", name: "Alice", email: "alice@example.com", phone: null },
          linked: { id: "c2", name: "Bob", email: "bob@example.com", phone: null },
          appointments: 0,
          conversations: 0,
          notes: 0,
          blasts: 0,
        },
      })
      .mockResolvedValueOnce({ data: {} });

    render(
      <MergeDialog
        customer={makeCustomer()}
        onRefresh={onRefresh}
        onClose={onClose}
      />,
    );

    await user.type(screen.getByPlaceholderText(/search by name/i), "Bo");
    await waitFor(() => screen.getByText("Bob"));
    await user.click(screen.getByText("Select →"));
    await waitFor(() => screen.getByText("Confirm Link"));
    await user.click(screen.getByRole("button", { name: /confirm link/i }));
    await waitFor(() => {
      expect(onRefresh).toHaveBeenCalled();
      expect(onClose).toHaveBeenCalled();
    });
  });
});
