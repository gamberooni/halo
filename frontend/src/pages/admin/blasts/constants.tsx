import { Badge } from "../../../components/ui";

export const PLATFORMS = ["whatsapp", "messenger", "instagram"] as const;
export const MESSAGE_TYPES = ["text", "template", "image", "video", "document", "template_media", "interactive", "carousel"] as const;
export const DISABLED_FOR_WHATSAPP = ["text", "carousel"];
export const DISABLED_FOR_NON_WHATSAPP = ["template_media"];

export function statusBadge(status: string) {
  const map: Record<string, "default" | "success" | "warning" | "destructive" | "secondary"> = {
    draft: "secondary",
    pending: "warning",
    sending: "warning",
    complete: "success",
    failed: "destructive",
  };
  return <Badge variant={map[status] || "default"}>{status}</Badge>;
}
