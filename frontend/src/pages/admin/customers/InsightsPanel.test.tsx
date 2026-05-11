import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { InsightsPanel } from "./InsightsPanel";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));

import api from "../../../api/axios-instance";

describe("InsightsPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows 'No insights yet' when insights is null", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { insights: null } });
    render(<InsightsPanel customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByText(/no insights yet/i)).toBeInTheDocument();
    });
  });

  it("renders insight values when provided", async () => {
    vi.mocked(api.get).mockResolvedValue({
      data: {
        insights: {
          visit_frequency: "Monthly",
          preferred_services: ["Haircut", "Color"],
        },
      },
    });
    render(<InsightsPanel customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByText("Monthly")).toBeInTheDocument();
      // Array values are joined with comma
      expect(screen.getByText("Haircut, Color")).toBeInTheDocument();
    });
  });

  it("shows 'AI Insights' heading", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { insights: {} } });
    render(<InsightsPanel customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByText("AI Insights")).toBeInTheDocument();
    });
  });

  it("calls refresh API when Refresh button is clicked", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: { insights: null } });
    vi.mocked(api.post).mockResolvedValue({ data: { insights: { visit_frequency: "Weekly" } } });

    render(<InsightsPanel customerId="c1" />);
    await waitFor(() => screen.getByRole("button", { name: /↻ refresh/i }));
    await user.click(screen.getByRole("button", { name: /↻ refresh/i }));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/customers/c1/insights/refresh");
    });
  });

  it("shows Generate now button when insights is null", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: { insights: null } });
    render(<InsightsPanel customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /generate now/i })).toBeInTheDocument();
    });
  });
});
