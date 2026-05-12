import { TableRow, TableCell, Skeleton } from "../../../components/ui";

/**
 * Renders N skeleton placeholder rows for table loading states, matching the
 * `Array.from({ length: 5 }).map(...)` pattern used across all admin list pages.
 */
export default function TableSkeletonRows({
  count = 5,
  colSpan,
}: {
  count?: number;
  colSpan: number;
}) {
  return (
    <>
      {Array.from({ length: count }).map((_, i) => (
        <TableRow key={i}>
          <TableCell colSpan={colSpan}>
            <Skeleton className="h-10 w-full" />
          </TableCell>
        </TableRow>
      ))}
    </>
  );
}
