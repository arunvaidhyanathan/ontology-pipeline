export interface Mailbox { name: string; folders: number }

export interface IngestRun {
  id: string; case_id: string; status: "RUNNING" | "DONE" | "FAILED"; stage: string; mailboxes: string[];
  max_messages: number; messages: number; entities: number; embedded: number; error: string | null;
  total: number; processed: number; progress: number; detail: string;
  started_by: string; started_at: string; finished_at: string | null;
}
