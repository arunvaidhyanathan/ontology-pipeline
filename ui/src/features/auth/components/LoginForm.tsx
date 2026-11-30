import { useState } from "react";
import { useNavigate } from "react-router";
import { Field } from "@/components/Field";
import { useAuth } from "@/context/AuthContext";

export function LoginForm() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await signIn(String(f.get("username")), String(f.get("password")));
      navigate("/cases");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed");
    } finally {
      setBusy(false);
    }
  };
  return (
    <form className="login-form" onSubmit={submit}>
      <h1>Sign in</h1>
      <Field label="Username" name="username" autoComplete="username" required autoFocus error="Enter your username." />
      <Field label="Password" name="password" type="password" autoComplete="current-password" required error="Enter your password." />
      {error && <p className="alert" role="alert">{error}</p>}
      <button className="btn" data-variant="primary" disabled={busy}>{busy ? "Signing in" : "Sign in"}</button>
      {import.meta.env.DEV && (
        <p className="muted login-demo">Local demo users: admin, manager, counsel, reviewer. Password: Passw0rd!</p>
      )}
    </form>
  );
}
