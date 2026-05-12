import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "./auth";
import { AppConfigProvider, useAppConfig } from "./appConfig";

// Mock axios-instance using vi.hoisted to avoid hoisting issues
const mockApi = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  delete: vi.fn(),
}));
vi.mock("../api/axios-instance", () => ({ default: mockApi }));
describe("AppConfigProvider", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it("provides default config (prod, is_dev=false) before fetch completes", () => {
    // Make get hang (never resolve)
    mockApi.get.mockReturnValue(new Promise(() => {}));

    function Consumer() {
      const { app_env, is_dev } = useAppConfig();
      return <div>{`${app_env}:${is_dev}`}</div>;
    }

    render(
      <MemoryRouter>
        <AuthProvider>
          <AppConfigProvider>
            <Consumer />
          </AppConfigProvider>
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(screen.getByText("prod:false")).toBeInTheDocument();
  });

  it("updates config after successful fetch", async () => {
    mockApi.get.mockResolvedValueOnce({ data: { app_env: "dev", is_dev: true } });

    function Consumer() {
      const { app_env, is_dev } = useAppConfig();
      return <div>{`${app_env}:${is_dev}`}</div>;
    }

    render(
      <MemoryRouter>
        <AuthProvider>
          <AppConfigProvider>
            <Consumer />
          </AppConfigProvider>
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("dev:true")).toBeInTheDocument();
    });
    expect(mockApi.get).toHaveBeenCalledWith("/app/config");
  });

  it("stays on default config on fetch failure (console.warn)", async () => {
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    mockApi.get.mockRejectedValueOnce(new Error("Network error"));

    function Consumer() {
      const { app_env, is_dev } = useAppConfig();
      return <div>{`${app_env}:${is_dev}`}</div>;
    }

    render(
      <MemoryRouter>
        <AuthProvider>
          <AppConfigProvider>
            <Consumer />
          </AppConfigProvider>
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(warnSpy).toHaveBeenCalledWith(
        "Failed to fetch app config",
        expect.any(Error),
      );
    });

    expect(screen.getByText("prod:false")).toBeInTheDocument();
    warnSpy.mockRestore();
  });

  it("fetches config exactly once on mount", async () => {
    mockApi.get.mockResolvedValue({ data: { app_env: "dev", is_dev: true } });

    function Consumer() {
      const { app_env } = useAppConfig();
      return <div>{app_env}</div>;
    }

    render(
      <MemoryRouter>
        <AuthProvider>
          <AppConfigProvider>
            <Consumer />
          </AppConfigProvider>
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("dev")).toBeInTheDocument();
    });

    expect(mockApi.get).toHaveBeenCalledTimes(1);
  });
});
