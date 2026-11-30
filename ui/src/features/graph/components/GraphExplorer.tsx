import { useEffect } from "react";
import { Spinner } from "@/components/Spinner";
import { useGraphExplorer } from "../hooks/useGraphExplorer";
import { DrillTrail } from "./DrillTrail";
import { GraphCanvas } from "./GraphCanvas";
import { Inspector } from "./Inspector";
import { Toolbar } from "./Toolbar";
import "./graph.css";

export function GraphExplorer({ caseId, focus }: { caseId: string; focus?: string | null }) {
  const ex = useGraphExplorer(caseId);
  useEffect(() => {
    ex.loadOverview().then(() => { if (focus) ex.reveal({ id: focus }); });
  }, [caseId, focus]); // eslint-disable-line react-hooks/exhaustive-deps

  const empty = !ex.busy && !ex.error && ex.view.nodes.length === 0 && ex.graph.order === 0;
  return (
    <div className="explorer-wrap"><div className="explorer">
      <Toolbar ex={ex} caseId={caseId} />
      <DrillTrail ex={ex} />
      <GraphCanvas ex={ex} onSelect={ex.setSelected} />
      <Inspector ex={ex} caseId={caseId} />
      <div className="explorer-status" aria-live="polite">
        {ex.busy && <><Spinner label="Loading graph" /> Loading</>}
        {ex.error && <span className="alert">{ex.error}</span>}
      </div>
      {empty && (
        <div className="explorer-empty empty">
          <h2>No graph yet</h2>
          <p>Ingest mail for this case from the Overview tab. The graph appears when the run finishes.</p>
        </div>
      )}
    </div></div>
  );
}
