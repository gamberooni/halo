import { useState, useEffect, type FormEvent } from "react";
import { MoreHorizontal } from "lucide-react";
import api from "../../../api/axios-instance";
import {
  Button,
  Input,
  Sheet,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "../../../components/ui";

// ─── Types ────────────────────────────────────────────────────────────────────

export interface MetaConfig {
  id: string;
  event_type: string;
  template_name: string;
  language_code: string;
  is_active: boolean;
  updated_by: string | null;
  updated_at: string | null;
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

export const META_EVENT_LABELS: Record<string, string> = {
  booking_confirmation: "Booking Confirmation",
  booking_cancellation: "Booking Cancellation",
  appointment_updated: "Appointment Updated",
  appointment_reminder: "Appointment Reminder",
  re_engagement: "Re-Engagement",
};

// ─── Component ────────────────────────────────────────────────────────────────

export function MetaConfigTab() {
  const [configs, setConfigs] = useState<MetaConfig[]>([]);
  const [editTarget, setEditTarget] = useState<MetaConfig | null>(null);
  const [templateName, setTemplateName] = useState("");
  const [languageCode, setLanguageCode] = useState("en_US");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");

  async function fetchConfigs() {
    const res = await api.get<MetaConfig[]>("/admin/templates/meta");
    setConfigs(res.data);
  }

  useEffect(() => {
    fetchConfigs();
  }, []);

  function openEdit(cfg: MetaConfig) {
    setEditTarget(cfg);
    setTemplateName(cfg.template_name);
    setLanguageCode(cfg.language_code);
    setSaveError("");
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    if (!editTarget) return;
    setSaving(true);
    setSaveError("");
    try {
      await api.put(`/admin/templates/meta/${editTarget.event_type}`, {
        template_name: templateName,
        language_code: languageCode,
      });
      setEditTarget(null);
      await fetchConfigs();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail ?? "Save failed";
      setSaveError(msg);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-gray-500">
        Map each notification event to a WhatsApp Business template name. When a{" "}
        <code className="bg-gray-100 px-1 rounded text-xs">waba_id</code> is
        configured the API will validate the template against the Meta Graph API
        before saving.
      </p>

      {configs.length === 0 ? (
        <p className="text-sm text-gray-400">No configs found.</p>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Event</TableHead>
              <TableHead>Template Name</TableHead>
              <TableHead>Language</TableHead>
              <TableHead></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {configs.map((cfg) => (
              <TableRow key={cfg.id}>
                <TableCell className="font-medium">
                  {META_EVENT_LABELS[cfg.event_type] ?? cfg.event_type}
                </TableCell>
                <TableCell>
                  <code className="bg-gray-100 px-1.5 py-0.5 rounded text-xs">
                    {cfg.template_name}
                  </code>
                </TableCell>
                <TableCell className="text-gray-500 text-xs">
                  {cfg.language_code}
                </TableCell>
                <TableCell>
                  <Button variant="ghost" size="icon" className="size-8" onClick={() => openEdit(cfg)}>
                    <MoreHorizontal className="size-4" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}

      {/* Edit sheet */}
      <Sheet
        open={!!editTarget}
        onClose={() => setEditTarget(null)}
        title={
          editTarget
            ? `Edit — ${META_EVENT_LABELS[editTarget.event_type] ?? editTarget.event_type}`
            : ""
        }
      >
        {editTarget && (
          <form onSubmit={handleSave} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">
                Template Name
              </label>
              <Input
                value={templateName}
                onChange={(e) => setTemplateName(e.target.value)}
                required
                placeholder="e.g. booking_confirmation"
              />
              <p className="text-xs text-gray-400 mt-1">
                Must match the exact template name in your Meta WABA.
              </p>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">
                Language Code
              </label>
              <Input
                value={languageCode}
                onChange={(e) => setLanguageCode(e.target.value)}
                required
                placeholder="e.g. en_US"
              />
            </div>
            {saveError && (
              <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                {saveError}
              </div>
            )}
            <div className="flex gap-2 pt-2">
              <Button
                variant="outline"
                type="button"
                onClick={() => setEditTarget(null)}
                className="flex-1"
              >
                Cancel
              </Button>
              <Button type="submit" disabled={saving} className="flex-1">
                {saving ? "Saving…" : "Save"}
              </Button>
            </div>
          </form>
        )}
      </Sheet>
    </div>
  );
}
