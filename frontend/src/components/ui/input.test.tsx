import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Input } from "./input";

describe("Input", () => {
  it("renders with default type", () => {
    render(<Input data-testid="input" />);
    const input = screen.getByTestId("input");
    expect(input).toHaveAttribute("data-slot", "input");
  });

  it("renders with specified type", () => {
    render(<Input type="email" data-testid="input" />);
    expect(screen.getByTestId("input")).toHaveAttribute("type", "email");
  });

  it("applies additional className", () => {
    render(<Input data-testid="input" className="custom" />);
    expect(screen.getByTestId("input").className).toContain("custom");
  });

  it("forwards placeholder", () => {
    render(<Input data-testid="input" placeholder="Enter name" />);
    expect(screen.getByPlaceholderText("Enter name")).toBeInTheDocument();
  });

  it("forwards value and onChange", async () => {
    const user = userEvent.setup();
    render(<Input data-testid="input" />);
    const input = screen.getByTestId("input");
    await user.type(input, "hello");
    expect(input).toHaveValue("hello");
  });

  it("renders as disabled", () => {
    render(<Input data-testid="input" disabled />);
    expect(screen.getByTestId("input")).toBeDisabled();
  });
});
