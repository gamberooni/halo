import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import NewAppointmentForm from "./NewAppointmentForm";

// ── Mock api ──────────────────────────────────────────────────────────────────

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

import api from "../../../api/axios-instance";
const mockApi = api as unknown as {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
};

// ── Helpers ───────────────────────────────────────────────────────────────────

function setup(props: Partial<{ onDone: () => void; outletId: string; customers: { id: string; name: string; email: string; phone: string | null }[] }> = {}) {
  const onDone = props.onDone ?? vi.fn();
  render(
    <NewAppointmentForm
      onDone={onDone}
      outletId={props.outletId}
      customers={props.customers ?? []}
    />,
  );
  return { onDone };
}

// ── Setup ─────────────────────────────────────────────────────────────────────

beforeEach(() => {
  vi.clearAllMocks();
  // Default: empty employees and services
  mockApi.get.mockResolvedValue({ data: [] });
  mockApi.post.mockResolvedValue({ data: {} });
});

// ── Rendering ─────────────────────────────────────────────────────────────────

describe("NewAppointmentForm — rendering", () => {
  it("renders the Book Appointment button", async () => {
    setup();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: /book appointment/i })).toBeInTheDocument(),
    );
  });

  it("renders Customer, Service, Employee, Date, Time, Title fields", async () => {
    setup();
    await waitFor(() => {
      expect(screen.getByText("Customer")).toBeInTheDocument();
      expect(screen.getByText("Service")).toBeInTheDocument();
      expect(screen.getByText("Employee")).toBeInTheDocument();
      expect(screen.getByText("Date")).toBeInTheDocument();
      expect(screen.getByText("Time")).toBeInTheDocument();
      expect(screen.getByText(/title/i)).toBeInTheDocument();
    });
  });

  it("shows 'Add a new customer' link when no customers provided", async () => {
    setup({ customers: [] });
    await waitFor(() =>
      expect(screen.getByText(/add a new customer/i)).toBeInTheDocument(),
    );
  });

  it("does not show 'Add a new customer' link when customers are provided", async () => {
    setup({
      customers: [{ id: "c1", name: "Alice", email: "alice@test.com", phone: null }],
    });
    await waitFor(() =>
      expect(screen.queryByText(/add a new customer/i)).not.toBeInTheDocument(),
    );
  });
});

// ── Customer mode switch ──────────────────────────────────────────────────────

describe("NewAppointmentForm — customer mode", () => {
  it("shows new-customer form after clicking 'Add a new customer'", async () => {
    const user = userEvent.setup();
    setup({ customers: [] });
    await user.click(screen.getByText(/add a new customer/i));
    expect(screen.getByPlaceholderText("Full name")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("email@example.com")).toBeInTheDocument();
  });

  it("can switch back to search mode via '← Search existing customers'", async () => {
    const user = userEvent.setup();
    setup({ customers: [] });
    await user.click(screen.getByText(/add a new customer/i));
    await user.click(screen.getByText(/search existing customers/i));
    expect(screen.queryByPlaceholderText("Full name")).not.toBeInTheDocument();
  });
});

// ── Validation — no customer selected ────────────────────────────────────────

describe("NewAppointmentForm — validation", () => {
  it("shows error when submitting without selecting a customer (search mode)", async () => {
    setup({ customers: [] });
    // Use fireEvent.submit to bypass HTML5 required constraint validation in jsdom
    fireEvent.submit(document.querySelector("form")!);
    expect(
      await screen.findByText(/please select a customer or add a new one/i),
    ).toBeInTheDocument();
  });

  it("shows error when submitting without name+email in new-customer mode", async () => {
    const user = userEvent.setup();
    setup({ customers: [] });
    await user.click(screen.getByText(/add a new customer/i));
    // Submit without filling name/email — use fireEvent to bypass required constraint
    fireEvent.submit(document.querySelector("form")!);
    expect(
      await screen.findByText(/customer name and email are required/i),
    ).toBeInTheDocument();
  });

  // ── Date validation (the codebase-review fix) ─────────────────────────────

  it("shows 'Invalid date or time' when date/time fields produce an invalid Date", async () => {
    const user = userEvent.setup();
    // Pass empty customers so "Add a new customer" link appears
    setup({ customers: [] });

    await user.click(screen.getByText(/add a new customer/i));
    await user.type(screen.getByPlaceholderText("Full name"), "Test User");
    await user.type(screen.getByPlaceholderText("email@example.com"), "test@test.com");

    // Leave date and time blank → `new Date("T")` → NaN → isNaN check fires
    // Use fireEvent.submit to bypass required constraint validation in jsdom
    fireEvent.submit(document.querySelector("form")!);
    expect(await screen.findByText(/invalid date or time/i)).toBeInTheDocument();
  });

  it("does NOT show invalid-date error when date and time are valid", async () => {
    const user = userEvent.setup();
    // Pass empty customers so "Add a new customer" link appears
    setup({ customers: [] });

    await user.click(screen.getByText(/add a new customer/i));
    await user.type(screen.getByPlaceholderText("Full name"), "Test User");
    await user.type(screen.getByPlaceholderText("email@example.com"), "test@test.com");

    // Set valid date and time directly via fireEvent (type="date/time" inputs need
    // fireEvent.change because userEvent can't type into them in jsdom)
    const dateInput = document.querySelector<HTMLInputElement>("input[type='date']")!;
    const timeInput = document.querySelector<HTMLInputElement>("input[type='time']")!;
    fireEvent.change(dateInput, { target: { value: "2026-06-01" } });
    fireEvent.change(timeInput, { target: { value: "10:00" } });

    fireEvent.submit(document.querySelector("form")!);

    // Should NOT see the date error; api.post was called
    await waitFor(() => {
      expect(screen.queryByText(/invalid date or time/i)).not.toBeInTheDocument();
    });
    expect(mockApi.post).toHaveBeenCalledTimes(1);
  });
});

