import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../../lib/auth";
import TemplatesPage from "./TemplatesPage";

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

const META_CONFIGS = [
  {
    id: "mc1",
    event_type: "booking_confirmation",
    template_name: "booking_confirm_v2",
    language_code: "en_US",
    is_active: true,
    updated_by: null,
    updated_at: null,
  },
  {
    id: "mc2",
    event_type: "appointment_reminder",
    template_name: "reminder_24h",
    language_code: "en_US",
    is_active: true,
    updated_by: null,
    updated_at: null,
  },
];

const SNIPPETS = [
  {
    id: "sn1",
    title: "Standard Greeting",
    category: "greeting",
    content: "Hello, {customer_name}! How can we help?",
    locale: "en",
    is_active: true,
    created_by: null,
    created_at: null,
    updated_at: null,
  },
  {
    id: "sn2",
    title: "Booking Confirmed",
    category: "booking",
    content: "Your booking is confirmed.",
    locale: "en",
    is_active: false,
    created_by: null,
    created_at: null,
    updated_at: null,
  },
];

const VARIABLES = [{ name: "customer_name", description: "Customer full name" }];

function setupMocks() {
  (mockApi.get as ReturnType<typeof vi.fn>).mockImplementation((url: string) => {
    if (url.includes("/meta")) return Promise.resolve({ data: META_CONFIGS });
    if (url.includes("/variables")) return Promise.resolve({ data: VARIABLES });
    if (url.includes("/snippets")) return Promise.resolve({ data: SNIPPETS });
    return Promise.resolve({ data: [] });
  });
  (mockApi.put as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
  (mockApi.post as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
  (mockApi.delete as ReturnType<typeof vi.fn>).mockResolvedValue({ data: {} });
}

beforeEach(() => {
  vi.clearAllMocks();
  setupMocks();
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("TemplatesPage", () => {
  describe("rendering", () => {
    it("renders heading", async () => {
      renderWithProviders(<TemplatesPage />);
      await waitFor(() => {
        expect(screen.getByRole("heading", { name: /templates/i })).toBeInTheDocument();
      });
    });

    it("shows Meta/WhatsApp and Reply Snippets tabs", async () => {
      renderWithProviders(<TemplatesPage />);
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /meta \/ whatsapp/i })).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /reply snippets/i })).toBeInTheDocument();
      });
    });
  });

  describe("Meta / WhatsApp tab", () => {
    it("shows event names and template names after load", async () => {
      renderWithProviders(<TemplatesPage />);
      await waitFor(() => {
        expect(screen.getByText("Booking Confirmation")).toBeInTheDocument();
        expect(screen.getByText("booking_confirm_v2")).toBeInTheDocument();
        expect(screen.getByText("Appointment Reminder")).toBeInTheDocument();
        expect(screen.getByText("reminder_24h")).toBeInTheDocument();
      });
    });

    it("shows language codes", async () => {
      renderWithProviders(<TemplatesPage />);
      await waitFor(() => {
        const enUS = screen.getAllByText("en_US");
        expect(enUS.length).toBeGreaterThan(0);
      });
    });

    it("opens edit dialog when template row clicked", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await waitFor(() => screen.getByText("Booking Confirmation"));

      await user.click(screen.getByText("Booking Confirmation"));

      await waitFor(() => {
        expect(screen.getByPlaceholderText(/e\.g\. booking_confirmation/i)).toBeInTheDocument();
      });
    });

    it("pre-fills template name and language code in edit dialog", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await waitFor(() => screen.getByText("Booking Confirmation"));

      await user.click(screen.getByText("Booking Confirmation"));

      await waitFor(() => {
        const input = screen.getByPlaceholderText(/e\.g\. booking_confirmation/i) as HTMLInputElement;
        expect(input.value).toBe("booking_confirm_v2");
      });
    });

    it("submits PUT on save", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await waitFor(() => screen.getByText("Booking Confirmation"));

      await user.click(screen.getByText("Booking Confirmation"));

      await waitFor(() => screen.getByPlaceholderText(/e\.g\. booking_confirmation/i));
      await user.click(screen.getByRole("button", { name: /^save$/i }));

      await waitFor(() => {
        expect(mockApi.put).toHaveBeenCalledWith(
          "/admin/templates/meta/booking_confirmation",
          expect.objectContaining({ template_name: "booking_confirm_v2" }),
        );
      });
    });
  });

  describe("Reply Snippets tab", () => {
    async function switchToSnippets() {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      // Switch to snippets tab
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      return user;
    }

    it("shows snippet titles after switching to snippets tab", async () => {
      await switchToSnippets();
      await waitFor(() => {
        expect(screen.getByText("Standard Greeting")).toBeInTheDocument();
      });
    });

    it("shows category badges", async () => {
      await switchToSnippets();
      await waitFor(() => {
        // Category appears in dropdown AND table — use getAllByText
        const greetings = screen.getAllByText("greeting");
        expect(greetings.length).toBeGreaterThanOrEqual(1);
        const bookings = screen.getAllByText("booking");
        expect(bookings.length).toBeGreaterThanOrEqual(1);
      });
    });

    it("shows Active/inactive status badges", async () => {
      await switchToSnippets();
      await waitFor(() => {
        expect(screen.getByText("active")).toBeInTheDocument();
        expect(screen.getByText("inactive")).toBeInTheDocument();
      });
    });

    it("shows available variables hint", async () => {
      await switchToSnippets();
      await waitFor(() => {
        expect(screen.getByText(/available variables/i)).toBeInTheDocument();
        expect(screen.getByText("{customer_name}")).toBeInTheDocument();
      });
    });

    it("shows New Snippet button", async () => {
      await switchToSnippets();
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /new snippet/i })).toBeInTheDocument();
      });
    });

    it("opens create sheet on New Snippet click", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      await waitFor(() => screen.getByRole("button", { name: /new snippet/i }));

      await user.click(screen.getByRole("button", { name: /new snippet/i }));

      await waitFor(() => {
        expect(screen.getByPlaceholderText(/e\.g\. greeting - standard/i)).toBeInTheDocument();
      });
    });

    it("shows Create button (not Update) for new snippet", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      await waitFor(() => screen.getByRole("button", { name: /new snippet/i }));

      await user.click(screen.getByRole("button", { name: /new snippet/i }));

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /create/i })).toBeInTheDocument();
      });
    });

    it("opens edit dialog with Update button when snippet row clicked", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      await waitFor(() => screen.getByText("Standard Greeting"));

      await user.click(screen.getByText("Standard Greeting"));

      await waitFor(() => {
        expect(screen.getByRole("button", { name: /update/i })).toBeInTheDocument();
      });
    });

    it("shows Deactivate button for active snippet in edit dialog", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      await waitFor(() => screen.getByText("Standard Greeting"));

      await user.click(screen.getByText("Standard Greeting"));
      await waitFor(() => {
        expect(screen.getByRole("button", { name: /deactivate/i })).toBeInTheDocument();
      });
    });

    it("opens deactivate confirm dialog", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      await waitFor(() => screen.getByText("Standard Greeting"));

      await user.click(screen.getByText("Standard Greeting"));
      await waitFor(() => screen.getByRole("button", { name: /deactivate/i }));
      await user.click(screen.getByRole("button", { name: /deactivate/i }));

      await waitFor(() => {
        expect(screen.getByText(/deactivate snippet\?/i)).toBeInTheDocument();
        expect(screen.getAllByText("Standard Greeting").length).toBeGreaterThanOrEqual(1);
      });
    });

    it("calls DELETE on confirm deactivate", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      await waitFor(() => screen.getByText("Standard Greeting"));

      await user.click(screen.getByText("Standard Greeting"));
      await waitFor(() => screen.getByRole("button", { name: /deactivate/i }));
      await user.click(screen.getByRole("button", { name: /deactivate/i }));
      await waitFor(() => screen.getByText(/deactivate snippet\?/i));

      const confirmBtn = screen.getAllByRole("button", { name: /deactivate/i });
      const dialogDeactivateBtn = confirmBtn[confirmBtn.length - 1];
      await user.click(dialogDeactivateBtn);

      await waitFor(() => {
        expect(mockApi.delete).toHaveBeenCalledWith("/admin/templates/snippets/sn1");
      });
    });

    it("submits POST on create snippet", async () => {
      const user = userEvent.setup();
      renderWithProviders(<TemplatesPage />);
      await user.click(screen.getByRole("button", { name: /reply snippets/i }));
      await waitFor(() => screen.getByRole("button", { name: /new snippet/i }));

      await user.click(screen.getByRole("button", { name: /new snippet/i }));
      await waitFor(() => screen.getByPlaceholderText(/e\.g\. greeting - standard/i));

      await user.type(screen.getByPlaceholderText(/e\.g\. greeting - standard/i), "Test Title");
      await user.type(screen.getByPlaceholderText(/e\.g\. greeting, booking, escalation/i), "test");
      await user.type(screen.getByPlaceholderText(/e\.g\. en, ms, zh/i), "en");
      await user.type(screen.getByPlaceholderText(/snippet content/i), "Hello world");

      await user.click(screen.getByRole("button", { name: /create/i }));

      await waitFor(() => {
        expect(mockApi.post).toHaveBeenCalledWith(
          "/admin/templates/snippets",
          expect.objectContaining({ title: "Test Title" }),
        );
      });
    });
  });
});
