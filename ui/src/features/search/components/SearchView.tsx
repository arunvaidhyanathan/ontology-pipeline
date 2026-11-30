// Search mail in a case: keyword, semantic or both. Filters are links in the URL so results can be shared.
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router";
import { Spinner } from "@/components/Spinner";
import { formatDate, formatNumber, splitMarks } from "@/utils/format";
import { searchApi } from "../services/searchApi";
import type { Mode } from "../types";
import "./search.css";

const MODES: { id: Mode; label: string; hint: string }[] = [
  { id: "hybrid", label: "Both", hint: "Words and meaning, merged" },
  { id: "keyword", label: "Words", hint: "PostgreSQL full text" },
  { id: "semantic", label: "Meaning", hint: "pgvector with Gemini embeddings" },
];
const KIND_COLOR = "#2f9e6e";

export function SearchView({ caseId }: { caseId: string }) {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const mode = (params.get("mode") as Mode) ?? "hybrid";
  const sender = params.get("sender") ?? undefined;
  const year = params.get("year") ?? undefined;
  const res = useQuery({ queryKey: ["search", caseId, q, mode, sender, year],
    queryFn: () => searchApi.search(caseId, q, mode, sender, year), enabled: q.length >= 2 });

  const set = (patch: Record<string, string | undefined>) => {
    const next = new URLSearchParams(params);
    for (const [k, v] of Object.entries(patch)) { if (v) next.set(k, v); else next.delete(k); }
    setParams(next);
  };

  return (
    <div className="search">
      <form className="search-bar" role="search" onSubmit={(e) => {
        e.preventDefault();
        set({ q: String(new FormData(e.currentTarget).get("q") ?? "").trim(), sender: undefined, year: undefined });
      }}>
        <label className="visually-hidden" htmlFor="search-q">Search this case</label>
        <input id="search-q" name="q" className="input search-input" type="search" defaultValue={q} minLength={2}
          placeholder='Try: california power prices, "raptor", skilling AND resignation' autoFocus />
        <fieldset className="segmented">
          <legend className="visually-hidden">Match by</legend>
          {MODES.map((m) => (
            <label key={m.id} title={m.hint}>
              <input type="radio" name="mode" checked={mode === m.id} onChange={() => set({ mode: m.id })} />
              <span>{m.label}</span>
            </label>
          ))}
        </fieldset>
        <button className="btn" data-variant="primary">Search</button>
      </form>

      {q.length < 2 && <div className="empty"><h2>Search the mail</h2><p>Type at least two characters. Quotes match a phrase, OR widens, a minus sign excludes.</p></div>}
      {res.isPending && q.length >= 2 && <Spinner label="Searching" />}
      {res.isError && <p className="alert">{res.error.message}</p>}
      {res.data && (
        <div className="search-body">
          <aside className="facets" aria-label="Filters">
            <section>
              <h2>Sender</h2>
              <ul>
                {res.data.senders.map((f) => (
                  <li key={f.value}>
                    <button type="button" className="facet" aria-pressed={sender === f.value}
                      onClick={() => set({ sender: sender === f.value ? undefined : f.value })}>
                      <span>{f.value.split("@")[0]}</span><span className="num muted">{formatNumber(f.count)}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
            {res.data.years.length > 0 && (
              <section>
                <h2>Year</h2>
                <div className="years" role="group" aria-label="Messages per year">
                  {res.data.years.map((y) => {
                    const max = Math.max(...res.data.years.map((v) => v.count));
                    return (
                      <button key={y.value} type="button" className="year" aria-pressed={year === y.value}
                        title={`${formatNumber(y.count)} messages`} onClick={() => set({ year: year === y.value ? undefined : y.value })}>
                        <span className="year-bar" style={{ blockSize: `${Math.max(8, (y.count / max) * 100)}%` }} />
                        <span className="year-label">{y.value.slice(2)}</span>
                      </button>
                    );
                  })}
                </div>
              </section>
            )}
            {res.data.entities.length > 0 && (
              <section>
                <h2>Entities named like this</h2>
                <ul className="ent-list">
                  {res.data.entities.map((e) => (
                    <li key={e.id}>
                      <Link className="ent-link" to={`../graph?focus=${encodeURIComponent(e.id)}`} style={{ "--c": KIND_COLOR } as React.CSSProperties}>
                        <span className="dot" />{e.name}<span className="muted">{e.kind.toLowerCase()}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </aside>

          <section aria-live="polite">
            <p className="search-count">
              <strong className="num">{formatNumber(res.data.total)}</strong> messages match
              {sender && <> from <b>{sender}</b></>}{year && <> in <b>{year}</b></>}
            </p>
            {res.data.notice && <p className="notice">{res.data.notice}</p>}
            <ol className="hits">
              {res.data.hits.map((h) => (
                <li key={h.id} className="hit">
                  <div className="hit-head">
                    <Link className="hit-title" to={`../graph?focus=${encodeURIComponent(h.id)}`}>{h.subject}</Link>
                    <span className="muted num">{formatDate(h.sent_at)}</span>
                  </div>
                  <p className="hit-from">{h.from_name || h.from_email}</p>
                  <p className="hit-snippet">
                    {splitMarks(h.snippet).map((p, i) => (p.hit ? <mark key={i}>{p.text}</mark> : <span key={i}>{p.text}</span>))}
                  </p>
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
    </div>
  );
}
