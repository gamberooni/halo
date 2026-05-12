import {
  createContext,
  useContext,
  useState,
  useCallback,
  useEffect,
  type ReactNode,
} from "react";

export type UserRole = "admin" | "outlet_admin" | "staff";

export interface UserOut {
  id: string;
  email: string;
  role: UserRole;
  employee_id: string | null;
  employee_name: string | null;
  must_change_password: boolean;
  outlet_ids: string[];
}

interface AuthContextType {
  token: string | null;
  user: UserOut | null;
  setToken: (token: string | null, user?: UserOut | null) => void;
  clearToken: () => void;
}

/**
 * Module-level token store. Used by the axios interceptor to read the current
 * JWT without coupling to the React tree. Avoids polluting `window` with
 * mutable auth state that any script on the page could access.
 */
let _authToken: string | null = null;

/** Read the current auth token. Used by the axios interceptor. */
export function getAuthToken(): string | null {
  return _authToken;
}

/**
 * Set the module-level auth token directly.
 * Intended for use in tests only — in production, use `AuthProvider.setToken`.
 * @internal
 */
export function _setAuthTokenForTesting(token: string | null): void {
  _authToken = token;
}

const AUTH_TOKEN_KEY = "halo_auth_token";
const AUTH_USER_KEY = "halo_auth_user";

const AuthContext = createContext<AuthContextType | null>(null);

/**
 * Auth context provider. Stores JWT token and user profile in localStorage
 * and synchronizes them to the module-level `_authToken` for the axios interceptor.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTokenState] = useState<string | null>(() => {
    const stored = localStorage.getItem(AUTH_TOKEN_KEY);
    _authToken = stored;
    return stored;
  });

  const [user, setUserState] = useState<UserOut | null>(() => {
    const stored = localStorage.getItem(AUTH_USER_KEY);
    if (stored) {
      try {
        return JSON.parse(stored) as UserOut;
      } catch (e) {
        console.warn("Failed to parse stored user from localStorage", e);
        return null;
      }
    }
    return null;
  });

  const setToken = useCallback((t: string | null, u?: UserOut | null) => {
    _authToken = t;
    if (t === null) {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      localStorage.removeItem(AUTH_USER_KEY);
      setUserState(null);
    } else {
      localStorage.setItem(AUTH_TOKEN_KEY, t);
    }
    if (u !== undefined) {
      if (u === null) {
        localStorage.removeItem(AUTH_USER_KEY);
      } else {
        localStorage.setItem(AUTH_USER_KEY, JSON.stringify(u));
      }
      setUserState(u ?? null);
    }
    setTokenState(t);
  }, []);

  const clearToken = useCallback(() => {
    _authToken = null;
    localStorage.removeItem(AUTH_TOKEN_KEY);
    localStorage.removeItem(AUTH_USER_KEY);
    setTokenState(null);
    setUserState(null);
  }, []);

  return (
    <AuthContext.Provider value={{ token, user, setToken, clearToken }}>
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Hook to retrieve current auth token, user profile, and setters.
 * Must be called within an {@link AuthProvider} ancestor.
 */
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

/**
 * Conditionally renders children only when the current user has one of
 * the specified roles. Accepts either a single `role` or an array `roles`.
 * Renders `null` otherwise.
 *
 * @param role - A single allowed role.
 * @param roles - Multiple allowed roles.
 */
export function RequireRole({
  role,
  roles,
  children,
}: {
  role?: UserRole;
  roles?: UserRole[];
  children: ReactNode;
}) {
  const { user } = useAuth();
  if (!user) return null;
  if (role && user.role === role) return <>{children}</>;
  if (roles && roles.includes(user.role)) return <>{children}</>;
  return null;
}

/**
 * Fetches fresh user profile from `/api/auth/me` on mount, updating auth context.
 * Designed for use in root layout shells (admin, outlet, staff) to synchronize
 * user state after page refresh or initial load.
 */
export function useRefreshAuth() {
  const { token, setToken } = useAuth();

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    const refresh = async () => {
      try {
        const resp = await fetch("/api/auth/me", {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!cancelled && resp.ok) {
          const user = await resp.json() as UserOut;
          setToken(token, user);
        }
      } catch (err) {
        if (!cancelled) {
          console.error("Failed to refresh auth user data", err);
        }
      }
    };
    refresh();
    return () => { cancelled = true; };
  }, [token, setToken]);
}
