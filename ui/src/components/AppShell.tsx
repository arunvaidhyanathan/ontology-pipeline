import { Link, NavLink, Navigate, Outlet } from "react-router";
import { useAuth } from "@/context/AuthContext";

export function AppShell() {
  const { user, signOut } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="bar">
        <Link to="/cases" className="brand-word bar-brand">Ontology Pipeline</Link>
        <nav aria-label="Main"><NavLink to="/cases">Cases</NavLink></nav>
        <div className="bar-user">
          <span><b>{user.display_name}</b> <span className="muted">{user.roles.map((r) => r.replace("_", " ").toLowerCase()).join(", ")}</span></span>
          <button type="button" className="btn" data-variant="ghost" onClick={signOut}>Sign out</button>
        </div>
      </header>
      <main id="main" tabIndex={-1}><Outlet /></main>
    </>
  );
}
