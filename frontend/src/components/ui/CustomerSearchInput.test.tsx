import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { CustomerSearchInput, type CustomerOption } from "./CustomerSearchInput";

const CUSTOMERS: CustomerOption[] = [
  { id: "1", name: "Alice Smith", email: "alice@example.com", phone: "+1111" },
  { id: "2", name: "Bob Jones", email: "bob@example.com", phone: null },
  { id: "3", name: "Carol White", email: "carol@example.com", phone: "+3333" },
];

function noop() {}

// ── Selected chip ─────────────────────────────────────────────────────────────

describe("CustomerSearchInput — selected chip", () => {
  it("shows selected customer name and email", () => {
    render(
      <CustomerSearchInput
        customers={CUSTOMERS}
        value={CUSTOMERS[0]}
        onChange={noop}
      />,
    );
    expect(screen.getByText("Alice Smith")).toBeInTheDocument();
    expect(screen.getByText("alice@example.com")).toBeInTheDocument();
  });

  it("shows phone when present", () => {
    render(
      <CustomerSearchInput
        customers={CUSTOMERS}
        value={CUSTOMERS[0]}
        onChange={noop}
      />,
    );
    expect(screen.getByText("+1111")).toBeInTheDocument();
  });

  it("hides clear button when disabled", () => {
    render(
      <CustomerSearchInput
        customers={CUSTOMERS}
        value={CUSTOMERS[0]}
        onChange={noop}
        disabled
      />,
    );
    expect(screen.queryByRole("button", { name: "Clear selection" })).not.toBeInTheDocument();
  });

  it("calls onChange(null) when clear button clicked", async () => {
    const onChange = vi.fn();
    render(
      <CustomerSearchInput
        customers={CUSTOMERS}
        value={CUSTOMERS[0]}
        onChange={onChange}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: "Clear selection" }));
    expect(onChange).toHaveBeenCalledWith(null);
  });
});

// ── Search and dropdown ───────────────────────────────────────────────────────

describe("CustomerSearchInput — search and dropdown", () => {
  it("opens dropdown on focus and shows customers", async () => {
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={noop} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.click(input);
    expect(screen.getByText("Alice Smith")).toBeInTheDocument();
    expect(screen.getByText("Bob Jones")).toBeInTheDocument();
  });

  it("filters results by query", async () => {
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={noop} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.type(input, "alice");
    expect(screen.getByText("Alice Smith")).toBeInTheDocument();
    expect(screen.queryByText("Bob Jones")).not.toBeInTheDocument();
  });

  it("shows 'No matching customers' when no results", async () => {
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={noop} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.type(input, "zzz-no-match-zzz");
    expect(screen.getByText("No matching customers")).toBeInTheDocument();
  });

  it("calls onChange with selected customer on mousedown", async () => {
    const onChange = vi.fn();
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={onChange} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.click(input);
    const item = screen.getByText("Alice Smith");
    fireEvent.mouseDown(item);
    expect(onChange).toHaveBeenCalledWith(CUSTOMERS[0]);
  });

  it("calls onAddNew when '+ Add as new customer' is clicked", async () => {
    const onAddNew = vi.fn();
    render(
      <CustomerSearchInput
        customers={CUSTOMERS}
        value={null}
        onChange={noop}
        onAddNew={onAddNew}
      />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.click(input);
    const btn = screen.getByText("+ Add as new customer");
    fireEvent.mouseDown(btn);
    expect(onAddNew).toHaveBeenCalled();
  });

  it("does not show '+ Add as new customer' when onAddNew is not provided", async () => {
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={noop} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.click(input);
    expect(screen.queryByText("+ Add as new customer")).not.toBeInTheDocument();
  });
});

// ── Keyboard navigation ───────────────────────────────────────────────────────

describe("CustomerSearchInput — keyboard navigation", () => {
  it("opens on ArrowDown when closed", async () => {
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={noop} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    fireEvent.keyDown(input, { key: "ArrowDown" });
    expect(screen.getByText("Alice Smith")).toBeInTheDocument();
  });

  it("closes on Escape", async () => {
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={noop} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.click(input);
    expect(screen.getByText("Alice Smith")).toBeInTheDocument();
    fireEvent.keyDown(input, { key: "Escape" });
    expect(screen.queryByText("Alice Smith")).not.toBeInTheDocument();
  });

  it("selects active item on Enter", async () => {
    const onChange = vi.fn();
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={onChange} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.click(input);
    // First item (index 0) is active by default
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onChange).toHaveBeenCalledWith(CUSTOMERS[0]);
  });

  it("moves active index down with ArrowDown", async () => {
    const onChange = vi.fn();
    render(
      <CustomerSearchInput customers={CUSTOMERS} value={null} onChange={onChange} />,
    );
    const input = screen.getByPlaceholderText("Search by name, email or phone…");
    await userEvent.click(input);
    fireEvent.keyDown(input, { key: "ArrowDown" });
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onChange).toHaveBeenCalledWith(CUSTOMERS[1]);
  });
});
