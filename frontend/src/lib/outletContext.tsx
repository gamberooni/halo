import { createContext, useContext, useState, useEffect, useMemo, useCallback, type ReactNode } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import api from "../api/axios-instance";
import { useAuth } from "./auth";

interface OutletEntry {
  id: string;
  name: string;
  address: string | null;
}

interface OutletContextType {
  selectedOutletId: string | null;
  selectedOutletName: string | null;
  outletList: OutletEntry[];
  setSelectedOutletId: (id: string) => void;
}

const OutletContext = createContext<OutletContextType | null>(null);

function lastVisitedKey(userId: string): string {
  return `halo_last_outlet_${userId}`;
}

export function OutletProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [selectedOutletId, setSelectedOutletIdState] = useState<string | null>(() => {
    // 1. Admin "Enter outlet view →" button sets a one-shot sessionStorage override
    const override = sessionStorage.getItem("admin_outlet_override");
    if (override) {
      sessionStorage.removeItem("admin_outlet_override");
      return override;
    }
    // 2. Restore last-visited outlet for this user (persisted across sessions)
    if (user?.id) {
      const last = localStorage.getItem(lastVisitedKey(user.id));
      if (last && user.outlet_ids?.includes(last)) return last;
      // Admin has no outlet_ids restriction — restore any saved outlet
      if (last && user.role === "admin") return last;
    }
    // 3. Fall back to first assigned outlet
    return user?.outlet_ids?.[0] ?? null;
  });

  // Wrap setter to also persist to localStorage
  const setSelectedOutletId = useCallback((id: string) => {
    setSelectedOutletIdState(id);
    if (user?.id) {
      localStorage.setItem(lastVisitedKey(user.id), id);
    }
  }, [user?.id]);

  const [outletList, setOutletList] = useState<OutletEntry[]>([]);

  useEffect(() => {
    api.get("/outlets", { params: { include_inactive: false } })
      .then((r) => setOutletList(r.data ?? []))
      .catch((err) => console.warn("Failed to fetch outlets", err));
  }, []);

  useEffect(() => {
    if (!selectedOutletId && user?.outlet_ids?.length) {
      setSelectedOutletId(user.outlet_ids[0]);
    }
  }, [user?.outlet_ids, selectedOutletId, setSelectedOutletId]);

  useEffect(() => {
    if (
      user?.role === "admin" &&
      !selectedOutletId &&
      location.pathname !== "/outlet/select"
    ) {
      navigate("/outlet/select", { replace: true });
    }
  }, [user?.role, selectedOutletId, location.pathname, navigate]);

  const selectedOutletName =
    outletList.find((o) => o.id === selectedOutletId)?.name ?? null;

  const contextValue = useMemo(
    () => ({ selectedOutletId, selectedOutletName, outletList, setSelectedOutletId }),
    [selectedOutletId, selectedOutletName, outletList, setSelectedOutletId],
  );

  return (
    <OutletContext.Provider value={contextValue}>
      {children}
    </OutletContext.Provider>
  );
}

/**
 * Hook to access the outlet context. Must be used within an {@link OutletProvider}.
 */
export function useOutlet() {
  const ctx = useContext(OutletContext);
  if (!ctx) throw new Error("useOutlet must be used within OutletProvider");
  return ctx;
}
