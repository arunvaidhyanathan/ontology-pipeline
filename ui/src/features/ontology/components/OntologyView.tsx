// The case ontology as a schema diagram: classes placed by drill-down level, relations as labelled arrows
// with live counts. Click a class for its definition, keys and (for entities) the kinds found.
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Spinner } from "@/components/Spinner";
import { formatNumber } from "@/utils/format";
import { ontologyApi } from "../services/ontologyApi";
import type { OntologyClass, OntologyRelation } from "../types";
import "./ontology.css";

const POS: Record<string, [number, number]> = {
  Organization: [110, 250], Person: [340, 250], Message: [580, 150], Thread: [580, 370], Entity: [820, 150],
};
// Pairs that run both ways bend apart so both labels stay readable.
const BEND: Record<string, number> = { SENT: -50, RECEIVED: -50 };  // opposite directions, so the same sign splits them

function radius(c: OntologyClass, max: number) {
  return 30 + 22 * (Math.log1p(c.count) / Math.log1p(Math.max(max, 1)));
}

function Edge({ r, rs, rt, active, onPick }: {
  r: OntologyRelation; rs: number; rt: number; active: boolean; onPick: () => void;
}) {
  const [x1, y1] = POS[r.source];
  const [x2, y2] = POS[r.target];
  let d: string, lx: number, ly: number;
  if (r.source === r.target) {
    d = `M ${x1 - 20} ${y1 - rs + 4} C ${x1 - 70} ${y1 - rs - 80}, ${x1 + 70} ${y1 - rs - 80}, ${x1 + 20} ${y1 - rs + 4}`;
    lx = x1; ly = y1 - rs - 68;
  } else {
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len;
    const sx = x1 + ux * rs, sy = y1 + uy * rs, tx = x2 - ux * (rt + 6), ty = y2 - uy * (rt + 6);
    const bend = BEND[r.id] ?? 0, mx = (sx + tx) / 2 - uy * bend, my = (sy + ty) / 2 + ux * bend;
    d = `M ${sx} ${sy} Q ${mx} ${my} ${tx} ${ty}`;
    lx = (sx + 2 * mx + tx) / 4; ly = (sy + 2 * my + ty) / 4;
  }
  return (
    <g className="rel" data-active={active || undefined}>
      <path d={d} className="rel-line" markerEnd="url(#arrow)" />
      <g className="rel-label" transform={`translate(${lx} ${ly})`} role="button" tabIndex={0} onClick={onPick}
        onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onPick(); } }}
        aria-label={`${r.id}: ${r.description}, ${r.count} in this case`}>
        <rect x={-58} y={-17} width={116} height={34} rx={6} />
        <text y={-2} className="rel-name">{r.id}</text>
        <text y={11} className="rel-count">{formatNumber(r.count)}</text>
      </g>
    </g>
  );
}

export function OntologyView({ caseId }: { caseId: string }) {
  const q = useQuery({ queryKey: ["ontology", caseId], queryFn: () => ontologyApi.get(caseId) });
  const [pick, setPick] = useState<{ kind: "class" | "rel"; id: string }>({ kind: "class", id: "Entity" });
  if (q.isPending) return <Spinner />;
  if (q.isError) return <p className="alert">{q.error.message}</p>;
  const o = q.data;
  const max = Math.max(...o.classes.map((c) => c.count));
  const byId = Object.fromEntries(o.classes.map((c) => [c.id, c]));
  const cls = pick.kind === "class" ? byId[pick.id] : null;
  const rel = pick.kind === "rel" ? o.relations.find((r) => r.id === pick.id) : null;
  const kinds = Object.entries(o.entity_kinds).sort((a, b) => b[1] - a[1]);
  const kindMax = Math.max(1, ...kinds.map(([, n]) => n));

  return (
    <div className="ontology">
      <figure className="schema">
        <svg viewBox="0 0 940 470" role="group" aria-label={`${o.name}, version ${o.version}`}>
          <defs>
            <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" className="rel-arrow" />
            </marker>
          </defs>
          {[1, 2, 3, 4].map((lvl, i) => (
            <text key={lvl} className="lvl" x={[110, 340, 580, 820][i]} y={458}>Level {lvl}</text>
          ))}
          {o.relations.map((r) => (
            <Edge key={r.id} r={r} rs={radius(byId[r.source], max)} rt={radius(byId[r.target], max)}
              active={pick.kind === "rel" && pick.id === r.id} onPick={() => setPick({ kind: "rel", id: r.id })} />
          ))}
          {o.classes.map((c) => {
            const [x, y] = POS[c.id];
            const r = radius(c, max);
            const on = (pick.kind === "class" && pick.id === c.id) ||
              (rel != null && (rel.source === c.id || rel.target === c.id));
            return (
              <g key={c.id} className="cls" data-active={on || undefined} transform={`translate(${x} ${y})`} tabIndex={0}
                role="button" aria-label={`${c.label}: ${formatNumber(c.count)}`} style={{ "--c": c.color } as React.CSSProperties}
                onClick={() => setPick({ kind: "class", id: c.id })}
                onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setPick({ kind: "class", id: c.id }); } }}>
                <circle r={r + 7} className="cls-halo" />
                <circle r={r} className="cls-body" />
                <text y={-4} className="cls-name">{c.label}</text>
                <text y={14} className="cls-count">{formatNumber(c.count)}</text>
              </g>
            );
          })}
        </svg>
      </figure>

      <aside className="panel onto-detail" aria-live="polite">
        {cls && (
          <>
            <span className="chip" style={{ "--c": cls.color } as React.CSSProperties}><span className="dot" />Class</span>
            <h2>{cls.label}</h2>
            <p>{cls.description}</p>
            <dl className="facts">
              <div><dt>In this case</dt><dd className="num">{formatNumber(cls.count)}</dd></div>
              <div><dt>Identified by</dt><dd>{cls.key}</dd></div>
              <div><dt>Drill-down level</dt><dd>{cls.level}</dd></div>
            </dl>
            <h3>Relations</h3>
            <ul className="onto-rels">
              {o.relations.filter((r) => r.source === cls.id || r.target === cls.id).map((r) => (
                <li key={r.id}>
                  <button type="button" className="onto-rel" onClick={() => setPick({ kind: "rel", id: r.id })}>
                    <span>{r.source} <b>{r.id}</b> {r.target}</span><span className="num muted">{formatNumber(r.count)}</span>
                  </button>
                </li>
              ))}
            </ul>
            {cls.id === "Entity" && kinds.length > 0 && (
              <>
                <h3>Kinds found</h3>
                <ul className="kinds">
                  {kinds.map(([k, n]) => (
                    <li key={k}>
                      <span>{k}</span>
                      <span className="kind-bar"><span style={{ inlineSize: `${(n / kindMax) * 100}%` }} /></span>
                      <span className="num muted">{formatNumber(n)}</span>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </>
        )}
        {rel && (
          <>
            <span className="chip"><span className="dot" />Relation</span>
            <h2>{rel.id}</h2>
            <p>{rel.description}</p>
            <dl className="facts">
              <div><dt>From</dt><dd>{rel.source}</dd></div>
              <div><dt>To</dt><dd>{rel.target}</dd></div>
              <div><dt>In this case</dt><dd className="num">{formatNumber(rel.count)}</dd></div>
            </dl>
          </>
        )}
        <p className="muted onto-src">Defined in ontology/ediscovery.yaml, version {o.version}. Counts are live from Neo4j.</p>
      </aside>
    </div>
  );
}
