import { Navigate } from "react-router";
import { useAuth } from "@/context/AuthContext";
import { LoginForm } from "@/features/auth";
import { LEVELS, NODE_COLOR } from "@/features/graph/types";
import "./pages.css";

export function LoginPage() {
  const { user } = useAuth();
  if (user) return <Navigate to="/cases" replace />;
  return (
    <main className="login">
      <section className="login-brand" aria-label="Ontology Pipeline">
        <p className="brand-word">Ontology Pipeline</p>
        <p className="login-lede">Turn a mail collection into a graph you can walk down, one level at a time.</p>
        <ol className="login-ladder" aria-label="Drill-down levels">
          {LEVELS.map((l) => (
            <li key={l.type} style={{ "--c": NODE_COLOR[l.type] } as React.CSSProperties}>
              <span className="dot" /><b>{l.label}</b><span>{l.hint}</span>
            </li>
          ))}
        </ol>
      </section>
      <section className="login-side"><LoginForm /></section>
    </main>
  );
}
