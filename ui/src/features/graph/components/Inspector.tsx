// Right panel: what the selected node is, how it connects, and where to drill next.
import { useQuery } from "@tanstack/react-query";
import { Spinner } from "@/components/Spinner";
import { formatDate, formatDateTime, formatNumber } from "@/utils/format";
import type { Explorer } from "../hooks/useGraphExplorer";
import { graphApi } from "../services/graphApi";
import { EXPANSIONS, NODE_COLOR } from "../types";

const FACTS: Record<string, string> = {
  domain: "Domain", people: "People", messages: "Messages", email: "Email", sent: "Sent", received: "Received",
  sentAt: "Sent", from: "From", recipients: "Recipients", kind: "Kind", mentions: "Mentions",
};

function fact(k: string, v: unknown): string {
  if (k === "sentAt") return formatDateTime(String(v));
  return typeof v === "number" ? formatNumber(v) : String(v);
}

export function Inspector({ ex, caseId }: { ex: Explorer; caseId: string }) {
  const id = ex.selected;
  const q = useQuery({ queryKey: ["node", caseId, id], queryFn: () => graphApi.node(caseId, id!), enabled: !!id });

  if (!id) {
    return (
      <aside className="panel inspector" aria-label="Inspector">
        <div className="empty">
          <h2>Pick a node</h2>
          <p>Click a circle to see what it is. Double-click to go one level down.</p>
        </div>
      </aside>
    );
  }
  if (q.isPending) return <aside className="panel inspector"><Spinner /></aside>;
  if (q.isError) return <aside className="panel inspector"><p className="alert">{q.error.message}</p></aside>;

  const { node, degree, body, recent } = q.data;
  const facts = Object.entries(node.props).filter(([k, v]) => FACTS[k] && v !== null && v !== "" && k !== "subject");
  return (
    <aside className="panel inspector" aria-labelledby="insp-h" style={{ "--c": NODE_COLOR[node.type] } as React.CSSProperties}>
      <header className="insp-head">
        <span className="chip"><span className="dot" />{node.type === "Entity" ? String(node.props.kind) : node.type}</span>
        <h2 id="insp-h">{node.label}</h2>
      </header>

      <dl className="facts">
        {facts.map(([k, v]) => (<div key={k}><dt>{FACTS[k]}</dt><dd className="num">{fact(k, v)}</dd></div>))}
      </dl>

      <div className="drill">
        <h3>Drill down</h3>
        {EXPANSIONS[node.type].map((x) => (
          <button key={x.rel} type="button" className="btn" disabled={ex.busy} onClick={() => ex.expand(node.id, x.rel)}>
            {x.label}
          </button>
        ))}
      </div>

      {Object.keys(degree).length > 0 && (
        <details className="degree">
          <summary>Connections in the full graph</summary>
          <ul>{Object.entries(degree).map(([k, v]) => <li key={k}><span>{k}</span><span className="num">{formatNumber(v)}</span></li>)}</ul>
        </details>
      )}

      {body && <article className="mail-body" aria-label="Message body">{body.slice(0, 6000)}</article>}

      {recent.length > 0 && (
        <div className="recent">
          <h3>Recent messages</h3>
          <ul>
            {recent.map((m) => (
              <li key={m.id}>
                <button type="button" className="recent-item" onClick={() => ex.reveal({ id: m.id })}>
                  <span>{m.subject || "(no subject)"}</span>
                  <span className="muted num">{formatDate(m.sent_at)}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </aside>
  );
}
