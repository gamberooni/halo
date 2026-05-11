import { useState, useEffect } from "react";
import { toast } from "sonner";
import api from "../../../api/axios-instance";
import { Button } from "../../../components/ui";

export function OptOutSection({ customerId }: { customerId: string }) {
  const [optOuts, setOptOuts] = useState<{ platform: string }[]>([]);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const res = await api.get(`/customers/${customerId}/opt-outs`);
      setOptOuts(res.data);
    } catch {
      toast.error("Failed to load opt-outs");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [customerId]);

  async function clearOptOut(platform: string) {
    try {
      await api.delete(`/customers/${customerId}/opt-out?platform=${platform}`);
      load();
    } catch {
      toast.error("Failed to clear opt-out");
    }
  }

  if (loading) return <p className="text-xs text-gray-400">Loading opt-outs...</p>;
  if (optOuts.length === 0) return <p className="text-xs text-gray-400">No opt-outs</p>;

  return (
    <div>
      <h3 className="text-sm font-semibold mb-2">Opted Out Channels</h3>
      <div className="space-y-1">
        {optOuts.map((oo) => (
          <div key={oo.platform} className="flex items-center justify-between bg-yellow-50 border border-yellow-200 rounded px-3 py-1.5">
            <span className="text-xs font-medium capitalize">{oo.platform}</span>
            <Button variant="outline" size="sm" onClick={() => clearOptOut(oo.platform)}>
              Clear opt-out
            </Button>
          </div>
        ))}
      </div>
    </div>
  );
}
