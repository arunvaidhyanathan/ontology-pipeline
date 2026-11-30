import { useParams } from "react-router";
import { OntologyView } from "@/features/ontology";

export function CaseOntologyPage() {
  const { caseId = "" } = useParams();
  return <OntologyView caseId={caseId} />;
}
