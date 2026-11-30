import { http } from "@/services/http";
import type { Mode, SearchResult } from "../types";

export const searchApi = {
  search: (caseId: string, q: string, mode: Mode, sender?: string, year?: string) =>
    http<SearchResult>(`/api/v1/cases/${caseId}/search`, { query: { q, mode, sender, year } }),
};
