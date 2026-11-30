import { NavLink, Outlet, useParams } from "react-router";
import { Spinner } from "@/components/Spinner";
import { StatusChip, useCase } from "@/features/cases";
import { formatNumber } from "@/utils/format";

const TABS = [
  { to: "", label: "Overview", end: true }, { to: "graph", label: "Graph" }, { to: "search", label: "Search" },
  { to: "ontology", label: "Ontology" },
];

export function CaseLayout() {
  const { caseId = "" } = useParams();
  const c = useCase(caseId);
  return (
    <div className="case">
      <header className="case-head">
        <div className="case-title">
          {c.isPending ? <Spinner /> : c.isError ? <p className="alert">{c.error.message}</p> : (
            <>
              <h1>{c.data.name}</h1>
              <StatusChip status={c.data.status} />
              <span className="muted case-meta num">{formatNumber(c.data.messages)} messages, {formatNumber(c.data.entities)} entities</span>
            </>
          )}
        </div>
        <nav className="case-tabs" aria-label="Case sections">
          {TABS.map((t) => <NavLink key={t.label} to={t.to} end={t.end}>{t.label}</NavLink>)}
        </nav>
      </header>
      <Outlet />
    </div>
  );
}
