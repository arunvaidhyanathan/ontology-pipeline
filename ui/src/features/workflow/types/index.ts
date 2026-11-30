export interface Outcome { id: string; label: string; requiresReason: boolean }

export interface Task {
  id: string; key: string; name: string; description: string; role: string; canAct: boolean;
  outcomes: Outcome[]; caseId: string;
}

export interface CaseEvent {
  type: string; state: string | null; task: string | null; outcome: string | null; reason: string | null;
  actor: string; at: string;
}

export interface Workflow {
  status: string; running: boolean; states: string[]; tasks: Task[]; waitingFor: string[]; history: CaseEvent[];
}
