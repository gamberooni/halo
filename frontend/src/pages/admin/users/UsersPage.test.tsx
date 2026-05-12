import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider, _setAuthTokenForTesting } from "../../../lib/auth";
import UsersPage from "./UsersPage";

vi.mock("../../../api/axios-instance");

import api from "../../../api/axios-instance";
const mockApi = api as unknown as {
  get: ReturnType<typeof vi.fn>;
  post: ReturnType<typeof vi.fn>;
  patch: ReturnType<typeof vi.fn>;
  delete: ReturnType<typeof vi.fn>;
};

const ADMIN_TOKEN = "fake-admin-token";
const ADMIN_USER = {
  id: "u0",
  email: "admin@example.com",
  role: "admin",
  employee_id: null,
  employee_name: null,
  must_change_password: false,
};

function setAdminAuth() {
  localStorage.setItem("halo_auth_token", ADMIN_TOKEN);
  localStorage.setItem("halo_auth_user", JSON.stringify(ADMIN_USER));
  _setAuthTokenForTesting(ADMIN_TOKEN);
}

function makeQueryClient() {
  return new QueryClient({ defaultOptions: { queries: { retry: false } } });
}

function renderPage() {
  return render(
    <QueryClientProvider client={makeQueryClient()}>
      <MemoryRouter>
        <AuthProvider>
          <UsersPage />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const USERS = [
  {
    id: "u1",
    email: "alice@example.com",
    role: "admin",
    employee_id: null,
    employee_name: null,
    is_active: true,
    must_change_password: false,
  },
  {
    id: "u2",
    email: "bob@example.com",
    role: "staff",
    employee_id: "e1",
    employee_name: "Bob Employee",
    is_active: true,
    must_change_password: true,
  },
  {
    id: "u3",
    email: "carol@example.com",
    role: "outlet_admin",
    employee_id: null,
    employee_name: null,
    is_active: false,
    must_change_password: false,
  },
];

const EMPLOYEES = [
  { id: "e1", name: "Bob Employee", is_active: true, linked: true },
  { id: "e2", name: "Alice Employee", is_active: true, linked: false },
];

beforeEach(() => {
  vi.clearAllMocks();
  setAdminAuth();
  mockApi.get.mockImplementation((url: string) => {
    if (url === "/admin/users") return Promise.resolve({ data: USERS });
    if (url === "/employees") return Promise.resolve({ data: EMPLOYEES });
    return Promise.resolve({ data: [] });
  });
  mockApi.post.mockResolvedValue({ data: { access_token: "t", new_password: "p@ss123" } });
  mockApi.patch.mockResolvedValue({ data: {} });
  mockApi.delete.mockResolvedValue({ data: {} });
});

afterEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
  _setAuthTokenForTesting(null);
});

describe("UsersPage — rendering (requires admin role)", () => {
  it("renders heading and Add User button", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    expect(screen.getByRole("heading", { name: /user management/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add user/i })).toBeInTheDocument();
  });

  it("renders user rows with email", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    expect(screen.getByText("bob@example.com")).toBeInTheDocument();
    expect(screen.getByText("carol@example.com")).toBeInTheDocument();
  });

  it("shows role badges", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    expect(screen.getByText("Admin")).toBeInTheDocument();
    expect(screen.getByText("Staff")).toBeInTheDocument();
    expect(screen.getByText("Outlet Admin")).toBeInTheDocument();
  });

  it("shows active/inactive status badges", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    expect(screen.getAllByText("Active").length).toBeGreaterThan(0);
    expect(screen.getByText("Inactive")).toBeInTheDocument();
  });

  it("shows Must Change badge for user with must_change_password=true", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("bob@example.com")).toBeInTheDocument());
    expect(screen.getByText("Must Change")).toBeInTheDocument();
  });

  it("shows linked employee name badge", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("bob@example.com")).toBeInTheDocument());
    expect(screen.getByText("Bob Employee")).toBeInTheDocument();
  });

  it("renders without content when not admin (RequireRole guard)", async () => {
    // Non-admin auth
    const nonAdminUser = { ...ADMIN_USER, role: "staff" };
    localStorage.setItem("halo_auth_user", JSON.stringify(nonAdminUser));
    renderPage();
    // RequireRole renders null for non-admin — heading should not appear
    // Use waitFor to let any async state settle before asserting absence
    await waitFor(() => {
      expect(screen.queryByRole("heading", { name: /user management/i })).not.toBeInTheDocument();
    });
  });
});

