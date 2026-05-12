import { toast } from "sonner";
import { useState, useEffect, useMemo } from "react";
import Fuse from "fuse.js";
import { MoreHorizontal, UserCircle, Link2 } from "lucide-react";
import api from "../../../api/axios-instance";
import {
  Button, Input, Badge, Sheet, Skeleton, Separator,
  Table, TableHeader, TableBody, TableRow, TableHead, TableCell, TableCaption,
  DropdownMenu, DropdownMenuTrigger, DropdownMenuContent,
  DropdownMenuItem, DropdownMenuSeparator,
} from "../../../components/ui";
import { extractApiError } from "../../../lib/utils";
import { FUSE_THRESHOLD } from "../../../lib/constants";
import type { Customer } from "./types";
import { CustomerChatHistorySheet } from "./CustomerChatHistorySheet";
import { OptOutSection } from "./OptOutSection";
import { InsightsPanel } from "./InsightsPanel";
import { NotesPanel } from "./NotesPanel";
import { PreferredChannelSection } from "./PreferredChannelSection";
import { LinkedAccountsSection } from "./LinkedAccountsSection";
import { MergeDialog } from "./MergeDialog";
import { SuggestedMergesDialog } from "./SuggestedMergesDialog";

export default function CustomersPage({ outletId }: { outletId?: string } = {}) {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [showLinkedFilter, setShowLinkedFilter] = useState<"all" | "primary" | "aliases">("all");
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null);
  const [chatHistoryCustomer, setChatHistoryCustomer] = useState<Customer | null>(null);
  const [showMergeDialog, setShowMergeDialog] = useState(false);
  const [showSuggestedMerges, setShowSuggestedMerges] = useState(false);
  const [linkedRefreshKey, setLinkedRefreshKey] = useState(0);

  const [editingProfile, setEditingProfile] = useState(false);
  const [editName, setEditName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editPhone, setEditPhone] = useState("");
  const [editProfileError, setEditProfileError] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);

  const fuse = useMemo(
    () => new Fuse(customers, { keys: ["name", "email", "phone"], threshold: FUSE_THRESHOLD }),
    [customers],
  );

  const filteredCustomers = useMemo(() => {
    let result = searchQuery ? fuse.search(searchQuery).map((r) => r.item) : customers;
    if (showLinkedFilter === "primary") {
      result = result.filter((c) => !c.linked_to);
    } else if (showLinkedFilter === "aliases") {
      result = result.filter((c) => !!c.linked_to);
    }
    return result;
  }, [customers, searchQuery, showLinkedFilter, fuse]);

  async function fetchCustomers() {
    setIsLoading(true);
    try {
      const url = outletId ? `/outlets/${outletId}/customers` : "/customers";
      const params = outletId ? {} : { include_inactive: true };
      const res = await api.get(url, { params });
      setCustomers(res.data);
    } catch {
      toast.error("Failed to load customers");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => { fetchCustomers(); }, [outletId]);

  async function toggleActive(cust: Customer) {
    if (cust.is_active) {
      await api.delete(`/customers/${cust.id}`);
    } else {
      await api.post(`/customers/${cust.id}/reactivate`);
    }
    fetchCustomers();
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Customers</h1>
        <Button variant="outline" size="sm" onClick={() => setShowSuggestedMerges(true)}>
          <Link2 className="size-4 mr-2" />
          Suggested Merges
        </Button>
      </div>
      <div className="mb-4 flex gap-2">
        <div className="flex-1">
          <Input
            placeholder="Search by name, email, or phone..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>
        <select
          className="rounded-md border border-gray-300 px-3 py-2 text-sm bg-white"
          value={showLinkedFilter}
          onChange={(e) => setShowLinkedFilter(e.target.value as "all" | "primary" | "aliases")}
        >
          <option value="all">Show All</option>
          <option value="primary">Primary Only</option>
          <option value="aliases">Aliases Only</option>
        </select>
      </div>
      <Table>
        <TableCaption className="sr-only">A list of customers.</TableCaption>
        <TableHeader>
          <TableRow>
            <TableHead className="w-[200px]">Name</TableHead>
            <TableHead className="w-[260px]">Email</TableHead>
            <TableHead className="w-[140px]">Phone</TableHead>
            <TableHead className="w-[90px]">Status</TableHead>
            <TableHead className="w-[70px]"><span className="sr-only">Actions</span></TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {isLoading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <TableRow key={`sk-${i}`}>
                <TableCell><Skeleton className="h-5 w-28" /></TableCell>
                <TableCell><Skeleton className="h-5 w-48" /></TableCell>
                <TableCell><Skeleton className="h-5 w-24" /></TableCell>
                <TableCell><Skeleton className="h-5 w-16" /></TableCell>
                <TableCell><Skeleton className="h-8 w-8 rounded-md" /></TableCell>
              </TableRow>
            ))
          ) : filteredCustomers.length === 0 ? (
            <TableRow>
              <TableCell colSpan={5} className="py-12 text-center">
                <div className="flex flex-col items-center gap-3 text-muted-foreground">
                  <UserCircle className="size-10 opacity-40" />
                  <div>
                    <p className="font-medium">No customers found</p>
                    <p className="text-sm">Customers appear here after their first booking or chat</p>
                  </div>
                </div>
              </TableCell>
            </TableRow>
          ) : (
            filteredCustomers.map((cust) => (
              <TableRow key={cust.id} onClick={() => setSelectedCustomer(cust)} className="cursor-pointer">
                <TableCell className="font-medium">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="truncate">{cust.name}</span>
                    {cust.linked_to && (
                      <Badge variant="outline" className="shrink-0 text-xs text-blue-600 border-blue-300">
                        ↳ {cust.linked_to.name}
                      </Badge>
                    )}
                  </div>
                </TableCell>
                <TableCell className="truncate max-w-[260px]">{cust.email}</TableCell>
                <TableCell>{cust.phone || "—"}</TableCell>
                <TableCell>
                  <Badge variant={cust.is_active ? "success" : "destructive"}>
                    {cust.is_active ? "Active" : "Inactive"}
                  </Badge>
                </TableCell>
                <TableCell>
                  <div onClick={(e) => e.stopPropagation()}>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" className="size-8">
                          <MoreHorizontal className="size-4" />
                          <span className="sr-only">Actions</span>
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onClick={() => setChatHistoryCustomer(cust)}>
                          View History
                        </DropdownMenuItem>
                        <DropdownMenuItem onClick={() => setSelectedCustomer(cust)}>
                          View Details
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        {cust.is_active ? (
                          <DropdownMenuItem
                            variant="destructive"
                            onClick={() => toggleActive(cust)}
                          >
                            Deactivate
                          </DropdownMenuItem>
                        ) : (
                          <DropdownMenuItem onClick={() => toggleActive(cust)}>
                            Reactivate
                          </DropdownMenuItem>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </TableCell>
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>

      <Sheet
        open={!!selectedCustomer}
        onClose={() => setSelectedCustomer(null)}
        title={selectedCustomer?.name ?? "Customer Details"}
      >
        {selectedCustomer && (
          <div className="space-y-6">
            <div>
              {editingProfile ? (
                <div className="flex flex-col gap-3">
                  {editProfileError && (
                    <p className="text-sm text-destructive">{editProfileError}</p>
                  )}
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1">Name</label>
                    <Input
                      value={editName}
                      onChange={(e) => setEditName(e.target.value)}
                      placeholder="Name"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1">Email</label>
                    <Input
                      value={editEmail}
                      onChange={(e) => setEditEmail(e.target.value)}
                      placeholder="Email"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1">Phone</label>
                    <Input
                      value={editPhone}
                      onChange={(e) => setEditPhone(e.target.value)}
                      placeholder="Phone"
                    />
                  </div>
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      onClick={async () => {
                        if (!selectedCustomer) return;
                        setSavingProfile(true);
                        setEditProfileError("");
                        try {
                          const res = await api.patch(`/customers/${selectedCustomer.id}`, {
                            name: editName,
                            email: editEmail,
                            phone: editPhone || null,
                          });
                          setSelectedCustomer(res.data);
                          setEditingProfile(false);
                          fetchCustomers();
                        } catch (err: unknown) {
                          const msg = extractApiError(err, "Failed to save");
                          setEditProfileError(msg);
                        } finally {
                          setSavingProfile(false);
                        }
                      }}
                      disabled={savingProfile}
                    >
                      {savingProfile ? "Saving..." : "Save"}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setEditingProfile(false)}
                    >
                      Cancel
                    </Button>
                  </div>
                </div>
              ) : (
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <h2 className="text-lg font-semibold">{selectedCustomer.name}</h2>
                    <Badge variant={selectedCustomer.is_active ? "success" : "destructive"}>
                      {selectedCustomer.is_active ? "Active" : "Inactive"}
                    </Badge>
                    {!selectedCustomer.linked_to && (
                      <Badge variant="outline" className="text-blue-600 border-blue-300">Primary</Badge>
                    )}
                    <Button
                      variant="outline"
                      size="sm"
                      className="ml-auto text-xs h-7 px-2"
                      onClick={() => setChatHistoryCustomer(selectedCustomer)}
                    >
                      Chat History
                    </Button>
                  </div>
                  <p className="text-sm text-gray-600">{selectedCustomer.email}</p>
                  {selectedCustomer.phone && (
                    <p className="text-sm text-gray-600">{selectedCustomer.phone}</p>
                  )}
                  <Button
                    variant="ghost"
                    size="sm"
                    className="mt-1"
                    onClick={() => {
                      setEditName(selectedCustomer.name);
                      setEditEmail(selectedCustomer.email);
                      setEditPhone(selectedCustomer.phone || "");
                      setEditProfileError("");
                      setEditingProfile(true);
                    }}
                  >
                    ✎ Edit
                  </Button>
                </div>
              )}
              {selectedCustomer.linked_to && (
                <div className="mt-2 flex items-center gap-1 text-sm text-blue-600 bg-blue-50 rounded-md px-2 py-1 w-fit">
                  <Link2 className="size-3" />
                  Linked to {selectedCustomer.linked_to.name}
                </div>
              )}
            </div>

            {(selectedCustomer.whatsapp_id || selectedCustomer.messenger_id || selectedCustomer.instagram_id) && (
              <>
                <Separator />
                <div>
                  <h3 className="text-sm font-semibold text-gray-900 mb-2">Platform Identities</h3>
                  <div className="space-y-1.5">
                    {selectedCustomer.whatsapp_id && (
                      <div className="flex items-center gap-2 text-sm">
                        <span className="inline-flex items-center rounded-full bg-green-50 px-2 py-0.5 text-xs font-medium text-green-700 border border-green-200">WhatsApp</span>
                        <span className="text-muted-foreground text-xs font-mono">{selectedCustomer.whatsapp_id}</span>
                      </div>
                    )}
                    {selectedCustomer.messenger_id && (
                      <div className="flex items-center gap-2 text-sm">
                        <span className="inline-flex items-center rounded-full bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700 border border-blue-200">Messenger</span>
                        <span className="text-muted-foreground text-xs font-mono">{selectedCustomer.messenger_id}</span>
                      </div>
                    )}
                    {selectedCustomer.instagram_id && (
                      <div className="flex items-center gap-2 text-sm">
                        <span className="inline-flex items-center rounded-full bg-pink-50 px-2 py-0.5 text-xs font-medium text-pink-700 border border-pink-200">Instagram</span>
                        <span className="text-muted-foreground text-xs font-mono">{selectedCustomer.instagram_id}</span>
                      </div>
                    )}
                  </div>
                </div>
              </>
            )}

            <Separator />

            <PreferredChannelSection
              customer={selectedCustomer}
              onCustomerUpdate={(updated) => {
                setSelectedCustomer(updated);
              }}
            />

            <Separator />

            <LinkedAccountsSection
              customer={selectedCustomer}
              refreshKey={linkedRefreshKey}
              onRefresh={() => {
                fetchCustomers();
              }}
            />

            <Button
              variant="outline"
              className="w-full"
              size="sm"
              onClick={() => setShowMergeDialog(true)}
            >
              <Link2 className="size-4 mr-2" />
              Link Another Account
            </Button>

            <Separator />

            <OptOutSection customerId={selectedCustomer.id} />

            <Separator />

            <InsightsPanel customerId={selectedCustomer.id} />

            <Separator />

            <NotesPanel customerId={selectedCustomer.id} />

            {selectedCustomer.is_active ? (
              <>
                <Separator />
                <Button
                  variant="destructive"
                  className="w-full"
                      onClick={async () => {
                        await api.delete(`/customers/${selectedCustomer.id}`);
                        setSelectedCustomer(null);
                        await fetchCustomers();
                  }}
                >
                  Deactivate Customer
                </Button>
              </>
            ) : (
              <>
                <Separator />
                <Button
                  variant="outline"
                  className="w-full"
                    onClick={async () => {
                        await api.post(`/customers/${selectedCustomer.id}/reactivate`);
                        const updated = { ...selectedCustomer, is_active: true };
                        setSelectedCustomer(updated);
                        await fetchCustomers();
                  }}
                >
                  Reactivate Customer
                </Button>
              </>
            )}
          </div>
        )}
      </Sheet>

      {chatHistoryCustomer && (
        <CustomerChatHistorySheet
          customer={chatHistoryCustomer}
          onClose={() => setChatHistoryCustomer(null)}
        />
      )}

      {showMergeDialog && selectedCustomer && (
        <MergeDialog
          customer={selectedCustomer}
          onRefresh={() => {
            fetchCustomers();
            setLinkedRefreshKey((k) => k + 1);
          }}
          onClose={() => setShowMergeDialog(false)}
        />
      )}

      {showSuggestedMerges && (
        <SuggestedMergesDialog
          onClose={() => setShowSuggestedMerges(false)}
          onRefresh={() => {
            fetchCustomers();
            setLinkedRefreshKey((k) => k + 1);
          }}
        />
      )}
    </div>
  );
}
