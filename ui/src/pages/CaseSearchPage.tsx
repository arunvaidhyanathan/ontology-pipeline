import { useParams } from "react-router";
import { SearchView } from "@/features/search";

export function CaseSearchPage() {
  const { caseId = "" } = useParams();
  return <SearchView caseId={caseId} />;
}
