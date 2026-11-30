import { http } from "@/services/http";
import type { GraphNode, GraphPayload } from "@/types/api";
import type { NodeDetail } from "../types";

const base = (caseId: string) => `/api/v1/cases/${caseId}/graph`;

export const graphApi = {
  overview: (caseId: string, limit = 40) => http<GraphPayload>(`${base(caseId)}/overview`, { query: { limit } }),
  expand: (caseId: string, node: string, rel?: string, limit = 25) =>
    http<GraphPayload>(`${base(caseId)}/expand`, { query: { node, rel, limit } }),
  node: (caseId: string, id: string) => http<NodeDetail>(`${base(caseId)}/node`, { query: { id } }),
  path: (caseId: string, source: string, target: string) =>
    http<GraphPayload>(`${base(caseId)}/path`, { query: { source, target } }),
  find: (caseId: string, q: string) => http<GraphNode[]>(`${base(caseId)}/find`, { query: { q } }),
};
