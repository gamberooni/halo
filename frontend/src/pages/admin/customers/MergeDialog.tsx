import { useState } from "react";
import { toast } from "sonner";
import api from "../../../api/axios-instance";
import { Button, Input, Dialog } from "../../../components/ui";
import type { Customer, MergePreview } from "./types";

export function MergeDialog({
  customer,
  onRefresh,
  onClose,
}: {
  customer: Customer;
  onRefresh: () => void;
  onClose: () => void;
}) {
  const [step, setStep] = useState<"select" | "preview">("select");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<Customer[]>([]);
  const [searching, setSearching] = useState(false);
  const [targetCustomer, setTargetCustomer] = useState<Customer | null>(null);
  const [preview, setPreview] = useState<MergePreview | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(query: string) {
    setSearchQuery(query);
    if (query.length < 2) {
      setSearchResults([]);
      return;
    }
    setSearching(true);
    try {
      const res = await api.get("/customers", { params: { search: query } });
      setSearchResults(res.data.filter((c: Customer) => c.id !== customer.id));
    } catch {
      toast.error("Search failed");
      setSearchResults([]);
    } finally {
      setSearching(false);
    }
  }

  async function handleSelectTarget(cust: Customer) {
    setTargetCustomer(cust);
    setLoading(true);
    setError(null);
    try {
      const res = await api.post("/customers/merge/preview", {
        primary_id: customer.id,
        linked_id: cust.id,
      });
      setPreview(res.data);
      setStep("preview");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to load preview";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleExecute() {
    if (!targetCustomer) return;
    setLoading(true);
    setError(null);
    try {
      await api.post("/customers/merge/execute", {
        primary_id: customer.id,
        linked_id: targetCustomer.id,
      });
      toast.success(`Linked ${targetCustomer.name} to ${customer.name}`);
      onRefresh();
      onClose();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: { message?: string } } } })?.response?.data?.detail?.message ?? "Failed to merge";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Dialog open={true} onClose={onClose} title="Link Account">
      {step === "select" ? (
        <div className="space-y-4">
          <Input
            placeholder="Search by name, email, or phone..."
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
          />
          {searching && <p className="text-sm text-gray-400">Searching...</p>}
          {error && <p className="text-sm text-red-500">{error}</p>}
          {searchResults.length > 0 && (
            <div className="space-y-1 max-h-64 overflow-y-auto border rounded-md">
              {searchResults.map((c) => (
                <button
                  key={c.id}
                  className="w-full text-left px-3 py-2 hover:bg-gray-50 flex items-center justify-between"
                  onClick={() => handleSelectTarget(c)}
                  disabled={loading}
                >
                  <div>
                    <p className="text-sm font-medium">{c.name}</p>
                    <p className="text-xs text-gray-500">{c.email}</p>
                  </div>
                  <span className="text-xs text-blue-500">Select →</span>
                </button>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          <p className="text-sm font-semibold text-gray-900">Merge Preview</p>
          {preview && (
            <>
              <div className="grid grid-cols-2 gap-4">
                <div className="border rounded-md p-3 bg-blue-50">
                  <p className="text-xs font-semibold text-blue-600 mb-1">Primary (kept)</p>
                  <p className="text-sm font-medium">{preview.primary.name}</p>
                  <p className="text-xs text-gray-500">{preview.primary.email}</p>
                  <p className="text-xs text-gray-500">{preview.primary.phone || "—"}</p>
                </div>
                <div className="border rounded-md p-3 bg-gray-50">
                  <p className="text-xs font-semibold text-gray-600 mb-1">Linked (alias)</p>
                  <p className="text-sm font-medium">{preview.linked.name}</p>
                  <p className="text-xs text-gray-500">{preview.linked.email}</p>
                  <p className="text-xs text-gray-500">{preview.linked.phone || "—"}</p>
                </div>
              </div>
              <div className="bg-gray-50 rounded-md p-3 text-sm space-y-1">
                <p className="font-semibold mb-2">Combined Totals</p>
                <p>Appointments: {preview.appointments}</p>
                <p>Conversations: {preview.conversations}</p>
                <p>Notes: {preview.notes}</p>
                <p>Blasts: {preview.blasts}</p>
              </div>
            </>
          )}
          {error && (
            <div className="rounded-md bg-red-50 border border-red-200 p-3 text-sm text-red-700">
              {error}
            </div>
          )}
          <div className="flex gap-2 justify-between pt-2">
            <Button variant="outline" onClick={() => setStep("select")} disabled={loading}>
              Back
            </Button>
            <Button onClick={handleExecute} disabled={loading}>
              {loading ? "Linking..." : "Confirm Link"}
            </Button>
          </div>
        </div>
      )}
    </Dialog>
  );
}
