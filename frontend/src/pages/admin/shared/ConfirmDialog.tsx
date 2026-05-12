import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../../../components/ui";

export interface ConfirmState {
  open: boolean;
  message: string;
  onConfirm: () => void;
}

/**
 * Reusable confirmation dialog backed by the `ConfirmState` shape used
 * throughout admin pages. Pass `confirmState` and `setConfirmState` directly
 * from `useState<ConfirmState>`.
 */
export default function ConfirmDialog({
  confirmState,
  setConfirmState,
}: {
  confirmState: ConfirmState;
  setConfirmState: React.Dispatch<React.SetStateAction<ConfirmState>>;
}) {
  return (
    <AlertDialog
      open={confirmState.open}
      onOpenChange={(v) => !v && setConfirmState((s) => ({ ...s, open: false }))}
    >
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Confirm Action</AlertDialogTitle>
          <AlertDialogDescription>{confirmState.message}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={() => {
              confirmState.onConfirm();
              setConfirmState((s) => ({ ...s, open: false }));
            }}
          >
            Confirm
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
