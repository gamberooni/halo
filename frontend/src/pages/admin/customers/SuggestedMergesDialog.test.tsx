import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { SuggestedMergesDialog } from "./SuggestedMergesDialog";
import type { MergeSuggestion } from "./types";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));

import api from "../../../api/axios-instance";

const makeSuggestion = (overrides?: Partial<MergeSuggestion>): MergeSuggestion => ({
  id: "s1",
  customer_id: "c1",
  suspected_customer_id: "c2",
  source: "phone-match",
  created_at: "2026-01-01T10:00:00Z",
  dismissed_at: null,
  dismissed_permanently: false,
  primary_profile: { id: "c1", name: "Alice", email: "alice@example.com", phone: null },
  suspected_profile: { id: "c2", name: "Alice B", email: "alice.b@example.com", phone: null },
  ...overrides,
});

describe("SuggestedMergesDialog", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows empty state when no suggestions", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    render(<SuggestedMergesDialog onClose={vi.fn()} onRefresh={vi.fn()} />);
    await waitFor(() => {
      expect(screen.getByText(/no active suggestions/i)).toBeInTheDocument();
    });
  });

  it("displays suggestion customer names when loaded", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [makeSuggestion()] });
    render(<SuggestedMergesDialog onClose={vi.fn()} onRefresh={vi.fn()} />);
    await waitFor(() => {
      expect(screen.getByText("Alice")).toBeInTheDocument();
      expect(screen.getByText("Alice B")).toBeInTheDocument();
    });
  });

  it("calls scan API and shows result when Scan Now clicked", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    vi.mocked(api.post).mockResolvedValue({ data: { added: 2 } });

    render(<SuggestedMergesDialog onClose={vi.fn()} onRefresh={vi.fn()} />);
    await waitFor(() => screen.getByRole("button", { name: /scan now/i }));
    await user.click(screen.getByRole("button", { name: /scan now/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/customers/merge/scan");
      expect(screen.getByText(/2 new suggestions added/i)).toBeInTheDocument();
    });
  });

  it("calls execute API when Accept is clicked", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [makeSuggestion()] });
    vi.mocked(api.post).mockResolvedValue({ data: {} });
    const onRefresh = vi.fn();

    render(<SuggestedMergesDialog onClose={vi.fn()} onRefresh={onRefresh} />);
    await waitFor(() => screen.getByRole("button", { name: /accept/i }));
    await user.click(screen.getByRole("button", { name: /accept/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/customers/merge/execute", {
        primary_id: "c1",
        linked_id: "c2",
      });
      expect(onRefresh).toHaveBeenCalled();
    });
  });

  it("calls onClose when dialog is closed", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    const onClose = vi.fn();
    render(<SuggestedMergesDialog onClose={onClose} onRefresh={vi.fn()} />);
    await waitFor(() => screen.getByRole("button", { name: /close/i }));
    await user.click(screen.getByRole("button", { name: /close/i }));
    expect(onClose).toHaveBeenCalled();
  });
});
