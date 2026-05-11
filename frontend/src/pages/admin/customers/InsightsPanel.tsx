import { useState, useEffect } from "react";
import { toast } from "sonner";
import api from "../../../api/axios-instance";
import { Button } from "../../../components/ui";
import { INSIGHT_CATEGORIES } from "./constants";

export function InsightsPanel({ customerId }: { customerId: string }) {
  const [insights, setInsights] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const res = await api.get(`/customers/${customerId}/insights`);
      setInsights(res.data.insights);
    } catch {
      toast.error("Failed to load insights");
      setInsights(null);
    } finally {
      setLoading(false);
    }
  }

  async function handleRefresh() {
    setRefreshing(true);
    try {
      const res = await api.post(`/customers/${customerId}/insights/refresh`);
      setInsights(res.data.insights);
    } finally {
      setRefreshing(false);
    }
  }

  useEffect(() => { load(); }, [customerId]);

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-900">AI Insights</h3>
        <Button variant="ghost" onClick={handleRefresh} disabled={refreshing} size="sm">
          {refreshing ? "Refreshing..." : "↻ Refresh"}
        </Button>
      </div>
      {loading ? (
        <p className="text-xs text-gray-400">Loading insights...</p>
      ) : insights === null ? (
        <div className="space-y-2">
          <p className="text-xs text-gray-400">No insights yet.</p>
          <Button variant="outline" onClick={handleRefresh} disabled={refreshing} size="sm">
            Generate now
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          {INSIGHT_CATEGORIES.map(({ key, icon, label }) => {
            const value = insights[key];
            if (!value) return null;
            const display = Array.isArray(value) ? (value.length === 0 ? "None noted" : value.join(", ")) : String(value);
            return (
              <div key={key}>
                <p className="text-xs font-medium text-gray-500">{icon} {label}</p>
                <p className="text-sm text-gray-800">{display}</p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
