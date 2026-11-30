export type Mode = "hybrid" | "keyword" | "semantic";

export interface Hit {
  id: string; subject: string; sent_at: string | null; from_email: string | null; from_name: string | null;
  snippet: string; score: number;
}

export interface SearchResult {
  query: string; mode: Mode; notice: string | null; total: number; hits: Hit[];
  senders: { value: string; count: number }[]; years: { value: string; count: number }[];
  entities: { id: string; kind: string; name: string; mentions: number }[];
}
