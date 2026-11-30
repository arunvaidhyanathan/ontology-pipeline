import { http, json } from "@/services/http";
import type { Case, NewCase } from "../types";

export const casesApi = {
  list: () => http<Case[]>("/api/cases"),
  get: (id: string) => http<Case>(`/api/cases/${id}`),
  create: (body: NewCase) => http<Case>("/api/cases", json(body)),
};
