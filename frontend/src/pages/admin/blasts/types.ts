export interface Blast {
  id: string;
  platform: string;
  message_type: string;
  message_body: string | null;
  template_name: string | null;
  template_variables: Record<string, string> | null;
  media_url: string | null;
  media_id: string | null;
  buttons: { type: string; title: string; url?: string; payload?: string }[] | null;
  cards: {
    title: string; subtitle: string; image_url: string;
    buttons: { type: string; title: string; url?: string }[];
  }[] | null;
  filter_criteria: Record<string, string> | null;
  status: string;
  recipient_count: number;
  sent_count: number;
  failed_count: number;
  skipped_count: number;
  created_by: string | null;
  created_at: string;
  updated_at: string;
  manual_customer_ids?: string[] | null;
}

export interface BlastRecipient {
  id: string;
  blast_id: string;
  customer_id: string | null;
  platform_conversation_id: string | null;
  source: string;
  status: string;
  error: string | null;
  sent_at: string | null;
  meta_message_id: string | null;
  delivery_status: string | null;
  delivered_at: string | null;
  read_at: string | null;
  created_at: string;
}

export interface BlastDetail {
  blast: Blast;
  recipients: BlastRecipient[];
  analytics_summary: {
    sent_count: number;
    delivered_count: number;
    read_count: number;
    failed_count: number;
    skipped_count: number;
    delivered_pct: number;
    read_pct: number;
  };
}
