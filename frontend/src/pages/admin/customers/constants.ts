import type { InsightCategory } from "./types";

export const INSIGHT_CATEGORIES: InsightCategory[] = [
  { key: "visit_frequency",    icon: "📅", label: "Visit frequency" },
  { key: "preferred_services", icon: "💆", label: "Preferred services" },
  { key: "preferred_employee", icon: "👤", label: "Preferred employee" },
  { key: "preferred_outlet",   icon: "📍", label: "Preferred outlet" },
  { key: "preferred_time_slots", icon: "🕐", label: "Preferred time" },
  { key: "cancellation_rate",  icon: "❌", label: "Cancellation rate" },
  { key: "pain_points",        icon: "⚠️", label: "Pain points" },
  { key: "booking_lead_time",  icon: "📋", label: "Booking lead time" },
  { key: "no_show_count",      icon: "🚫", label: "No-show count" },
  { key: "lifetime_value",     icon: "💰", label: "Lifetime value" },
];

export const statusVariant = (s: string) => {
  switch (s) {
    case "active":       return "status-active" as const;
    case "pending_human": return "status-pending" as const;
    case "human_active": return "status-in-progress" as const;
    case "resolved":     return "status-resolved" as const;
    default:             return "outline" as const;
  }
};

export const statusLabel = (s: string) => {
  switch (s) {
    case "pending_human": return "Pending";
    case "human_active": return "In Progress";
    default: return s.charAt(0).toUpperCase() + s.slice(1);
  }
};

export const PLATFORM_CHANNEL_LABELS: Record<string, { label: string; color: string }> = {
  whatsapp: { label: "WhatsApp", color: "bg-green-100 text-green-800" },
  messenger: { label: "Messenger", color: "bg-blue-100 text-blue-800" },
  instagram: { label: "Instagram", color: "bg-pink-100 text-pink-800" },
};

export const PLATFORM_OPTIONS = ["whatsapp", "messenger", "instagram"] as const;
