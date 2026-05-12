import { createContext, useContext, useState, useEffect, type ReactNode } from "react";
import api from "../api/axios-instance";

interface AppConfig {
  app_env: string;
  is_dev: boolean;
}

const AppConfigContext = createContext<AppConfig>({ app_env: "prod", is_dev: false });

/**
 * Context provider that fetches runtime app configuration from `/api/app/config`
 * on mount and makes it available to the component tree. Falls back to
 * `{ app_env: "prod", is_dev: false }` on fetch failure.
 */
export function AppConfigProvider({ children }: { children: ReactNode }) {
  const [config, setConfig] = useState<AppConfig>({ app_env: "prod", is_dev: false });

  useEffect(() => {
    api.get("/app/config").then((r) => setConfig(r.data)).catch((err) => console.warn("Failed to fetch app config", err));
  }, []);

  return (
    <AppConfigContext.Provider value={config}>
      {children}
    </AppConfigContext.Provider>
  );
}

/**
 * Hook to access the current app configuration.
 * Must be called within an {@link AppConfigProvider} ancestor.
 *
 * @returns `{ app_env, is_dev }` from the server's `/api/app/config` endpoint.
 */
export function useAppConfig() {
  return useContext(AppConfigContext);
}
