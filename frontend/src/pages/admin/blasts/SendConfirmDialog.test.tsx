import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect } from "vitest";
import { SendConfirmDialog } from "./SendConfirmDialog";
import type { Blast } from "./types";

const makeBlast = (overrides: Partial<Blast> = {}): Blast => ({
  id: "b1",
  platform: "whatsapp",
  message_type: "text",
  message_body: "Hello!",
  template_name: null,
  template_variables: null,
  media_url: null,
  media_id: null,
  buttons: null,
  cards: null,
  filter_criteria: null,
  status: "draft",
  recipient_count: 50,
  sent_count: 0,
  failed_count: 0,
  skipped_count: 0,
  created_by: "admin@test.com",
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-01T10:00:00Z",
  ...overrides,
});

describe("SendConfirmDialog", () => {
  it("renders nothing when sendTarget is null", () => {
    const { container } = render(
      <SendConfirmDialog sendTarget={null} onClose={vi.fn()} onConfirm={vi.fn()} />,
    );
    expect(container.querySelector("[role='dialog']")).not.toBeInTheDocument();
  });

  it("shows recipient count and platform when sendTarget is set", () => {
    render(
      <SendConfirmDialog sendTarget={makeBlast()} onClose={vi.fn()} onConfirm={vi.fn()} />,
    );
    expect(screen.getByText(/50/)).toBeInTheDocument();
    expect(screen.getByText(/whatsapp/i)).toBeInTheDocument();
  });

  it("shows message_type", () => {
    render(
      <SendConfirmDialog sendTarget={makeBlast({ message_type: "template" })} onClose={vi.fn()} onConfirm={vi.fn()} />,
    );
    expect(screen.getByText(/template/i)).toBeInTheDocument();
  });

  it("calls onConfirm when Confirm button is clicked", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    render(
      <SendConfirmDialog sendTarget={makeBlast()} onClose={vi.fn()} onConfirm={onConfirm} />,
    );
    await user.click(screen.getByRole("button", { name: /confirm/i }));
    expect(onConfirm).toHaveBeenCalledOnce();
  });

  it("calls onClose when Cancel button is clicked", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(
      <SendConfirmDialog sendTarget={makeBlast()} onClose={onClose} onConfirm={vi.fn()} />,
    );
    await user.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onClose).toHaveBeenCalledOnce();
  });
});
