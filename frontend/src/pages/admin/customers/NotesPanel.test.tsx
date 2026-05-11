import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { NotesPanel } from "./NotesPanel";
import type { CustomerNote } from "./types";

vi.mock("../../../api/axios-instance", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("sonner", () => ({ toast: { error: vi.fn(), success: vi.fn() } }));

import api from "../../../api/axios-instance";

const makeNote = (overrides?: Partial<CustomerNote>): CustomerNote => ({
  id: "n1",
  customer_id: "c1",
  content: "Great client",
  author_name: "Admin",
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-01T10:00:00Z",
  ...overrides,
});

describe("NotesPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("shows 'No notes yet' when empty", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    render(<NotesPanel customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByText(/no notes yet/i)).toBeInTheDocument();
    });
  });

  it("renders note content and author", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: [makeNote()] });
    render(<NotesPanel customerId="c1" />);
    await waitFor(() => {
      expect(screen.getByText("Great client")).toBeInTheDocument();
      expect(screen.getByText(/admin/i)).toBeInTheDocument();
    });
  });

  it("shows add note form when '+ Add Note' is clicked", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    render(<NotesPanel customerId="c1" />);
    await waitFor(() => screen.getByText(/\+ add note/i));
    await user.click(screen.getByText(/\+ add note/i));
    expect(screen.getByPlaceholderText(/add a note/i)).toBeInTheDocument();
  });

  it("posts new note and reloads on Save", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [] });
    vi.mocked(api.post).mockResolvedValue({ data: {} });
    render(<NotesPanel customerId="c1" />);

    await waitFor(() => screen.getByText(/\+ add note/i));
    await user.click(screen.getByText(/\+ add note/i));
    await user.type(screen.getByPlaceholderText(/add a note/i), "New note");
    await user.click(screen.getByRole("button", { name: /^save$/i }));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith("/customers/c1/notes", {
        content: "New note",
      });
    });
  });

  it("shows delete confirmation dialog", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [makeNote()] });
    render(<NotesPanel customerId="c1" />);

    await waitFor(() => screen.getByText("Great client"));
    // Click the delete button (trash icon)
    const deleteBtn = screen.getByRole("button", { name: /🗑️/i });
    await user.click(deleteBtn);

    expect(screen.getByText(/delete note/i)).toBeInTheDocument();
    expect(screen.getByText(/permanently delete the staff note/i)).toBeInTheDocument();
  });

  it("deletes note after confirmation", async () => {
    const user = userEvent.setup();
    vi.mocked(api.get).mockResolvedValue({ data: [makeNote()] });
    vi.mocked(api.delete).mockResolvedValue({ data: {} });
    render(<NotesPanel customerId="c1" />);

    await waitFor(() => screen.getByText("Great client"));
    await user.click(screen.getByRole("button", { name: /🗑️/i }));
    await waitFor(() => screen.getByRole("button", { name: /^delete$/i }));
    await user.click(screen.getByRole("button", { name: /^delete$/i }));

    await waitFor(() => {
      expect(api.delete).toHaveBeenCalledWith("/customers/c1/notes/n1");
    });
  });
});
