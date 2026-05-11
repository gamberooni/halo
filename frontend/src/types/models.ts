export interface CustomerRef {
  id: string;
  name: string;
  email: string;
  phone: string | null;
}

export interface EmployeeRef {
  id: string;
  name: string;
}

export interface ServiceRef {
  id: string;
  name: string;
}

export interface OutletRef {
  id: string;
  name: string;
}

export interface Message {
  id: string;
  role: string;
  content: string;
  created_at: string;
}
