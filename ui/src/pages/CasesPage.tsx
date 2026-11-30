import { useState } from "react";
import { Link } from "react-router";
import { Spinner } from "@/components/Spinner";
import { useAuth } from "@/context/AuthContext";
import { NewCaseDialog, StatusChip, useCases } from "@/features/cases";
import { formatDate, formatNumber } from "@/utils/format";

export function CasesPage() {
  const { can } = useAuth();
  const cases = useCases();
  const [creating, setCreating] = useState(false);
  return (
    <div className="page">
      <header className="page-head">
        <h1>Cases</h1>
        {can("CASE_MANAGER") && <button className="btn" data-variant="primary" onClick={() => setCreating(true)}>New case</button>}
      </header>
      {cases.isPending && <Spinner />}
      {cases.isError && <p className="alert">{cases.error.message}</p>}
      {cases.data?.length === 0 && (
        <div className="empty">
          <h2>No cases yet</h2>
          <p>Create a case, approve its legal basis, then ingest a mailbox to see its graph.</p>
        </div>
      )}
      {!!cases.data?.length && (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr><th>Case</th><th>Status</th><th>Legal basis</th><th className="r">Messages</th><th className="r">Entities</th><th>Created</th></tr>
            </thead>
            <tbody>
              {cases.data.map((c) => (
                <tr key={c.id}>
                  <td><Link className="row-link" to={`/cases/${c.id}`}>{c.name}</Link><span className="muted row-sub">{c.description}</span></td>
                  <td><StatusChip status={c.status} /></td>
                  <td>{c.legalBasisRef}</td>
                  <td className="r num">{formatNumber(c.messages)}</td>
                  <td className="r num">{formatNumber(c.entities)}</td>
                  <td className="num">{formatDate(c.createdAt)}<span className="muted row-sub">{c.createdBy}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <NewCaseDialog open={creating} onClose={() => setCreating(false)} />
    </div>
  );
}