// ── API submission ─────────────────────────────────────────────────────────────

describe("NewAppointmentForm — submission", () => {
  it("calls api.post('/appointments') with correct shape and calls onDone", async () => {
    const user = userEvent.setup();
    // Pass empty customers so "Add a new customer" link appears
    const { onDone } = setup({ customers: [] });

    await user.click(screen.getByText(/add a new customer/i));
    await user.type(screen.getByPlaceholderText("Full name"), "New User");
    await user.type(screen.getByPlaceholderText("email@example.com"), "new@test.com");

    const dateInput = document.querySelector<HTMLInputElement>("input[type='date']")!;
    const timeInput = document.querySelector<HTMLInputElement>("input[type='time']")!;
    fireEvent.change(dateInput, { target: { value: "2026-06-01" } });
    fireEvent.change(timeInput, { target: { value: "10:00" } });

    fireEvent.submit(document.querySelector("form")!);

    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith(
        "/appointments",
        expect.objectContaining({
          customer_name: "New User",
          customer_email: "new@test.com",
          start_time: expect.any(String),
          end_time: expect.any(String),
        }),
      );
    });
    expect(onDone).toHaveBeenCalledTimes(1);
  });

  it("shows API error message on failure", async () => {
    const user = userEvent.setup();
    mockApi.post.mockRejectedValueOnce({
      response: { data: { detail: { message: "Slot already taken" } } },
    });

    // Pass empty customers so "Add a new customer" link appears
    setup({ customers: [] });

    await user.click(screen.getByText(/add a new customer/i));
    await user.type(screen.getByPlaceholderText("Full name"), "Test User");
    await user.type(screen.getByPlaceholderText("email@example.com"), "test@test.com");

    const dateInput = document.querySelector<HTMLInputElement>("input[type='date']")!;
    const timeInput = document.querySelector<HTMLInputElement>("input[type='time']")!;
    fireEvent.change(dateInput, { target: { value: "2026-06-01" } });
    fireEvent.change(timeInput, { target: { value: "10:00" } });

    fireEvent.submit(document.querySelector("form")!);
    expect(await screen.findByText("Slot already taken")).toBeInTheDocument();
  });

  it("falls back to 'Booking failed' when API error has no detail message", async () => {
    const user = userEvent.setup();
    mockApi.post.mockRejectedValueOnce({ response: { data: {} } });

    // Pass empty customers so "Add a new customer" link appears
    setup({ customers: [] });

    await user.click(screen.getByText(/add a new customer/i));
    await user.type(screen.getByPlaceholderText("Full name"), "Test User");
    await user.type(screen.getByPlaceholderText("email@example.com"), "test@test.com");

    const dateInput = document.querySelector<HTMLInputElement>("input[type='date']")!;
    const timeInput = document.querySelector<HTMLInputElement>("input[type='time']")!;
    fireEvent.change(dateInput, { target: { value: "2026-06-01" } });
    fireEvent.change(timeInput, { target: { value: "10:00" } });

    fireEvent.submit(document.querySelector("form")!);
    expect(await screen.findByText("Booking failed")).toBeInTheDocument();
  });
});

// ── Duplicate email warning ───────────────────────────────────────────────────

describe("NewAppointmentForm — duplicate email warning", () => {
  it("shows duplicate warning when email already exists", async () => {
    const user = userEvent.setup();
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/customers") {
        return Promise.resolve({
          data: [{ id: "existing", name: "Existing User", email: "dup@test.com", phone: "555-0001" }],
        });
      }
      return Promise.resolve({ data: [] });
    });

    setup({ customers: [] });
    await user.click(screen.getByText(/add a new customer/i));

    const emailInput = screen.getByPlaceholderText("email@example.com");
    await user.type(emailInput, "dup@test.com");
    await user.tab(); // trigger blur → handleEmailBlur

    expect(await screen.findByText(/a customer with this email already exists/i)).toBeInTheDocument();
    expect(screen.getByText("Existing User")).toBeInTheDocument();
  });

  it("shows 'Use existing customer' button in duplicate warning", async () => {
    const user = userEvent.setup();
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/customers") {
        return Promise.resolve({
          data: [{ id: "existing", name: "Existing User", email: "dup@test.com", phone: null }],
        });
      }
      return Promise.resolve({ data: [] });
    });

    setup({ customers: [] });
    await user.click(screen.getByText(/add a new customer/i));
    const emailInput = screen.getByPlaceholderText("email@example.com");
    await user.type(emailInput, "dup@test.com");
    await user.tab();

    expect(
      await screen.findByRole("button", { name: /use existing customer/i }),
    ).toBeInTheDocument();
  });

  it("clears duplicate warning and switches to search mode after 'Use existing customer'", async () => {
    const user = userEvent.setup();
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/customers") {
        return Promise.resolve({
          data: [{ id: "existing", name: "Existing User", email: "dup@test.com", phone: null }],
        });
      }
      return Promise.resolve({ data: [] });
    });

    setup({ customers: [] });
    await user.click(screen.getByText(/add a new customer/i));
    const emailInput = screen.getByPlaceholderText("email@example.com");
    await user.type(emailInput, "dup@test.com");
    await user.tab();

    const useBtn = await screen.findByRole("button", { name: /use existing customer/i });
    await user.click(useBtn);

    expect(screen.queryByText(/a customer with this email already exists/i)).not.toBeInTheDocument();
    // Switched back to search mode
    expect(screen.queryByPlaceholderText("Full name")).not.toBeInTheDocument();
  });
});
