import { http } from "@/services/http";
import type { Ontology } from "../types";

export const ontologyApi = {
  get: (caseId?: string) => http<Ontology>("/api/v1/ontology", { query: { case_id: caseId } }),
};
