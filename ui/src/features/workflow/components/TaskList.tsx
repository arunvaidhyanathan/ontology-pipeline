import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { workflowApi } from "../services/workflowApi";
import type { Task } from "../types";

function TaskItem({ task }: { task: Task }) {
  const qc = useQueryClient();
  const [pending, setPending] = useState<string | null>(null);
  const done = useMutation({
    mutationFn: ({ outcome, reason }: { outcome: string; reason?: string }) =>
      workflowApi.complete(task.caseId, task.id, outcome, reason),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["workflow", task.caseId] }); qc.invalidateQueries({ queryKey: ["case", task.caseId] }); },
  });
  const needsReason = task.outcomes.find((o) => o.id === pending)?.requiresReason;

  const submit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const outcome = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ?? pending;
    const o = task.outcomes.find((x) => x.id === outcome);
    if (!o) return;
    if (o.requiresReason && pending !== o.id) { setPending(o.id); return; }
    done.mutate({ outcome: o.id, reason: String(new FormData(e.currentTarget).get("reason") ?? "") });
  };

  return (
    <li className="task">
      <div>
        <h3>{task.name}</h3>
        <p className="muted">{task.description}</p>
        {!task.canAct && <p className="task-role">Waiting on someone with the {task.role.replace("_", " ").toLowerCase()} role</p>}
      </div>
      {task.canAct && (
        <form onSubmit={submit} className="task-form">
          {needsReason && (
            <label className="field">
              <span>Reason</span>
              <textarea className="input" name="reason" required autoFocus maxLength={2000} />
              <small className="field-error">A reason is required for this decision.</small>
            </label>
          )}
          <div className="task-actions">
            {task.outcomes.map((o, i) => (
              <button key={o.id} type="submit" name="outcome" value={o.id} className="btn"
                data-variant={i === 0 ? "primary" : undefined} disabled={done.isPending}>{o.label}</button>
            ))}
          </div>
          {done.isError && <p className="alert" role="alert">{done.error.message}</p>}
        </form>
      )}
    </li>
  );
}

export function TaskList({ tasks }: { tasks: Task[] }) {
  if (!tasks.length) return <p className="muted">No open tasks. The workflow is waiting on the pipeline or has ended.</p>;
  return <ul className="tasks">{tasks.map((t) => <TaskItem key={t.id} task={t} />)}</ul>;
}
