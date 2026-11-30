import type { InputHTMLAttributes, ReactNode } from "react";

export function Field({ label, error, children, ...input }: InputHTMLAttributes<HTMLInputElement> & {
  label: string; error?: string; children?: ReactNode;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      {children ?? <input className="input" {...input} />}
      {error && <small className="field-error">{error}</small>}
    </label>
  );
}
