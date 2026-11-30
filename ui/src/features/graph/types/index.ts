import type { NodeType } from "@/types/api";

export const NODE_COLOR: Record<NodeType, string> = {
  Organization: "#6d5bd0",
  Person: "#1f8fbf",
  Message: "#d9822b",
  Thread: "#8b97a8",
  Entity: "#2f9e6e",
};

/** Drill-down levels, top to bottom. Matches "level" in ontology/ediscovery.yaml. */
export const LEVELS: { type: NodeType; label: string; hint: string }[] = [
  { type: "Organization", label: "Organizations", hint: "Email domains in the case" },
  { type: "Person", label: "People", hint: "Who wrote to whom" },
  { type: "Message", label: "Messages", hint: "The emails themselves" },
  { type: "Entity", label: "Named entities", hint: "People, firms, places, amounts they name" },
];

/** What each node can expand into, first = default (double-click). Mirrors pipeline-api graph/constants.py. */
export const EXPANSIONS: Record<NodeType, { rel: string; label: string }[]> = {
  Organization: [{ rel: "people", label: "People" }],
  Person: [{ rel: "people", label: "Correspondents" }, { rel: "entities", label: "Entities named" },
    { rel: "messages", label: "Messages" }],
  Message: [{ rel: "all", label: "Sender, recipients, entities" }],
  Thread: [{ rel: "messages", label: "Messages in thread" }],
  Entity: [{ rel: "entities", label: "Named together with" }, { rel: "people", label: "Who names it" },
    { rel: "messages", label: "Messages" }],
};

export interface TrailStep {
  nodeId: string;
  label: string;
  type: NodeType;
  rel: string;
  added: number;
}

export interface NodeDetail {
  node: import("@/types/api").GraphNode;
  degree: Record<string, number>;
  body: string | null;
  recent: { id: string; subject: string; sent_at: string | null; from_email: string | null }[];
}