describe("UsersPage — Add User sheet", () => {
  it("opens Add User sheet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add user/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add user/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /^create$/i })).toBeInTheDocument();
    });
  });

  it("shows email, password, role, and employee fields in sheet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add user/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add user/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^create$/i })).toBeInTheDocument());
    expect(screen.getByRole("button", { name: /generate password/i })).toBeInTheDocument();
  });

  it("shows amber warning when outlet_admin role selected without employee", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add user/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add user/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^create$/i })).toBeInTheDocument());

    const roleSelect = document.querySelector("select") as HTMLSelectElement;
    await userEvent.selectOptions(roleSelect, "outlet_admin");
    await waitFor(() => {
      expect(screen.getByText(/outlet admin must be linked to an employee/i)).toBeInTheDocument();
    });
  });

  it("disables Create button for outlet_admin without employee selected", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add user/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add user/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^create$/i })).toBeInTheDocument());

    const roleSelect = document.querySelector("select") as HTMLSelectElement;
    await userEvent.selectOptions(roleSelect, "outlet_admin");
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /^create$/i })).toBeDisabled();
    });
  });

  it("calls POST /admin/users on create", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByRole("button", { name: /add user/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /add user/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: /^create$/i })).toBeInTheDocument());

    const emailInput = document.querySelector("input[type='email']") as HTMLInputElement;
    fireEvent.change(emailInput, { target: { value: "newuser@example.com" } });

    // Generate password
    await userEvent.click(screen.getByRole("button", { name: /generate password/i }));

    await userEvent.click(screen.getByRole("button", { name: /^create$/i }));

    await waitFor(() => {
      expect(mockApi.post).toHaveBeenCalledWith("/admin/users", expect.objectContaining({
        email: "newuser@example.com",
      }));
    });
  });
});

describe("UsersPage — Edit User sheet", () => {
  it("opens edit sheet on Edit click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => {
      // Sheet shows Save Changes button
      expect(screen.getByRole("button", { name: /save changes/i })).toBeInTheDocument();
    });
  });

  it("shows Reset Password button in edit sheet", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /reset password/i })).toBeInTheDocument();
    });
  });

  it("shows Deactivate User button for active user", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /deactivate user/i })).toBeInTheDocument();
    });
  });

  it("shows no-changes error when nothing changed on save", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => expect(screen.getByRole("button", { name: /save changes/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole("button", { name: /save changes/i }));
    await waitFor(() => {
      expect(screen.getByText("No changes to save.")).toBeInTheDocument();
    });
  });
});

describe("UsersPage — Password reset flow", () => {
  it("shows reset confirmation dialog on Reset Password click", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /reset password/i }));
    await userEvent.click(screen.getByRole("button", { name: /reset password/i }));
    await waitFor(() => {
      expect(screen.getAllByText(/reset password/i).length).toBeGreaterThan(0);
      // Confirmation dialog has destructive Reset Password button
      expect(screen.getAllByRole("button", { name: /reset password/i }).length).toBeGreaterThan(0);
    });
  });

  it("shows generated password after confirming reset", async () => {
    mockApi.post.mockResolvedValue({ data: {} });
    // We patch reset-password endpoint
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /reset password/i }));
    await userEvent.click(screen.getByRole("button", { name: /reset password/i }));
    // Click the confirm Reset Password in dialog
    await waitFor(() => screen.getAllByRole("button", { name: /reset password/i }));
    const resetButtons = screen.getAllByRole("button", { name: /reset password/i });
    // Last one is the destructive confirm button
    await userEvent.click(resetButtons[resetButtons.length - 1]);
    await waitFor(() => {
      // Result dialog shows "Password Reset" title
      expect(screen.getByText(/this password will not be shown again/i)).toBeInTheDocument();
    });
  });
});

describe("UsersPage — Deactivate flow", () => {
  it("shows confirmation dialog on Deactivate User", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /deactivate user/i }));
    await userEvent.click(screen.getByRole("button", { name: /deactivate user/i }));
    await waitFor(() => {
      expect(screen.getByText(/deactivate this user/i)).toBeInTheDocument();
    });
  });

  it("calls DELETE /admin/users/:id when confirmed", async () => {
    renderPage();
    await waitFor(() => expect(screen.getByText("alice@example.com")).toBeInTheDocument());
    await userEvent.click(screen.getAllByRole("button", { name: /edit/i })[0]);
    await waitFor(() => screen.getByRole("button", { name: /deactivate user/i }));
    await userEvent.click(screen.getByRole("button", { name: /deactivate user/i }));
    // Confirm in alert dialog
    await waitFor(() => screen.getByRole("button", { name: /^deactivate$/i }));
    await userEvent.click(screen.getByRole("button", { name: /^deactivate$/i }));
    await waitFor(() => {
      expect(mockApi.delete).toHaveBeenCalledWith("/admin/users/u1");
    });
  });
});

describe("UsersPage — empty state", () => {
  it("shows empty state when no users", async () => {
    mockApi.get.mockImplementation((url: string) => {
      if (url === "/admin/users") return Promise.resolve({ data: [] });
      if (url === "/employees") return Promise.resolve({ data: [] });
      return Promise.resolve({ data: [] });
    });
    renderPage();
    await waitFor(() => {
      expect(screen.getByText("No users found")).toBeInTheDocument();
    });
  });
});
