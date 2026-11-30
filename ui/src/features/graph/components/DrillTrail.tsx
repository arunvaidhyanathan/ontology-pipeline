// The ladder of levels (Organization -> Person -> Message -> Entity) and the path you took down it.
import type { NodeType } from "@/types/api";
import { shorten } from "@/utils/format";
import type { Explorer } from "../hooks/useGraphExplorer";
import { LEVELS, NODE_COLOR } from "../types";

export function DrillTrail({ ex }: { ex: Explorer }) {
  const reached = new Set<NodeType>(Object.keys(ex.counts) as NodeType[]);
  return (
    <section className="panel trail" aria-labelledby="trail-h">
      <h2 id="trail-h">Drill-down</h2>
      <ol className="ladder">
        {LEVELS.map((l, i) => {
          const steps = ex.trail.filter((s) => s.type === l.type);
          const n = ex.counts[l.type] ?? 0;
          const hidden = ex.hidden.has(l.type);
          return (
            <li key={l.type} className="rung" data-reached={reached.has(l.type) || undefined}
              style={{ "--c": NODE_COLOR[l.type] } as React.CSSProperties}>
              <span className="rung-index" aria-hidden="true">{i + 1}</span>
              <div className="rung-body">
                <div className="rung-head">
                  <button type="button" className="rung-toggle" aria-pressed={!hidden}
                    onClick={() => ex.toggleType(l.type)} title={hidden ? "Show on the graph" : "Hide from the graph"}>
                    <span className="dot" />{l.label}
                  </button>
                  <span className="num muted">{n || ""}</span>
                </div>
                {steps.length > 0 ? (
                  <ul className="steps">
                    {steps.map((s, j) => (
                      <li key={s.nodeId + j}>
                        <button type="button" className="step" aria-current={ex.selected === s.nodeId || undefined}
                          onClick={() => { ex.setSelected(s.nodeId); ex.focusRef.current([s.nodeId]); }}>
                          {shorten(s.label, 22)} <span className="step-rel">{s.rel === "default" ? "" : s.rel}</span>
                        </button>
                        <span className="muted num">+{s.added}</span>
                      </li>
                    ))}
                  </ul>
                ) : <p className="rung-hint muted">{l.hint}</p>}
              </div>
            </li>
          );
        })}
      </ol>
      {ex.trail.length > 0 && (
        <button type="button" className="btn" data-variant="ghost" onClick={ex.loadOverview}>Start over from organizations</button>
      )}
    </section>
  );
}
