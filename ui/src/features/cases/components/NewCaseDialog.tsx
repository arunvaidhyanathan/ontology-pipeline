import { useNavigate } from "react-router";
import { Dialog } from "@/components/Dialog";
import { Field } from "@/components/Field";
import { useCreateCase } from "../hooks/useCases";

export function NewCaseDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const create = useCreateCase();
  const navigate = useNavigate();
  const submit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    create.mutate({ name: String(f.get("name")), description: String(f.get("description") ?? ""),
      legalBasisRef: String(f.get("legalBasisRef")) },
    { onSuccess: (c) => { onClose(); navigate(`/cases/${c.id}`); } });
  };
  return (
    <Dialog open={open} title="New case" onClose={() => { create.reset(); onClose(); }}>
      <form className="modal-body" style={{ padding: 0 }} onSubmit={submit}>
        <Field label="Case name" name="name" required minLength={2} maxLength={200} autoFocus
          placeholder="Enron trading review" error="Give the case a name of at least 2 characters." />
        <Field label="Legal basis reference" name="legalBasisRef" required minLength={2} maxLength={200}
          placeholder="SUBPOENA-2001-114" error="A legal basis reference is needed before collection starts." />
        <label className="field">
          <span>Description</span>
          <textarea className="input" name="description" maxLength={2000} placeholder="What this review is about" />
        </label>
        {create.isError && <p className="alert" role="alert">{create.error.message}</p>}
        <div className="modal-actions">
          <button type="button" className="btn" onClick={onClose}>Cancel</button>
          <button type="submit" className="btn" data-variant="primary" disabled={create.isPending}>Create case</button>
        </div>
      </form>
    </Dialog>
  );
}
