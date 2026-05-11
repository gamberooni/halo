import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../lib/auth";
import EmailGate from "./EmailGate";
import ConversationThread from "./ConversationThread";
import ChatInput from "./ChatInput";

vi.mock("../../api/axios-instance");
import mockApi from "../../api/axios-instance";

// Mock emoji-mart (heavy dependency)
vi.mock("@emoji-mart/react", () => ({
  default: ({ onEmojiSelect }: { onEmojiSelect: (e: { native: string }) => void }) => (
    <div data-testid="emoji-picker">
      <button onClick={() => onEmojiSelect({ native: "😀" })}>pick-emoji</button>
    </div>
  ),
}));

vi.mock("@emoji-mart/data", () => ({ default: {} }));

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

beforeEach(() => {
  vi.clearAllMocks();
  (mockApi.post as ReturnType<typeof vi.fn>).mockResolvedValue({
    data: { id: "conv123" },
  });
});

afterEach(() => {
  vi.clearAllMocks();
});

// ──────────────────────────────────────────────────────────────────────────────
// EmailGate
// ──────────────────────────────────────────────────────────────────────────────
describe("EmailGate", () => {
  it("renders name and email inputs", () => {
    renderWithProviders(<EmailGate onConversationCreated={vi.fn()} />);
    // Labels exist (no htmlFor, so use getByText)
    expect(screen.getByText(/^name$/i)).toBeInTheDocument();
    expect(screen.getByText(/^email$/i)).toBeInTheDocument();
    // Inputs exist
    const nameInput = document.querySelector("input[type='text'], input:not([type])");
    const emailInput = document.querySelector("input[type='email']");
    expect(nameInput).toBeInTheDocument();
    expect(emailInput).toBeInTheDocument();
  });

  it("renders Start Chat button", () => {
    renderWithProviders(<EmailGate onConversationCreated={vi.fn()} />);
    expect(screen.getByRole("button", { name: /start chat/i })).toBeInTheDocument();
  });

  it("calls api.post /chat/conversations on submit", async () => {
    const user = userEvent.setup();
    const onCreated = vi.fn();
    renderWithProviders(<EmailGate onConversationCreated={onCreated} />);

    const nameInput = document.querySelector("input:not([type='email'])") as HTMLInputElement;
    const emailInput = document.querySelector("input[type='email']") as HTMLInputElement;
    await user.type(nameInput, "Alice");
    await user.type(emailInput, "alice@example.com");
    await user.click(screen.getByRole("button", { name: /start chat/i }));

    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith(
        "/chat/conversations",
        expect.objectContaining({ name: "Alice", email: "alice@example.com" }),
      );
    });
  });

  it("calls onConversationCreated with returned id", async () => {
    const user = userEvent.setup();
    const onCreated = vi.fn();
    renderWithProviders(<EmailGate onConversationCreated={onCreated} />);

    const nameInput = document.querySelector("input:not([type='email'])") as HTMLInputElement;
    const emailInput = document.querySelector("input[type='email']") as HTMLInputElement;
    await user.type(nameInput, "Alice");
    await user.type(emailInput, "alice@example.com");
    await user.click(screen.getByRole("button", { name: /start chat/i }));

    await waitFor(() => {
      expect(onCreated).toHaveBeenCalledWith("conv123");
    });
  });

  it("shows loading state while submitting", async () => {
    let resolve!: (v: unknown) => void;
    (mockApi.post as ReturnType<typeof vi.fn>).mockReturnValue(
      new Promise((r) => { resolve = r; }),
    );
    const user = userEvent.setup();
    renderWithProviders(<EmailGate onConversationCreated={vi.fn()} />);

    const nameInput = document.querySelector("input:not([type='email'])") as HTMLInputElement;
    const emailInput = document.querySelector("input[type='email']") as HTMLInputElement;
    await user.type(nameInput, "Alice");
    await user.type(emailInput, "alice@example.com");
    await user.click(screen.getByRole("button", { name: /start chat/i }));

    // Button text changes to "Starting..."
    expect(screen.getByRole("button", { name: /starting/i })).toBeDisabled();

    // Resolve the pending promise and wait for state to settle
    resolve({ data: { id: "conv123" } });
    await waitFor(() => {
      expect(screen.queryByRole("button", { name: /starting/i })).not.toBeInTheDocument();
    });
  });
});

