import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import AgendaPanel from "./AgendaPanel";

// ── Helpers ───────────────────────────────────────────────────────────────────

function makeAppt(overrides: Partial<{
  id: string;
  title: string;
  start_time: string;
  end_time: string;
  status: string;
  customer_name: string | null;
  employee_name: string | null;
  service_name: string | null;
}> = {}) {
  return {
    id: "a1",
    title: "Appointment",
    start_time: "2026-05-11T10:00:00.000Z",
    end_time: "2026-05-11T11:00:00.000Z",
    status: "confirmed",
    customer_name: "Alice",
    customer_email: null,
    customer_phone: null,
    employee_id: null,
    customer_id: null,
    service_id: null,
    employee_name: null,
    service_name: null,
    ...overrides,
  };
}

// ── Empty state ───────────────────────────────────────────────────────────────

describe("AgendaPanel — empty state", () => {
  it("shows 'No appointments' when list is empty", () => {
    render(<AgendaPanel appointments={[]} onSelect={vi.fn()} />);
    expect(screen.getByText("No appointments")).toBeInTheDocument();
  });

  it("shows 'Agenda' heading", () => {
    render(<AgendaPanel appointments={[]} onSelect={vi.fn()} />);
    expect(screen.getByText("Agenda")).toBeInTheDocument();
  });
});

// ── Rendering ─────────────────────────────────────────────────────────────────

describe("AgendaPanel — rendering", () => {
  it("renders customer name", () => {
    render(<AgendaPanel appointments={[makeAppt({ customer_name: "Bob" })]} onSelect={vi.fn()} />);
    expect(screen.getByText("Bob")).toBeInTheDocument();
  });

  it("falls back to '(no customer)' when customer_name is null", () => {
    render(<AgendaPanel appointments={[makeAppt({ customer_name: null })]} onSelect={vi.fn()} />);
    expect(screen.getByText("(no customer)")).toBeInTheDocument();
  });

  it("renders service name when present", () => {
    render(
      <AgendaPanel
        appointments={[makeAppt({ service_name: "Deep Tissue" })]}
        onSelect={vi.fn()}
      />
    );
    expect(screen.getByText("Deep Tissue")).toBeInTheDocument();
  });

  it("renders employee name prefixed with 'with' when present", () => {
    render(
      <AgendaPanel
        appointments={[makeAppt({ employee_name: "Maya" })]}
        onSelect={vi.fn()}
      />
    );
    expect(screen.getByText("with Maya")).toBeInTheDocument();
  });

  it("does not render service/employee section when both are null", () => {
    render(
      <AgendaPanel
        appointments={[makeAppt({ service_name: null, employee_name: null })]}
        onSelect={vi.fn()}
      />
    );
    expect(screen.queryByText(/with /)).not.toBeInTheDocument();
  });
});

// ── Status badge ──────────────────────────────────────────────────────────────

describe("AgendaPanel — status badge", () => {
  it("shows 'OK' badge for confirmed appointment", () => {
    render(<AgendaPanel appointments={[makeAppt({ status: "confirmed" })]} onSelect={vi.fn()} />);
    expect(screen.getByText("OK")).toBeInTheDocument();
  });

  it("shows 'CXL' badge for cancelled appointment", () => {
    render(<AgendaPanel appointments={[makeAppt({ status: "cancelled" })]} onSelect={vi.fn()} />);
    expect(screen.getByText("CXL")).toBeInTheDocument();
  });

  it("shows 'Pending' badge for pending_confirmation appointment", () => {
    render(
      <AgendaPanel
        appointments={[makeAppt({ status: "pending_confirmation" })]}
        onSelect={vi.fn()}
      />
    );
    expect(screen.getByText("Pending")).toBeInTheDocument();
  });
});

// ── Sort order ────────────────────────────────────────────────────────────────

describe("AgendaPanel — sort order", () => {
  it("renders appointments sorted by start_time ascending", () => {
    const appts = [
      makeAppt({ id: "late", customer_name: "Charlie", start_time: "2026-05-11T14:00:00.000Z", end_time: "2026-05-11T15:00:00.000Z" }),
      makeAppt({ id: "early", customer_name: "Alice", start_time: "2026-05-11T09:00:00.000Z", end_time: "2026-05-11T10:00:00.000Z" }),
      makeAppt({ id: "mid", customer_name: "Bob", start_time: "2026-05-11T11:00:00.000Z", end_time: "2026-05-11T12:00:00.000Z" }),
    ];
    render(<AgendaPanel appointments={appts} onSelect={vi.fn()} />);
    const buttons = screen.getAllByRole("button");
    const names = buttons.map((b) => b.textContent?.match(/^(Alice|Bob|Charlie)/)?.[0]);
    expect(names.filter(Boolean)).toEqual(["Alice", "Bob", "Charlie"]);
  });

  it("does not mutate the original array", () => {
    const appts = [
      makeAppt({ id: "b", customer_name: "Bob", start_time: "2026-05-11T12:00:00.000Z", end_time: "2026-05-11T13:00:00.000Z" }),
      makeAppt({ id: "a", customer_name: "Alice", start_time: "2026-05-11T09:00:00.000Z", end_time: "2026-05-11T10:00:00.000Z" }),
    ];
    const originalOrder = appts.map((a) => a.id);
    render(<AgendaPanel appointments={appts} onSelect={vi.fn()} />);
    expect(appts.map((a) => a.id)).toEqual(originalOrder);
  });
});

// ── onSelect callback ─────────────────────────────────────────────────────────

describe("AgendaPanel — onSelect", () => {
  it("calls onSelect with the correct appointment when clicked", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const appt = makeAppt({ id: "x1", customer_name: "Dana" });
    render(<AgendaPanel appointments={[appt]} onSelect={onSelect} />);
    await user.click(screen.getByRole("button"));
    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ id: "x1" }));
  });

  it("calls onSelect with the correct item when multiple appointments exist", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const appts = [
      makeAppt({ id: "first", customer_name: "Alice", start_time: "2026-05-11T09:00:00.000Z", end_time: "2026-05-11T10:00:00.000Z" }),
      makeAppt({ id: "second", customer_name: "Bob", start_time: "2026-05-11T10:00:00.000Z", end_time: "2026-05-11T11:00:00.000Z" }),
    ];
    render(<AgendaPanel appointments={appts} onSelect={onSelect} />);
    const buttons = screen.getAllByRole("button");
    await user.click(buttons[1]); // second in sorted order = Bob
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ id: "second" }));
  });
});
