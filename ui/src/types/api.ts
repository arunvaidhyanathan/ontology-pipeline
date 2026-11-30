// Shapes returned by pipeline-api (/api/v1) and case-service (/api).

export interface User {
  id: string;
  username: string;
  display_name: string;
  roles: string[];
}

export interface Session {
  access_token: string;
  user: User;
}

export interface ApiError {
  code: string;
  message: string;
}

export type NodeType = "Organization" | "Person" | "Message" | "Thread" | "Entity";

export interface GraphNode {
  id: string;
  type: NodeType;
  label: string;
  weight: number;
  props: Record<string, unknown>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  weight: number;
  props: Record<string, unknown>;
}

export interface GraphPayload {
  nodes: GraphNode[];
  edges: GraphEdge[];
  focus: string | null;
  truncated: boolean;
}
