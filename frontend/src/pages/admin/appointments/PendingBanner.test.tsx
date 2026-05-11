import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { PendingBanner } from "./PendingBanner";
import type { Appointment } from "./types";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    post: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));

import api from "../../../api/axios-instance";

const makeAppt = (overrides?: Partial<Appointment>): Appointment => ({
  id: "a1",
  title: "Haircut",
  start_time: "2026-05-11T10:00:00Z",
  end_time: "2026-05-11T11:00:00Z",
  status: "pending",
  customer_name: "Alice",
  customer_id: "c1",
  customer_email: null,
  customer_phone: null,
  employee_name: "Bob",
  employee_id: "e1",
  service_name: "Haircut",
  service_id: "s1",
  ...overrides,
});

describe("PendingBanner", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows count and appointment details", () => {
    const appts = [makeAppt(), makeAppt({ id: "a2", customer_name: "Bob" })];
    render(
      <PendingBanner
        pendingAppts={appts}
        canManage={false}
        isStaff={false}
        onSelect={vi.fn()}
        onConfirm={vi.fn()}
        onRefresh={vi.fn()}
      />,
    );
    expect(screen.getByText(/2 appointments pending confirmation/i)).toBeInTheDocument();
    expect(screen.getByText("Alice")).toBeInTheDocument();
    expect(screen.getByText("Bob")).toBeInTheDocument();
  });

  it("uses singular form when only one appointment", () => {
    render(
      <PendingBanner
        pendingAppts={[makeAppt()]}
        canManage={false}
        isStaff={false}
        onSelect={vi.fn()}
        onConfirm={vi.fn()}
        onRefresh={vi.fn()}
      />,
    );
    expect(screen.getByText(/1 appointment pending confirmation/i)).toBeInTheDocument();
  });

  it("shows awaiting manager approval label for staff", () => {
    render(
      <PendingBanner
        pendingAppts={[makeAppt()]}
        canManage={false}
        isStaff={true}
        onSelect={vi.fn()}
        onConfirm={vi.fn()}
        onRefresh={vi.fn()}
      />,
    );
    expect(screen.getByText(/awaiting manager approval/i)).toBeInTheDocument();
  });

  it("does not show Confirm/Decline buttons when canManage=false", () => {
    render(
      <PendingBanner
        pendingAppts={[makeAppt()]}
        canManage={false}
        isStaff={false}
        onSelect={vi.fn()}
        onConfirm={vi.fn()}
        onRefresh={vi.fn()}
      />,
    );
    expect(screen.queryByRole("button", { name: /confirm/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /decline/i })).not.toBeInTheDocument();
  });

  it("shows Confirm/Decline buttons when canManage=true", () => {
    render(
      <PendingBanner
        pendingAppts={[makeAppt()]}
        canManage={true}
        isStaff={false}
        onSelect={vi.fn()}
        onConfirm={vi.fn()}
        onRefresh={vi.fn()}
      />,
    );
    expect(screen.getByRole("button", { name: /confirm/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /decline/i })).toBeInTheDocument();
  });

  it("calls onSelect when View is clicked", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    const appt = makeAppt();
    render(
      <PendingBanner
        pendingAppts={[appt]}
        canManage={false}
        isStaff={false}
        onSelect={onSelect}
        onConfirm={vi.fn()}
        onRefresh={vi.fn()}
      />,
    );
    await user.click(screen.getByRole("button", { name: /view/i }));
    expect(onSelect).toHaveBeenCalledWith(appt);
  });

  it("posts to confirm endpoint and calls onRefresh when Confirm clicked", async () => {
    const user = userEvent.setup();
    const onRefresh = vi.fn().mockResolvedValue(undefined);
    vi.mocked(api.post).mockResolvedValue({ data: {} });
    render(
      <PendingBanner
        pendingAppts={[makeAppt()]}
        canManage={true}
        isStaff={false}
        onSelect={vi.fn()}
        onConfirm={vi.fn()}
        onRefresh={onRefresh}
      />,
    );
    await user.click(screen.getByRole("button", { name: /confirm/i }));
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/appointments/a1/confirm");
      expect(onRefresh).toHaveBeenCalled();
    });
  });

  it("calls onConfirm with a callback when Decline is clicked", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    render(
      <PendingBanner
        pendingAppts={[makeAppt()]}
        canManage={true}
        isStaff={false}
        onSelect={vi.fn()}
        onConfirm={onConfirm}
        onRefresh={vi.fn()}
      />,
    );
    await user.click(screen.getByRole("button", { name: /decline/i }));
    expect(onConfirm).toHaveBeenCalledWith(expect.any(Function));
  });
});
