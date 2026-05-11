import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MultiSelectFilter } from "./CustomerSearchInput";

const ITEMS = [
  { id: "a", name: "Alice" },
  { id: "b", name: "Bob" },
  { id: "c", name: "Carol" },
];

function noop(_: Set<string>) {}

describe("MultiSelectFilter", () => {
  it("renders label button", () => {
    render(
      <MultiSelectFilter label="Employees" items={ITEMS} selected={new Set()} onChange={noop} />,
    );
    expect(screen.getByRole("button", { name: /Employees/i })).toBeInTheDocument();
  });

  it("shows selected count badge when items are selected", () => {
    render(
      <MultiSelectFilter
        label="Employees"
        items={ITEMS}
        selected={new Set(["a", "b"])}
        onChange={noop}
      />,
    );
    expect(screen.getByText("2")).toBeInTheDocument();
  });

  it("hides count badge when nothing selected", () => {
    render(
      <MultiSelectFilter label="Employees" items={ITEMS} selected={new Set()} onChange={noop} />,
    );
    expect(screen.queryByText("0")).not.toBeInTheDocument();
  });

  it("calls onChange to add an item", async () => {
    const onChange = vi.fn();
    render(
      <MultiSelectFilter
        label="Employees"
        items={ITEMS}
        selected={new Set()}
        onChange={onChange}
      />,
    );
    // open the popover
    await userEvent.click(screen.getByRole("button", { name: /Employees/i }));
    // click first item
    await userEvent.click(screen.getByText("Alice"));
    const called = onChange.mock.calls[0][0] as Set<string>;
    expect(called.has("a")).toBe(true);
  });

  it("calls onChange to remove an already-selected item", async () => {
    const onChange = vi.fn();
    render(
      <MultiSelectFilter
        label="Employees"
        items={ITEMS}
        selected={new Set(["a"])}
        onChange={onChange}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: /Employees/i }));
    await userEvent.click(screen.getByText("Alice"));
    const called = onChange.mock.calls[0][0] as Set<string>;
    expect(called.has("a")).toBe(false);
  });

  it("select-all adds all visible items", async () => {
    const onChange = vi.fn();
    render(
      <MultiSelectFilter
        label="Employees"
        items={ITEMS}
        selected={new Set()}
        onChange={onChange}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: /Employees/i }));
    await userEvent.click(screen.getByText("Select all"));
    const called = onChange.mock.calls[0][0] as Set<string>;
    expect(called.has("a") && called.has("b") && called.has("c")).toBe(true);
  });

  it("deselect-all removes all visible items", async () => {
    const onChange = vi.fn();
    render(
      <MultiSelectFilter
        label="Employees"
        items={ITEMS}
        selected={new Set(["a", "b", "c"])}
        onChange={onChange}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: /Employees/i }));
    await userEvent.click(screen.getByText("Deselect all"));
    const called = onChange.mock.calls[0][0] as Set<string>;
    expect(called.size).toBe(0);
  });

  it("filters items by search text", async () => {
    render(
      <MultiSelectFilter label="Employees" items={ITEMS} selected={new Set()} onChange={noop} />,
    );
    await userEvent.click(screen.getByRole("button", { name: /Employees/i }));
    const searchInput = screen.getByPlaceholderText("Search...");
    await userEvent.type(searchInput, "carol");
    expect(screen.getByText("Carol")).toBeInTheDocument();
    expect(screen.queryByText("Alice")).not.toBeInTheDocument();
  });

  it("shows 'No matches' when search has no results", async () => {
    render(
      <MultiSelectFilter label="Employees" items={ITEMS} selected={new Set()} onChange={noop} />,
    );
    await userEvent.click(screen.getByRole("button", { name: /Employees/i }));
    const searchInput = screen.getByPlaceholderText("Search...");
    await userEvent.type(searchInput, "zzz-no-match");
    expect(screen.getByText("No matches")).toBeInTheDocument();
  });
});
