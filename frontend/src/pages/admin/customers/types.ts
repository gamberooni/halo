export interface LinkedTo {
  id: string;
  name: string;
}

export interface Customer {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  is_active: boolean;
  preferred_channel: string | null;
  preferred_channel_manual: boolean;
  whatsapp_id: string | null;
  messenger_id: string | null;
  instagram_id: string | null;
  linked_to: LinkedTo | null;
}

export interface CustomerNote {
  id: string;
  customer_id: string;
  content: string;
  author_name: string | null;
  created_at: string;
  updated_at: string;
}

export interface Conversation {
  id: string;
  customer_id: string;
  customer_name: string | null;
  platform: string;
  status: string;
  updated_at: string;
}

export interface MergeSuggestion {
  id: string;
  customer_id: string;
  suspected_customer_id: string;
  source: string;
  created_at: string;
  dismissed_at: string | null;
  dismissed_permanently: boolean;
  primary_profile: { id: string; name: string; email: string; phone: string | null } | null;
  suspected_profile: { id: string; name: string; email: string; phone: string | null } | null;
}

export interface MergePreview {
  primary: { id: string; name: string; email: string; phone: string | null };
  linked: { id: string; name: string; email: string; phone: string | null };
  appointments: number;
  conversations: number;
  notes: number;
  blasts: number;
}

export interface InsightCategory {
  key: string;
  icon: string;
  label: string;
}
