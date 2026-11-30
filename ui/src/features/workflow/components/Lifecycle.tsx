// The case lifecycle from case-lifecycle.bpmn20.xml, drawn as a track of states with the gate between each pair.
import "./workflow.css";

const STATES = [
  { id: "DRAFT", label: "Draft" }, { id: "OPEN", label: "Open" }, { id: "COLLECTING", label: "Collecting" },
  { id: "REVIEW", label: "Review" }, { id: "CLOSED", label: "Closed" }, { id: "ARCHIVED", label: "Archived" },
];
const GATES = [
  { who: "Case manager", what: "Approve legal basis", more: "Rejecting closes the case. Approving opens it for collection." },
  { who: "Pipeline", what: "Ingest starts", more: "pipeline-api sends SourceStarted when an ingest run begins." },
  { who: "Case manager", what: "Confirm collection", more: "After IngestionCompleted. 'Collect more' loops back to waiting for a source." },
  { who: "Counsel", what: "Sign off review", more: "'Reopen collection' sends the case back to Collecting and needs a reason." },
  { who: "Case manager", what: "Archive", more: "Closed cases are archived as the last step." },
];

export function Lifecycle({ status, waitingFor }: { status: string; waitingFor: string[] }) {
  const at = Math.max(0, STATES.findIndex((s) => s.id === status));
  return (
    <figure className="lifecycle" aria-label={`Case lifecycle, currently ${status.toLowerCase()}`}>
      <ol className="track">
        {STATES.map((s, i) => (
          <li key={s.id} className="stage" data-state={i < at ? "done" : i === at ? "now" : "next"}>
            <span className="stage-dot" aria-hidden="true" />
            <span className="stage-label">{s.label}</span>
            {i === at && <span className="visually-hidden"> (current)</span>}
            {i < GATES.length && (
              <span className="gate">
                <button type="button" className="gate-btn" popoverTarget={`gate-${i}`}>
                  <span className="gate-who">{GATES[i].who}</span>
                  <span className="gate-what">{GATES[i].what}</span>
                </button>
                <span id={`gate-${i}`} popover="auto" className="gate-pop">{GATES[i].more}</span>
              </span>
            )}
          </li>
        ))}
      </ol>
      {waitingFor.length > 0 && (
        <figcaption className="notice">Waiting for: {waitingFor.map((w) => w.replace(/([A-Z])/g, " $1").trim()).join(", ")}</figcaption>
      )}
    </figure>
  );
}
