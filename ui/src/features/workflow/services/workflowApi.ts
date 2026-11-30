import { http, json } from "@/services/http";
import type { Task, Workflow } from "../types";

export const workflowApi = {
  get: (caseId: string) => http<Workflow>(`/api/cases/${caseId}/workflow`),
  complete: (caseId: string, taskId: string, outcome: string, reason?: string) =>
    http<Workflow>(`/api/cases/${caseId}/tasks/${taskId}/complete`, json({ outcome, reason })),
  myTasks: () => http<Task[]>("/api/tasks"),
};
