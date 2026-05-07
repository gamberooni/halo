/**
 * compat.tsx — backward-compatible wrappers around shadcn primitives.
 *
 * Pages still using the old hand-rolled API:
 *   <Dialog open={x} onClose={fn} title="T">children</Dialog>
 *   <Sheet  open={x} onClose={fn} title="T">children</Sheet>
 *   <Toast  message="m" onDismiss={fn} />
 *
 * These wrappers accept the old props and delegate to the real shadcn
 * components, so existing call-sites compile without modification.
 * Individual pages will migrate to the native API incrementally.
 */

import { type ReactNode } from "react";
import {
  Dialog as ShadDialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "./dialog";
import {
  Sheet as ShadSheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "./sheet";

// ── Dialog ──────────────────────────────────────────────────────────────────

interface LegacyDialogProps {
  open: boolean;
  /** Legacy: called when dialog closes. Use onOpenChange for native API. */
  onClose?: () => void;
  /** Legacy: rendered as DialogTitle. Omit when using DialogContent directly. */
  title?: string;
  children: ReactNode;
  /** Optional extra width class, e.g. "max-w-2xl" */
  className?: string;
  /** Native shadcn API — takes precedence over onClose */
  onOpenChange?: (open: boolean) => void;
}

export function Dialog({ open, onClose, onOpenChange, title, children, className }: LegacyDialogProps) {
  const handleChange = (v: boolean) => {
    if (onOpenChange) { onOpenChange(v); return; }
    if (!v && onClose) onClose();
  };
  // If using native API (no title / no onClose), render children directly in DialogContent
  if (!title && !onClose) {
    return (
      <ShadDialog open={open} onOpenChange={handleChange}>
        {children}
      </ShadDialog>
    );
  }
  return (
    <ShadDialog open={open} onOpenChange={handleChange}>
      <DialogContent className={className}>
        {title && (
          <DialogHeader>
            <DialogTitle>{title}</DialogTitle>
          </DialogHeader>
        )}
        {children}
      </DialogContent>
    </ShadDialog>
  );
}

// ── Sheet ────────────────────────────────────────────────────────────────────

interface LegacySheetProps {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  className?: string;
}

export function Sheet({ open, onClose, title, children, className }: LegacySheetProps) {
  return (
    <ShadSheet open={open} onOpenChange={(v) => { if (!v) onClose(); }}>
      <SheetContent className={className ?? "w-full max-w-lg overflow-y-auto"}>
        <SheetHeader>
          <SheetTitle>{title}</SheetTitle>
        </SheetHeader>
        <div className="px-5 pb-5 flex flex-col gap-4">
          {children}
        </div>
      </SheetContent>
    </ShadSheet>
  );
}

// ── Toast ────────────────────────────────────────────────────────────────────
// Sonner is used globally (via <Toaster> in AdminLayout).
// Pages that still render the old <Toast> component will keep working because
// this no-op component just ignores the props after sonner is fully wired up.
// Phase 4 will remove all <Toast> usages; until then this prevents TS errors.

interface LegacyToastProps {
  message: string;
  onDismiss: () => void;
}

/** @deprecated Use sonner toast() instead. Kept for incremental migration. */
export function Toast({ message, onDismiss }: LegacyToastProps) {
  return (
    <div className="fixed bottom-4 right-4 z-50 bg-gray-900 text-white px-4 py-3 rounded-lg shadow-lg flex items-center gap-3">
      <span className="text-sm">{message}</span>
      <button onClick={onDismiss} className="text-gray-300 hover:text-white">&times;</button>
    </div>
  );
}
