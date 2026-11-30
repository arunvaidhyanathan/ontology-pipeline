import { useQuery } from "@tanstack/react-query";
import { workflowApi } from "../services/workflowApi";

export const useWorkflow = (caseId: string) =>
  useQuery({ queryKey: ["workflow", caseId], queryFn: () => workflowApi.get(caseId), refetchInterval: 5000 });
