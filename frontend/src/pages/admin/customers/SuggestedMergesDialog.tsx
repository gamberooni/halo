import { useState, useEffect } from "react";
import { toast } from "sonner";
import api from "../../../api/axios-instance";
import {
  Button,
  Dialog,
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
} from "../../../components/ui";
import type { MergeSuggestion } from "./types";

export function SuggestedMergesDialog({ onClose, onRefresh }: { onClose: () => void; onRefresh: () => void }) {
  const [suggestions, setSuggestions] = useState<MergeSuggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<{ added: number } | null>(null);

  async function load() {
    setLoading(true);
    try {
      const res = await api.get("/customers/merge/suggestions");
      setSuggestions(res.data);
    } catch {
      toast.error("Failed to load merge suggestions");
      setSuggestions([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function handleScan() {
    setScanning(true);
    setError(null);
    setScanResult(null);
    try {
      const res = await api.post("/customers/merge/scan");
      setScanResult(res.data);
      await load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Scan failed";
      setError(msg);
    } finally {
      setScanning(false);
    }
  }

  async function handleAccept(primaryId: string, linkedId: string) {
    setError(null);
    try {
      await api.post("/customers/merge/execute", { primary_id: primaryId, linked_id: linkedId });
      toast.success("Merge completed");
      load();
      onRefresh();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to merge";
      setError(msg);
    }
  }

  async function handleDismiss(suggestionId: string, permanently: boolean) {
    try {
      await api.post(`/customers/merge/suggestions/${suggestionId}/dismiss`, { permanently });
      setSuggestions((prev) => prev.filter((x) => x.id !== suggestionId));
      toast.success(permanently ? "Suggestion permanently dismissed" : "Suggestion skipped for this scan");
    } catch {
      toast.error("Failed to dismiss suggestion");
    }
  }

  return (
    <Dialog open={true} onClose={onClose} title="Suggested Merges" className="sm:max-w-2xl max-h-[85vh] flex flex-col overflow-hidden">
      <div className="flex flex-col min-h-0 gap-3">
        {/* Fixed header controls */}
        <div className="flex items-center justify-between gap-3 shrink-0">
          <p className="text-xs text-gray-500">
            Scan for shared phone numbers, platform IDs, or matching names.
          </p>
          <Button size="sm" variant="outline" onClick={handleScan} disabled={scanning || loading} className="shrink-0">
            {scanning ? "Scanning…" : "Scan Now"}
          </Button>
        </div>

        {scanResult !== null && (
          <div className="rounded-md bg-green-50 border border-green-200 px-3 py-2 text-sm text-green-700 shrink-0">
            Scan complete — {scanResult.added === 0 ? "no new duplicates found" : `${scanResult.added} new suggestion${scanResult.added === 1 ? "" : "s"} added`}
          </div>
        )}

        {error && (
          <div className="rounded-md bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700 shrink-0">
            {error}
          </div>
        )}

        {/* Scrollable suggestion list */}
        <div className="overflow-y-auto min-h-0 flex flex-col gap-2 pr-1">
          {loading && <p className="text-sm text-gray-400 py-2">Loading suggestions…</p>}

          {!loading && suggestions.length === 0 && (
            <p className="text-sm text-gray-400 py-2">
              No active suggestions. Click <strong>Scan Now</strong> to detect potential duplicates.
            </p>
          )}

          {suggestions.map((s) => (
            <div key={s.id} className="border rounded-md p-3 shrink-0">
              <div className="grid grid-cols-2 gap-2 mb-2">
                {s.primary_profile && (
                  <div className="bg-blue-50 rounded p-2">
                    <p className="text-xs font-semibold text-blue-600 mb-0.5">Customer A</p>
                    <p className="text-sm font-medium leading-tight">{s.primary_profile.name}</p>
                    <p className="text-xs text-gray-500">{s.primary_profile.email}</p>
                    {s.primary_profile.phone && <p className="text-xs text-gray-400">{s.primary_profile.phone}</p>}
                  </div>
                )}
                {s.suspected_profile && (
                  <div className="bg-orange-50 rounded p-2">
                    <p className="text-xs font-semibold text-orange-600 mb-0.5">Customer B</p>
                    <p className="text-sm font-medium leading-tight">{s.suspected_profile.name}</p>
                    <p className="text-xs text-gray-500">{s.suspected_profile.email}</p>
                    {s.suspected_profile.phone && <p className="text-xs text-gray-400">{s.suspected_profile.phone}</p>}
                  </div>
                )}
              </div>
              <div className="flex items-center justify-between">
                <p className="text-xs text-gray-400 capitalize">{s.source.replace(/-/g, " ")} • {new Date(s.created_at).toLocaleDateString()}</p>
                <div className="flex gap-1.5">
                  <Button size="sm" onClick={() => handleAccept(s.customer_id, s.suspected_customer_id)}>
                    Accept
                  </Button>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="outline" size="sm">Ignore ▾</Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem onClick={() => handleDismiss(s.id, false)}>
                        Skip this scan
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem className="text-red-600" onClick={() => handleDismiss(s.id, true)}>
                        Dismiss permanently
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </Dialog>
  );
}
