import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { OptOutSection } from "./OptOutSection";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));

import api from "../../../api/axios-instance";

describe("OptOutSection", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows 'No opt-outs' when list is empty", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    render(<OptOutSection customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByText(/no opt-outs/i)).toBeInTheDocument();
    });
  });

  it("renders opted-out platform names", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: [{ platform: "whatsapp" }, { platform: "messenger" }],
    });
    render(<OptOutSection customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByText("whatsapp")).toBeInTheDocument();
      expect(screen.getByText("messenger")).toBeInTheDocument();
    });
  });

  it("shows 'Clear opt-out' buttons for each entry", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: [{ platform: "whatsapp" }],
    });
    render(<OptOutSection customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /clear opt-out/i })).toBeInTheDocument();
    });
  });

  it("calls delete API when Clear opt-out is clicked", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [{ platform: "whatsapp" }] });
    vi.mocked(api.delete).mockResolvedValue({ data: {} });

    render(<OptOutSection customerId="c1" />);
    await waitFor(() => screen.getByRole("button", { name: /clear opt-out/i }));
    await user.click(screen.getByRole("button", { name: /clear opt-out/i }));

    await waitFor(() => {
      expect(api.delete).toHaveBeenCalledWith(
        "/customers/c1/opt-out?platform=whatsapp",
      );
    });
  });
});
