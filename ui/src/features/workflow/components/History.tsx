import { formatDateTime } from "@/utils/format";
import type { CaseEvent } from "../types";

function describe(e: CaseEvent): string {
  if (e.type === "STATE_CHANGED") return `Moved to ${e.state?.toLowerCase()}`;
  if (e.type === "SIGNAL") return e.outcome === "SOURCE_STARTED" ? "Ingest started" : "Ingest finished";
  return `${e.task?.replace(/([A-Z])/g, " $1").toLowerCase()}: ${e.outcome?.replace("_", " ")}`;
}

export function History({ events }: { events: CaseEvent[] }) {
  return (
    <ol className="history">
      {[...events].reverse().map((e, i) => (
        <li key={i} data-type={e.type}>
          <span className="history-what">{describe(e)}</span>
          {e.reason && <q className="history-reason">{e.reason}</q>}
          <span className="muted history-meta"><span>{e.actor}</span><time dateTime={e.at}>{formatDateTime(e.at)}</time></span>
        </li>
      ))}
    </ol>
  );
}
