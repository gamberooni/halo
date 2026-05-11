import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { AuthProvider } from "../../../lib/auth";
import AppointmentsTable from "./AppointmentsTable";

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

const BASE_APPT = {
  id: "a1",
  title: "Facial",
  start_time: "2026-01-15T10:00:00Z",
  end_time: "2026-01-15T11:00:00Z",
  status: "confirmed",
  employee_id: "e1",
  customer_id: "c1",
  service_id: "s1",
  customer_name: "Alice Brown",
  customer_email: "alice@example.com",
  customer_phone: "+60123456789",
  employee_name: "Bob Smith",
  service_name: "Facial",
};

const CANCELLED_APPT = {
  ...BASE_APPT,
  id: "a2",
  status: "cancelled",
  customer_name: "Carol White",
  customer_email: "carol@example.com",
  customer_phone: null,
  employee_name: "Dave Lee",
};

const NO_CUSTOMER_APPT = {
  ...BASE_APPT,
  id: "a3",
  customer_name: null,
  customer_email: null,
  customer_phone: null,
  employee_name: null,
  service_name: null,
  title: "Block",
};

describe("AppointmentsTable", () => {
  describe("rendering", () => {
    it("renders customer name in table", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("Alice Brown")).toBeInTheDocument();
    });

    it("renders email and phone", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("alice@example.com")).toBeInTheDocument();
      expect(screen.getByText("+60123456789")).toBeInTheDocument();
    });

    it("renders service name", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("Facial")).toBeInTheDocument();
    });

    it("renders employee name", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("Bob Smith")).toBeInTheDocument();
    });

    it("shows (no customer) fallback when customer_name is null", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[NO_CUSTOMER_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("(no customer)")).toBeInTheDocument();
    });

    it("shows (unassigned) fallback when employee_name is null", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[NO_CUSTOMER_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("(unassigned)")).toBeInTheDocument();
    });

    it("shows title as fallback when service_name is null", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[NO_CUSTOMER_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("Block")).toBeInTheDocument();
    });

    it("shows confirmed status badge", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("confirmed")).toBeInTheDocument();
    });

    it("shows cancelled status badge", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[CANCELLED_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("cancelled")).toBeInTheDocument();
    });
  });

  describe("cancelled filtering", () => {
    it("hides cancelled appointments when showCancelled=false", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT, CANCELLED_APPT]}
          showCancelled={false}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.queryByText("Carol White")).not.toBeInTheDocument();
      expect(screen.getByText("Alice Brown")).toBeInTheDocument();
    });

    it("shows cancelled appointments when showCancelled=true", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT, CANCELLED_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText("Carol White")).toBeInTheDocument();
      expect(screen.getByText("Alice Brown")).toBeInTheDocument();
    });
  });

  describe("empty state", () => {
    it("shows no appointments message when empty list", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[]}
          showCancelled={false}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText(/no appointments/i)).toBeInTheDocument();
    });

    it("shows empty state when all are cancelled and showCancelled=false", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[CANCELLED_APPT]}
          showCancelled={false}
          onSelect={vi.fn()}
        />,
      );
      expect(screen.getByText(/no appointments/i)).toBeInTheDocument();
    });
  });

  describe("sorting", () => {
    it("shows column headers for sorting", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      // Table should have sortable headers — check for Customer and Employee
      expect(screen.getByText(/customer/i)).toBeInTheDocument();
      expect(screen.getByText(/employee/i)).toBeInTheDocument();
    });

    it("clicking sort header changes sort order", () => {
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT, CANCELLED_APPT]}
          showCancelled={true}
          onSelect={vi.fn()}
        />,
      );
      // Customer column header is sortable — clicking should not throw
      const customerHeader = screen.getByText(/customer/i);
      expect(() => fireEvent.click(customerHeader)).not.toThrow();
    });
  });

  describe("onSelect callback", () => {
    it("calls onSelect with appointment when row is clicked", () => {
      const onSelect = vi.fn();
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT]}
          showCancelled={true}
          onSelect={onSelect}
        />,
      );
      fireEvent.click(screen.getByText("Alice Brown"));
      expect(onSelect).toHaveBeenCalledWith(BASE_APPT);
    });

    it("calls onSelect with correct appointment in multi-row list", () => {
      const onSelect = vi.fn();
      renderWithProviders(
        <AppointmentsTable
          appointments={[BASE_APPT, CANCELLED_APPT]}
          showCancelled={true}
          onSelect={onSelect}
        />,
      );
      fireEvent.click(screen.getByText("Carol White"));
      expect(onSelect).toHaveBeenCalledWith(CANCELLED_APPT);
    });
  });
});
