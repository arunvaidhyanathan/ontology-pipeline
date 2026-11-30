import { useParams } from "react-router";
import { Spinner } from "@/components/Spinner";
import { IngestPanel } from "@/features/ingest";
import { History, Lifecycle, TaskList, useWorkflow } from "@/features/workflow";

export function CaseOverviewPage() {
  const { caseId = "" } = useParams();
  const wf = useWorkflow(caseId);
  return (
    <div className="overview">
      <section className="section" aria-labelledby="lc-h">
        <h2 id="lc-h">Lifecycle</h2>
        {wf.isPending ? <Spinner /> : wf.isError ? <p className="alert">{wf.error.message}</p> : (
          <Lifecycle status={wf.data.status} waitingFor={wf.data.waitingFor} />
        )}
      </section>
      <div className="overview-cols">
        <section className="section" aria-labelledby="tasks-h">
          <h2 id="tasks-h">Open tasks</h2>
          {wf.data && <TaskList tasks={wf.data.tasks} />}
          <h2 id="ingest-h">Ingest mail</h2>
          <IngestPanel caseId={caseId} />
        </section>
        <section className="section" aria-labelledby="hist-h">
          <h2 id="hist-h">History</h2>
          {wf.data && <History events={wf.data.history} />}
        </section>
      </div>
    </div>
  );
}
