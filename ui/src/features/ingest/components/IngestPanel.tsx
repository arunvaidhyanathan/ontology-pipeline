// Pick mailboxes from DATA_DIR and start an ingest run; shows each run's stage as it moves.
import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/context/AuthContext";
import { formatDateTime, formatNumber } from "@/utils/format";
import { ingestApi } from "../services/ingestApi";
import type { IngestRun } from "../types";
import "./ingest.css";

const STAGES = [
  { id: "parse", label: "Parse mail (Rust)" }, { id: "extract", label: "Entities and vectors" },
  { id: "graph", label: "Build graph (Neo4j)" }, { id: "done", label: "Done" },
];

/** "about 3 min left" from how long the run has taken so far. */
function eta(run: IngestRun): string {
  if (run.status !== "RUNNING" || run.progress < 6) return "";
  const elapsed = (Date.now() - new Date(run.started_at).getTime()) / 1000;
  const left = (elapsed * (100 - run.progress)) / run.progress;
  return left < 60 ? "under a minute left" : `about ${Math.round(left / 60)} min left`;
}

function RunRow({ run }: { run: IngestRun }) {
  const at = STAGES.findIndex((s) => s.id === run.stage);
  const label = `${run.mailboxes.length ? run.mailboxes.join(", ") : "All mailboxes"} ingest`;
  return (
    <li className="run" data-status={run.status}>
      <div className="run-head">
        <strong>{run.mailboxes.length ? run.mailboxes.join(", ") : "All mailboxes"}</strong>
        <span className="muted">{formatDateTime(run.started_at)}</span>
      </div>
      <div className="run-progress">
        <div className="progress-track" role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100}
          aria-valuenow={run.progress} aria-valuetext={`${run.progress}%, ${run.detail}`}>
          <span className="progress-fill" style={{ inlineSize: `${run.progress}%` }} />
          <span className="progress-tick" style={{ insetInlineStart: "5%" }} aria-hidden="true" />
          <span className="progress-tick" style={{ insetInlineStart: "85%" }} aria-hidden="true" />
        </div>
        <div className="run-progress-text">
          <strong className="num">{run.progress}%</strong>
          <span>{run.detail}</span>
          <span className="muted">{eta(run)}</span>
        </div>
      </div>
      <ol className="run-stages" aria-label="Stages">
        {STAGES.map((s, i) => (
          <li key={s.id} data-state={run.status === "FAILED" && i === at ? "failed" : i < at || run.status === "DONE" ? "done" : i === at ? "now" : "next"}>
            {s.label}
          </li>
        ))}
      </ol>
      <dl className="run-counts">
        <div><dt>Files read</dt><dd className="num">{formatNumber(run.processed)}{run.total ? ` / ${formatNumber(run.total)}` : ""}</dd></div>
        <div><dt>New messages</dt><dd className="num">{formatNumber(run.messages)}</dd></div>
        <div><dt>Entity links</dt><dd className="num">{formatNumber(run.entities)}</dd></div>
        <div><dt>Embedded</dt><dd className="num">{formatNumber(run.embedded)}</dd></div>
      </dl>
      {run.error && <p className="alert">{run.error}</p>}
    </li>
  );
}

export function IngestPanel({ caseId }: { caseId: string }) {
  const { can } = useAuth();
  const qc = useQueryClient();
  const [filter, setFilter] = useState("");
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const boxes = useQuery({ queryKey: ["mailboxes", caseId], queryFn: () => ingestApi.mailboxes(caseId) });
  const runs = useQuery({
    queryKey: ["runs", caseId], queryFn: () => ingestApi.runs(caseId),
    refetchInterval: (q) => (q.state.data?.some((r) => r.status === "RUNNING") ? 1500 : false),
  });
  const start = useMutation({
    mutationFn: (max: number) => ingestApi.start(caseId, [...picked], max),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["runs", caseId] }),
  });
  const visible = useMemo(() => (boxes.data ?? []).filter((b) => b.name.includes(filter.trim().toLowerCase())), [boxes.data, filter]);
  const running = runs.data?.some((r) => r.status === "RUNNING");

  const toggle = (name: string) => setPicked((p) => {
    const n = new Set(p);
    if (n.has(name)) n.delete(name); else n.add(name);
    return n;
  });

  return (
    <div className="ingest">
      {can("CASE_MANAGER") && (
        <form className="ingest-form" onSubmit={(e) => {
          e.preventDefault();
          start.mutate(Number(new FormData(e.currentTarget).get("max") || 0));
        }}>
          <div className="ingest-pick">
            <label className="field">
              <span>Mailboxes <span className="muted">({picked.size ? `${picked.size} picked` : "none picked means all"})</span></span>
              <input className="input" type="search" placeholder="Filter mailboxes" value={filter} onChange={(e) => setFilter(e.target.value)} />
            </label>
            {boxes.isError && <p className="alert">{boxes.error.message}</p>}
            <ul className="boxes" aria-label="Mailboxes">
              {visible.map((b) => (
                <li key={b.name}>
                  <label className="box">
                    <input type="checkbox" checked={picked.has(b.name)} onChange={() => toggle(b.name)} />
                    <span>{b.name}</span>
                  </label>
                </li>
              ))}
            </ul>
          </div>
          <div className="ingest-go">
            <label className="field">
              <span>Message limit</span>
              <input className="input num" name="max" type="number" min={0} step={500} defaultValue={5000} />
              <small className="muted">0 loads everything</small>
            </label>
            <button className="btn" data-variant="primary" disabled={running || start.isPending}>
              {running ? "Ingest running" : "Start ingest"}
            </button>
            {start.isError && <p className="alert" role="alert">{start.error.message}</p>}
          </div>
        </form>
      )}
      {runs.data && runs.data.length > 0 ? (
        <ul className="runs">{runs.data.map((r) => <RunRow key={r.id} run={r} />)}</ul>
      ) : <p className="muted">No ingest runs yet.</p>}
    </div>
  );
}
