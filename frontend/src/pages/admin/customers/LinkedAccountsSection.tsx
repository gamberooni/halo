import { useState, useEffect } from "react";
import { toast } from "sonner";
import { Unlink } from "lucide-react";
import api from "../../../api/axios-instance";
import {
  Button,
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../../../components/ui";
import { extractApiError } from "../../../lib/utils";
import type { Customer, LinkedTo } from "./types";

export function LinkedAccountsSection({ customer, refreshKey, onRefresh }: { customer: Customer; refreshKey: number; onRefresh: () => void }) {
  const [linkedCustomers, setLinkedCustomers] = useState<(Customer & { linked_to?: LinkedTo | null })[]>([]);
  const [loading, setLoading] = useState(true);
  const [unlinkTarget, setUnlinkTarget] = useState<(Customer & { linked_to?: LinkedTo | null }) | null>(null);

  async function loadLinked() {
    setLoading(true);
    try {
      const res = await api.get(`/customers/${customer.id}/linked`);
      setLinkedCustomers(res.data);
    } catch {
      toast.error("Failed to load linked accounts");
      setLinkedCustomers([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadLinked(); }, [customer.id, refreshKey]);

  async function handleUnlink(linkedId: string) {
    try {
      await api.delete(`/customers/merge/${linkedId}`);
      toast.success("Customer unlinked");
      loadLinked();
      onRefresh();
    } catch (err: unknown) {
      const msg = extractApiError(err, "Failed to unlink");
      toast.error(msg);
    }
  }

  if (loading) return <p className="text-xs text-gray-400">Loading linked accounts...</p>;

  return (
    <div>
      <h3 className="text-sm font-semibold text-gray-900 mb-3">Linked Accounts</h3>
      {linkedCustomers.length === 0 ? (
        <p className="text-xs text-gray-400">No linked accounts</p>
      ) : (
        <div className="space-y-2">
          {linkedCustomers.map((linked) => (
            <div key={linked.id} className="flex items-center justify-between bg-blue-50 border border-blue-200 rounded px-3 py-2">
              <div>
                <div className="flex items-center gap-1.5">
                  <p className="text-sm font-medium">{linked.name}</p>
                  {!linked.linked_to && (
                    <span className="text-xs font-medium text-blue-600 bg-blue-100 border border-blue-200 rounded px-1.5 py-0.5 leading-none">Primary</span>
                  )}
                </div>
                <p className="text-xs text-gray-500">{linked.email}</p>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setUnlinkTarget(linked)}
                title="Unlink"
              >
                <Unlink className="size-4 text-red-500" />
              </Button>
            </div>
          ))}
        </div>
      )}
      <AlertDialog open={!!unlinkTarget} onOpenChange={(v) => !v && setUnlinkTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Unlink Customer</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to unlink <strong>{unlinkTarget?.name}</strong> ({unlinkTarget?.email})? They will become an independent customer again.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                if (unlinkTarget) handleUnlink(unlinkTarget.id);
                setUnlinkTarget(null);
              }}
            >
              Unlink
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
