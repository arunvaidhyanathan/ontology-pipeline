import { http, json } from "@/services/http";
import type { IngestRun, Mailbox } from "../types";

const base = (caseId: string) => `/api/v1/cases/${caseId}/ingest`;

export const ingestApi = {
  mailboxes: (caseId: string) => http<Mailbox[]>(`${base(caseId)}/mailboxes`),
  runs: (caseId: string) => http<IngestRun[]>(`${base(caseId)}/runs`),
  start: (caseId: string, mailboxes: string[], maxMessages: number) =>
    http<IngestRun>(base(caseId), json({ mailboxes, max_messages: maxMessages })),
};
