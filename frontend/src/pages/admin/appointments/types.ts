export interface Appointment {
  id: string;
  title: string;
  start_time: string;
  end_time: string;
  status: string;
  employee_id: string | null;
  customer_id: string | null;
  service_id: string | null;
  customer_name: string | null;
  customer_email: string | null;
  customer_phone: string | null;
  employee_name: string | null;
  service_name: string | null;
}

export interface Employee { id: string; name: string; service_ids?: string[]; is_active?: boolean; }
export interface Service { id: string; name: string; duration_minutes: number; }
export interface AvailableEmployee { employee: Employee; slots: { start: string; end: string }[]; }

export type ViewMode = "calendar" | "table";

export interface EditForm {
  serviceId: string;
  employeeId: string;
  date: string;
  time: string;
  title: string;
}

export interface CalendarEventProps {
  title?: string;
  customer_name?: string | null;
  customer_email?: string | null;
  customer_phone?: string | null;
  employee_name?: string | null;
  service_name?: string | null;
  status?: string;
}
