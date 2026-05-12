import type { LucideIcon } from "lucide-react";
import { TableRow, TableCell } from "../../../components/ui";

/**
 * Reusable empty state row for tables. Renders a centered icon + message
 * inside a single full-width `TableCell`, matching the pattern used across
 * all admin list pages.
 */
export default function EmptyState({
  colSpan,
  icon: Icon,
  title,
  description,
}: {
  colSpan: number;
  icon: LucideIcon;
  title: string;
  description?: string;
}) {
  return (
    <TableRow>
      <TableCell colSpan={colSpan} className="py-12 text-center">
        <div className="flex flex-col items-center gap-3 text-muted-foreground">
          <Icon className="size-10 opacity-40" />
          <div>
            <p className="font-medium">{title}</p>
            {description && <p className="text-sm">{description}</p>}
          </div>
        </div>
      </TableCell>
    </TableRow>
  );
}
