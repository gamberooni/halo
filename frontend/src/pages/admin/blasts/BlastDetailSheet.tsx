import type { CustomerRef } from "../../../types/models";
import {
  Badge, Dialog,
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell,
} from "../../../components/ui";
import type { BlastDetail } from "./types";

export function BlastDetailSheet({
  detail,
  detailLoading,
  customers,
  onClose,
}: {
  detail: BlastDetail | null;
  detailLoading: boolean;
  customers: CustomerRef[];
  onClose: () => void;
}) {
  return (
    <Dialog
      open={!!detail}
      onClose={onClose}
      className="!w-[90vw] !max-w-[90vw] max-h-[85vh]"
    >
      {detailLoading && <p className="text-sm text-gray-400">Loading...</p>}
      {detail && (
        <div className="space-y-4 overflow-y-auto max-h-[75vh] pr-1">
          <div className="bg-muted rounded-md p-3 grid grid-cols-5 gap-2 text-center text-sm">
            <div>
              <div className="font-bold">{detail.analytics_summary.sent_count}</div>
              <div className="text-xs text-muted-foreground">Sent</div>
            </div>
            <div>
              <div className="font-bold">{detail.analytics_summary.delivered_count} ({detail.analytics_summary.delivered_pct}%)</div>
              <div className="text-xs text-muted-foreground">Delivered</div>
            </div>
            <div>
              <div className="font-bold">{detail.analytics_summary.read_count} ({detail.analytics_summary.read_pct}%)</div>
              <div className="text-xs text-muted-foreground">Read</div>
            </div>
            <div>
              <div className="font-bold text-destructive">{detail.analytics_summary.failed_count}</div>
              <div className="text-xs text-muted-foreground">Failed</div>
            </div>
            <div>
              <div className="font-bold text-warning">{detail.analytics_summary.skipped_count}</div>
              <div className="text-xs text-muted-foreground">Skipped</div>
            </div>
          </div>

          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Customer</TableHead>
                <TableHead>Source</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Delivery</TableHead>
                <TableHead>Read</TableHead>
                <TableHead>Error</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {detail.recipients.map((r) => {
                const cust = r.customer_id ? customers.find((c) => c.id === r.customer_id) : null;
                return (
                <TableRow key={r.id}>
                  <TableCell>
                    {cust ? (
                      <div>
                        <div className="text-sm font-medium">{cust.name}</div>
                        <div className="text-xs text-muted-foreground">{cust.phone || cust.email}</div>
                      </div>
                    ) : (
                      <span className="text-xs text-muted-foreground">{r.customer_id || "-"}</span>
                    )}
                  </TableCell>
                  <TableCell>{r.source}</TableCell>
                  <TableCell>
                    <Badge variant={
                      r.status === "sent" ? "success" :
                      r.status === "failed" ? "destructive" :
                      r.status === "skipped" ? "warning" : "default"
                    }>
                      {r.status}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-xs">
                    {r.delivery_status || "-"}
                  </TableCell>
                  <TableCell className="text-xs">
                    {r.read_at ? new Date(r.read_at).toLocaleString() : "-"}
                  </TableCell>
                  <TableCell className="text-xs text-destructive max-w-[120px] truncate">
                    {r.error || "-"}
                  </TableCell>
                </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>
      )}
    </Dialog>
  );
}
