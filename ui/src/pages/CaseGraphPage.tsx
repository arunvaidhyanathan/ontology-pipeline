import { useParams, useSearchParams } from "react-router";
import { GraphExplorer } from "@/features/graph";

export function CaseGraphPage() {
  const { caseId = "" } = useParams();
  const [params] = useSearchParams();
  return <GraphExplorer caseId={caseId} focus={params.get("focus")} />;
}
