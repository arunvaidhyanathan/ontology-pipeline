export type CaseStatus = "DRAFT" | "OPEN" | "COLLECTING" | "REVIEW" | "CLOSED" | "ARCHIVED";

export interface Case {
  id: string;
  name: string;
  description: string;
  legalBasisRef: string;
  status: CaseStatus;
  createdBy: string;
  createdAt: string;
  updatedAt: string;
  messages: number;
  entities: number;
}

export interface NewCase {
  name: string;
  description: string;
  legalBasisRef: string;
}