// ──────────────────────────────────────────────────────────────────────────────
// ConversationThread
// ──────────────────────────────────────────────────────────────────────────────
describe("ConversationThread", () => {
  const messages = [
    { id: "m1", role: "customer", content: "Hello there", created_at: null },
    { id: "m2", role: "assistant", content: "Hi! How can I help?", created_at: null },
    { id: "m3", role: "staff", content: "Let me check for you.", created_at: null },
  ];

  it("renders all message content", () => {
    renderWithProviders(
      <ConversationThread messages={messages} isConnected={true} />,
    );
    expect(screen.getByText("Hello there")).toBeInTheDocument();
    expect(screen.getByText("Hi! How can I help?")).toBeInTheDocument();
    expect(screen.getByText("Let me check for you.")).toBeInTheDocument();
  });

  it("renders empty thread without crashing", () => {
    renderWithProviders(
      <ConversationThread messages={[]} isConnected={true} />,
    );
    expect(document.body).toBeTruthy();
  });

  it("renders disconnected state without crashing", () => {
    renderWithProviders(
      <ConversationThread messages={[]} isConnected={false} />,
    );
    expect(document.body).toBeTruthy();
  });

  it("customer and assistant messages both appear in DOM", () => {
    const { container } = renderWithProviders(
      <ConversationThread messages={messages} isConnected={true} />,
    );
    expect(container.textContent).toContain("Hello there");
    expect(container.textContent).toContain("Hi! How can I help?");
  });

  it("renders single message correctly", () => {
    renderWithProviders(
      <ConversationThread
        messages={[{ id: "m1", role: "customer", content: "Just me", created_at: null }]}
        isConnected={true}
      />,
    );
    expect(screen.getByText("Just me")).toBeInTheDocument();
  });
});

// ──────────────────────────────────────────────────────────────────────────────
// ChatInput
// ──────────────────────────────────────────────────────────────────────────────
describe("ChatInput", () => {
  it("renders textarea with placeholder", () => {
    renderWithProviders(<ChatInput onSend={vi.fn()} />);
    expect(screen.getByPlaceholderText(/type a message/i)).toBeInTheDocument();
  });

  it("renders submit button", () => {
    renderWithProviders(<ChatInput onSend={vi.fn()} />);
    // Submit button has type="submit" and is inside a form
    const submitBtn = document.querySelector("button[type='submit']");
    expect(submitBtn).toBeInTheDocument();
  });

  it("calls onSend with typed text when form submitted", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    renderWithProviders(<ChatInput onSend={onSend} />);

    await user.type(screen.getByPlaceholderText(/type a message/i), "Hello!");
    await user.click(document.querySelector("button[type='submit']") as HTMLElement);

    expect(onSend).toHaveBeenCalledWith("Hello!");
  });

  it("clears input after send", async () => {
    const user = userEvent.setup();
    renderWithProviders(<ChatInput onSend={vi.fn()} />);

    const textarea = screen.getByPlaceholderText(/type a message/i) as HTMLTextAreaElement;
    await user.type(textarea, "Hello!");
    await user.click(document.querySelector("button[type='submit']") as HTMLElement);

    expect(textarea.value).toBe("");
  });

  it("does not call onSend when textarea is empty", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    renderWithProviders(<ChatInput onSend={onSend} />);

    await user.click(document.querySelector("button[type='submit']") as HTMLElement);

    expect(onSend).not.toHaveBeenCalled();
  });

  it("sends on Enter key press", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    renderWithProviders(<ChatInput onSend={onSend} />);

    await user.type(screen.getByPlaceholderText(/type a message/i), "Hello!");
    await user.keyboard("{Enter}");

    expect(onSend).toHaveBeenCalledWith("Hello!");
  });

  it("does not send on Shift+Enter (newline)", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    renderWithProviders(<ChatInput onSend={onSend} />);

    await user.type(screen.getByPlaceholderText(/type a message/i), "Hello!");
    await user.keyboard("{Shift>}{Enter}{/Shift}");

    expect(onSend).not.toHaveBeenCalled();
  });

  it("shows emoji trigger button", () => {
    renderWithProviders(<ChatInput onSend={vi.fn()} />);
    // Emoji button is type="button" with Smile icon
    const buttons = screen.getAllByRole("button");
    // The emoji button is type="button" (not submit)
    const emojiBtn = buttons.find((b) => b.getAttribute("type") === "button");
    expect(emojiBtn).toBeInTheDocument();
  });

  it("opens emoji picker on emoji button click", async () => {
    const user = userEvent.setup();
    renderWithProviders(<ChatInput onSend={vi.fn()} />);

    const buttons = screen.getAllByRole("button");
    const emojiBtn = buttons.find((b) => b.getAttribute("type") === "button")!;
    await user.click(emojiBtn);

    await waitFor(() => {
      expect(screen.getByTestId("emoji-picker")).toBeInTheDocument();
    });
  });

  it("inserts emoji into textarea when emoji selected", async () => {
    const user = userEvent.setup();
    renderWithProviders(<ChatInput onSend={vi.fn()} />);

    const buttons = screen.getAllByRole("button");
    const emojiBtn = buttons.find((b) => b.getAttribute("type") === "button")!;
    await user.click(emojiBtn);
    await waitFor(() => screen.getByTestId("emoji-picker"));

    await user.click(screen.getByText("pick-emoji"));

    const textarea = screen.getByPlaceholderText(/type a message/i) as HTMLTextAreaElement;
    expect(textarea.value).toBe("😀");
  });
});
