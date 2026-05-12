import { Button, Dialog } from "../../../components/ui";
import type { Blast } from "./types";

export function SendConfirmDialog({
  sendTarget,
  onClose,
  onConfirm,
}: {
  sendTarget: Blast | null;
  onClose: () => void;
  onConfirm: () => void;
}) {
  return (
    <Dialog open={!!sendTarget} onClose={onClose} title="Send Blast" className="!pt-8">
      {sendTarget && (
        <div className="space-y-4">
          <p className="text-sm">
            Send to <strong>{sendTarget.recipient_count}</strong> recipients on{" "}
            <strong className="capitalize">{sendTarget.platform}</strong>?
          </p>
          <p className="text-xs text-gray-500">
            Type: {sendTarget.message_type}
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={onClose}>Cancel</Button>
            <Button onClick={onConfirm}>Confirm</Button>
          </div>
        </div>
      )}
    </Dialog>
  );
}
