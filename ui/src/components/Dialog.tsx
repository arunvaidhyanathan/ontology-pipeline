import { useEffect, useId, useRef, type ReactNode } from "react";

/** Native modal <dialog>: focus, Esc, inert page and top layer come from the browser. */
export function Dialog({ open, title, onClose, children }: {
  open: boolean; title: string; onClose: () => void; children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog ref={ref} className="modal" aria-labelledby={titleId} onClose={onClose}
      {...({ closedby: "any" } as Record<string, string>)}>
      <div className="modal-body">
        <h1 id={titleId}>{title}</h1>
        {children}
      </div>
    </dialog>
  );
}
