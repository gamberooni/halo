// ── shadcn primitives ────────────────────────────────────────────────────────
export { Button, buttonVariants } from "./button";
export {
  Card,
  CardHeader,
  CardFooter,
  CardTitle,
  CardAction,
  CardDescription,
  CardContent,
} from "./card";
export { Badge, badgeVariants } from "./badge";
export {
  Table,
  TableHeader,
  TableBody,
  TableFooter,
  TableHead,
  TableRow,
  TableCell,
  TableCaption,
} from "./table";
export { Input } from "./input";
export { Textarea } from "./textarea";
export { Skeleton } from "./skeleton";
export {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogOverlay,
  AlertDialogPortal,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "./alert-dialog";
export {
  Popover,
  PopoverAnchor,
  PopoverContent,
  PopoverTrigger,
} from "./popover";
export {
  Command,
  CommandDialog,
  CommandInput,
  CommandList,
  CommandEmpty,
  CommandGroup,
  CommandItem,
  CommandShortcut,
} from "./command";
export { Separator } from "./separator";
export {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
} from "./dropdown-menu";

// Native shadcn Sheet sub-components (for pages migrated to native API)
export {
  Sheet as ShadSheet,
  SheetTrigger,
  SheetClose,
  SheetContent,
  SheetHeader,
  SheetFooter,
  SheetTitle,
  SheetDescription,
} from "./sheet";

// Native shadcn Dialog sub-components (for pages migrated to native API)
export {
  Dialog as ShadDialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogOverlay,
  DialogPortal,
  DialogTitle,
  DialogTrigger,
} from "./dialog";

// ── Backward-compatible wrappers (old onClose/title API) ────────────────────
// Pages using <Dialog open onClose title> and <Sheet open onClose title>
// continue to work. Phase 4 removes Toast; phases 3+ remove compat wrappers.
export { Dialog, Sheet, Toast } from "./compat";

// ── Legacy custom components ─────────────────────────────────────────────────
export { MultiSelectFilter } from "./CustomerSearchInput";
