import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Badge, badgeVariants } from "./badge";

describe("Badge", () => {
  it("renders with default variant", () => {
    render(<Badge>Default</Badge>);
    const badge = screen.getByText("Default");
    expect(badge).toHaveAttribute("data-slot", "badge");
    expect(badge).toHaveAttribute("data-variant", "default");
  });

  it("renders all status variants", () => {
    const variants = ["destructive", "success", "warning"] as const;
    for (const v of variants) {
      const { unmount } = render(<Badge variant={v}>{v}</Badge>);
      expect(screen.getByText(v)).toHaveAttribute("data-variant", v);
      unmount();
    }
  });

  it("renders role variants", () => {
    render(<Badge variant="role-admin">Admin</Badge>);
    expect(screen.getByText("Admin")).toHaveAttribute("data-variant", "role-admin");
  });

  it("renders linked variant", () => {
    render(<Badge variant="linked">Linked</Badge>);
    expect(screen.getByText("Linked")).toHaveAttribute("data-variant", "linked");
  });

  it("renders status-* variants", () => {
    const variants = [
      "status-active",
      "status-pending",
      "status-in-progress",
      "status-resolved",
      "status-cancelled",
    ] as const;
    for (const v of variants) {
      const { unmount } = render(<Badge variant={v}>{v}</Badge>);
      expect(screen.getByText(v)).toHaveAttribute("data-variant", v);
      unmount();
    }
  });

  it("applies additional className", () => {
    render(<Badge className="custom">Styled</Badge>);
    expect(screen.getByText("Styled").className).toContain("custom");
  });

  it("forwards additional props", () => {
    render(<Badge data-testid="my-badge">Test</Badge>);
    expect(screen.getByTestId("my-badge")).toBeInTheDocument();
  });

  it("badgeVariants returns expected classes for default", () => {
    expect(badgeVariants()).toContain("bg-primary");
  });

  it("badgeVariants returns destructive classes", () => {
    const classes = badgeVariants({ variant: "destructive" });
    expect(classes).toContain("bg-red-50");
  });
});
