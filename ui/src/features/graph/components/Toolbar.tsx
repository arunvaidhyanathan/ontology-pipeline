// Find a person, organization or entity; reveal it or trace the path to it; switch colors; re-run layout.
import { useDeferredValue, useId, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { shorten } from "@/utils/format";
import type { Explorer } from "../hooks/useGraphExplorer";
import { graphApi } from "../services/graphApi";
import { NODE_COLOR } from "../types";

export function Toolbar({ ex, caseId }: { ex: Explorer; caseId: string }) {
  const [q, setQ] = useState("");
  const deferred = useDeferredValue(q.trim());
  const listId = useId();
  const found = useQuery({ queryKey: ["find", caseId, deferred], queryFn: () => graphApi.find(caseId, deferred),
    enabled: deferred.length >= 2 });
  const selectedLabel = ex.selected && ex.graph.hasNode(ex.selected) ? ex.graph.getNodeAttribute(ex.selected, "label") : null;

  return (
    <div className="toolbar">
      <div className="find" role="search">
        <label className="visually-hidden" htmlFor={listId + "-q"}>Find in graph</label>
        <input id={listId + "-q"} className="input" type="search" placeholder="Find a person, firm or entity"
          value={q} onChange={(e) => setQ(e.target.value)} autoComplete="off" />
        {deferred.length >= 2 && (
          <ul className="find-results" aria-label="Matches">
            {found.data?.length === 0 && <li className="muted find-none">No match in this case</li>}
            {found.data?.map((n) => (
              <li key={n.id} style={{ "--c": NODE_COLOR[n.type] } as React.CSSProperties}>
                <span className="find-name"><span className="dot" />{shorten(n.label, 34)}</span>
                <span className="find-actions">
                  <button type="button" className="btn" onClick={() => { ex.reveal(n); setQ(""); }}>Show</button>
                  {ex.selected && ex.selected !== n.id && (
                    <button type="button" className="btn" title={`Shortest connection from ${selectedLabel}`}
                      onClick={() => { ex.findPath(ex.selected!, n.id); setQ(""); }}>Path</button>
                  )}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <fieldset className="segmented">
        <legend className="visually-hidden">Color nodes by</legend>
        {(["type", "community"] as const).map((m) => (
          <label key={m}>
            <input type="radio" name="color-mode" checked={ex.colorMode === m} onChange={() => ex.setColorMode(m)} />
            <span>{m === "type" ? "By type" : "By cluster"}</span>
          </label>
        ))}
      </fieldset>
      <fieldset className="segmented">
        <legend className="visually-hidden">Layout</legend>
        {([["forceDirected2d", "Force"], ["forceatlas2", "Atlas"], ["concentric2d", "Rings"]] as const).map(([v, label]) => (
          <label key={v}>
            <input type="radio" name="layout" checked={ex.layout === v} onChange={() => ex.setLayout(v)} />
            <span>{label}</span>
          </label>
        ))}
      </fieldset>
      {ex.path && <button type="button" className="btn" data-variant="primary" onClick={ex.clearPath}>Clear path</button>}
    </div>
  );
}
