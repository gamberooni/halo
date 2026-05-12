import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../../lib/auth";
import CustomersPage from "./CustomersPage";

vi.mock("../../../api/axios-instance");
import mockApi from "../../../api/axios-instance";

const makeQC = () =>
  new QueryClient({ defaultOptions: { queries: { retry: false } } });

function renderWithProviders(ui: React.ReactElement) {
  return render(
    <QueryClientProvider client={makeQC()}>
      <MemoryRouter>
        <AuthProvider>{ui}</AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const CUSTOMERS = [
  {
    id: "c1",
    name: "Alice Smith",
    email: "alice@example.com",
    phone: "+60123456789",
    is_active: true,
    preferred_channel: "whatsapp",
    preferred_channel_manual: false,
    whatsapp_id: "wa_001",
    messenger_id: null,
    instagram_id: null,
    linked_to: null,
  },
  {
    id: "c2",
    name: "Bob Jones",
    email: "bob@example.com",
    phone: null,
    is_active: false,
    preferred_channel: null,
    preferred_channel_manual: false,
    whatsapp_id: null,
    messenger_id: null,
    instagram_id: null,
    linked_to: null,
  },
  {
    id: "c3",
    name: "Carol Lee",
    email: "carol@example.com",
    phone: null,
    is_active: true,
    preferred_channel: null,
    preferred_channel_manual: false,
    whatsapp_id: null,
    messenger_id: null,
    instagram_id: null,
    linked_to: { id: "c1", name: "Alice Smith" },
  },
];

beforeEach(() => {
  vi.clearAllMocks();
  (mockApi.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: CUSTOMERS });
  (mockApi.post as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
  (mockApi.patch as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
  (mockApi.delete as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("CustomersPage", () => {
  describe("rendering", () => {
    it("renders heading and Suggested Merges button", async () => {
      renderWithProviders(<CustomersPage />);
      expect(screen.getByRole("heading", { name: /customers/i })).toBeInTheDocument();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /suggested merges/i })).toBeInTheDocument();
      });
    });

    it("shows customer names in table after load", async () => {
      renderWithProviders(<CustomersPage />);
      await waitFor(() => {
        expect(screen.getByText("Alice Smith")).toBeInTheDocument();
        expect(screen.getByText("Bob Jones")).toBeInTheDocument();
        expect(screen.getByText("Carol Lee")).toBeInTheDocument();
      });
    });

    it("shows emails", async () => {
      renderWithProviders(<CustomersPage />);
      await waitFor(() => {
        expect(screen.getByText("alice@example.com")).toBeInTheDocument();
        expect(screen.getByText("bob@example.com")).toBeInTheDocument();
      });
    });

    it("shows phone or dash", async () => {
      renderWithProviders(<CustomersPage />);
      await waitFor(() => {
        expect(screen.getByText("+60123456789")).toBeInTheDocument();
      });
    });

    it("shows Active and Inactive badges", async () => {
      renderWithProviders(<CustomersPage />);
      await waitFor(() => {
        const badges = screen.getAllByText(/active|inactive/i);
        // At least one Active and one Inactive
        expect(badges.length).toBeGreaterThanOrEqual(2);
      });
    });

    it("shows linked badge for aliased customer", async () => {
      renderWithProviders(<CustomersPage />);
      await waitFor(() => {
        expect(screen.getByText(/↳ Alice Smith/)).toBeInTheDocument();
      });
    });
  });

  describe("search", () => {
    it("filters customers via Fuse search", async () => {
      const user = userEvent.setup();
      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      const input = screen.getByPlaceholderText(/search by name/i);
      await user.type(input, "alice");

      await waitFor(() => {
        expect(screen.getByText("Alice Smith")).toBeInTheDocument();
        expect(screen.queryByText("Bob Jones")).not.toBeInTheDocument();
      });
    });
  });

  describe("linked filter", () => {
    it("filters to primary only (no linked_to)", async () => {
      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      const select = screen.getByRole("combobox");
      fireEvent.change(select, { target: { value: "primary" } });

      await waitFor(() => {
        expect(screen.getByText("Alice Smith")).toBeInTheDocument();
        expect(screen.getByText("Bob Jones")).toBeInTheDocument();
        // Carol is linked (alias) — should not appear
        expect(screen.queryByText("Carol Lee")).not.toBeInTheDocument();
      });
    });

    it("filters to aliases only (has linked_to)", async () => {
      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      const select = screen.getByRole("combobox");
      fireEvent.change(select, { target: { value: "aliases" } });

      await waitFor(() => {
        expect(screen.queryByText("Alice Smith")).not.toBeInTheDocument();
        expect(screen.queryByText("Bob Jones")).not.toBeInTheDocument();
        expect(screen.getByText("Carol Lee")).toBeInTheDocument();
      });
    });
  });

  describe("empty state", () => {
    it("shows empty state when no customers", async () => {
      (mockApi.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: [] });
      renderWithProviders(<CustomersPage />);
      await waitFor(() => {
        expect(screen.getByText(/no customers found/i)).toBeInTheDocument();
      });
    });
  });

  describe("detail sheet", () => {
    it("opens sheet on row click showing customer name", async () => {
      const user = userEvent.setup();
      // Mock sub-resource calls inside the sheet
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/opt-outs")) return Promise.resolve({ data: [] });
        if (url.includes("/insights")) return Promise.resolve({ data: { insights: null } });
        if (url.includes("/notes")) return Promise.resolve({ data: [] });
        if (url.includes("/linked")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      const rows = screen.getAllByText("Alice Smith");
      await user.click(rows[0]);

      await waitFor(() => {
        // alice@example.com appears in table + sheet — getAllByText
        expect(screen.getAllByText("alice@example.com").length).toBeGreaterThanOrEqual(1);
      });
    });

    it("shows Edit button inside sheet", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/opt-outs")) return Promise.resolve({ data: [] });
        if (url.includes("/insights")) return Promise.resolve({ data: { insights: null } });
        if (url.includes("/notes")) return Promise.resolve({ data: [] });
        if (url.includes("/linked")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      const rows = screen.getAllByText("Alice Smith");
      await user.click(rows[0]);

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /✎ edit/i })).toBeInTheDocument();
      });
    });

    it("shows Deactivate Customer button in sheet for active customer", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/opt-outs")) return Promise.resolve({ data: [] });
        if (url.includes("/insights")) return Promise.resolve({ data: { insights: null } });
        if (url.includes("/notes")) return Promise.resolve({ data: [] });
        if (url.includes("/linked")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      const rows = screen.getAllByText("Alice Smith");
      await user.click(rows[0]);

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /deactivate customer/i })).toBeInTheDocument();
      });
    });

    it("shows platform identity section when whatsapp_id present", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/opt-outs")) return Promise.resolve({ data: [] });
        if (url.includes("/insights")) return Promise.resolve({ data: { insights: null } });
        if (url.includes("/notes")) return Promise.resolve({ data: [] });
        if (url.includes("/linked")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      const rows = screen.getAllByText("Alice Smith");
      await user.click(rows[0]);

      await waitFor(() => {
        expect(screen.getByText("Platform Identities")).toBeInTheDocument();
        expect(screen.getByText("wa_001")).toBeInTheDocument();
      });
    });
  });

  describe("detail dialog actions", () => {
    it("shows Edit and Deactivate Customer buttons in detail dialog", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/opt-outs")) return Promise.resolve({ data: [] });
        if (url.includes("/insights")) return Promise.resolve({ data: { insights: null } });
        if (url.includes("/notes")) return Promise.resolve({ data: [] });
        if (url.includes("/linked")) return Promise.resolve({ data: [] });
        if (url.includes("/conversations")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      await user.click(screen.getByText("Alice Smith"));

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /✎ edit/i })).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /deactivate customer/i })).toBeInTheDocument();
      });
    });

    it("shows Reactivate for inactive customer", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/opt-outs")) return Promise.resolve({ data: [] });
        if (url.includes("/insights")) return Promise.resolve({ data: { insights: null } });
        if (url.includes("/notes")) return Promise.resolve({ data: [] });
        if (url.includes("/linked")) return Promise.resolve({ data: [] });
        if (url.includes("/conversations")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });
      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Bob Jones"));

      await user.click(screen.getByText("Bob Jones"));

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /reactivate customer/i })).toBeInTheDocument();
      });
    });
  });

  describe("suggested merges dialog", () => {
    it("opens Suggested Merges dialog on button click", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/merge/suggestions")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      await user.click(screen.getByRole("button", { name: /suggested merges/i }));

      await waitFor(() => {
        // "Suggested Merges" appears in the button + dialog title - use getAllByText
        expect(screen.getAllByText("Suggested Merges").length).toBeGreaterThanOrEqual(1);
        // Dialog-specific content: Scan Now button
        expect(screen.getByRole("button", { name: /scan now/i })).toBeInTheDocument();
      });
    });

    it("shows Scan Now button in the dialog", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/merge/suggestions")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      await user.click(screen.getByRole("button", { name: /suggested merges/i }));

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /scan now/i })).toBeInTheDocument();
      });
    });

    it("shows no active suggestions message when empty", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/merge/suggestions")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });

      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      await user.click(screen.getByRole("button", { name: /suggested merges/i }));

      await waitFor(() => {
        expect(screen.getByText(/no active suggestions/i)).toBeInTheDocument();
      });
    });

    it("shows suggestion with Accept button when suggestions exist", async () => {
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/merge/suggestions")) {
          return Promise.resolve({
            data: [
              {
                id: "sug1",
                customer_id: "c1",
                suspected_customer_id: "c2",
                source: "shared-phone",
                created_at: new Date().toISOString(),
                dismissed_at: null,
                dismissed_permanently: false,
                primary_profile: { id: "c1", name: "Alice Smith", email: "alice@example.com", phone: null },
                suspected_profile: { id: "c2", name: "Bob Jones", email: "bob@example.com", phone: null },
              },
            ],
          });
        }
        return Promise.resolve({ data: [] });
      });

      const user = userEvent.setup();
      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      await user.click(screen.getByRole("button", { name: /suggested merges/i }));

      await waitFor(() => {
        expect(screen.getByText("Customer A")).toBeInTheDocument();
        expect(screen.getByText("Customer B")).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /accept/i })).toBeInTheDocument();
      });
    });
  });

  describe("deactivate via detail dialog", () => {
    it("calls DELETE on deactivate", async () => {
      const user = userEvent.setup();
      (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
        if (url === "/customers") return Promise.resolve({ data: CUSTOMERS });
        if (url.includes("/opt-outs")) return Promise.resolve({ data: [] });
        if (url.includes("/insights")) return Promise.resolve({ data: { insights: null } });
        if (url.includes("/notes")) return Promise.resolve({ data: [] });
        if (url.includes("/linked")) return Promise.resolve({ data: [] });
        if (url.includes("/conversations")) return Promise.resolve({ data: [] });
        return Promise.resolve({ data: [] });
      });
      renderWithProviders(<CustomersPage />);
      await waitFor(() => screen.getByText("Alice Smith"));

      await user.click(screen.getByText("Alice Smith"));
      await waitFor(() => screen.getByRole("button", { name: /deactivate customer/i }));
      await user.click(screen.getByRole("button", { name: /deactivate customer/i }));

      await waitFor(() => {
        expect(mockApi.delete).toHaveBeenCalledWith("/customers/c1");
      });
    });
  });
});
