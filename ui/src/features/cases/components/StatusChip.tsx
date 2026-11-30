import type { CaseStatus } from "../types";

const LABEL: Record<CaseStatus, string> = {
  DRAFT: "Awaiting approval", OPEN: "Open", COLLECTING: "Collecting", REVIEW: "In review", CLOSED: "Closed",
  ARCHIVED: "Archived",
};

export const StatusChip = ({ status }: { status: CaseStatus }) => (
  <span className="chip status" data-status={status}><span className="dot" />{LABEL[status]}</span>
);
