// Owns the case graph in the browser (graphology as the store) and every operation on it:
// load, drill down, find, path, colors, filters. Reagraph draws it and runs the layout.
import { useCallback, useMemo, useRef, useState } from "react";
import Graph from "graphology";
import louvain from "graphology-communities-louvain";
import type { GraphEdge as RagEdge, GraphNode as RagNode } from "reagraph";
import type { GraphPayload, NodeType } from "@/types/api";
import { formatDate, shorten } from "@/utils/format";
import { graphApi } from "../services/graphApi";
import { NODE_COLOR, type TrailStep } from "../types";

const SIZE: Record<NodeType, [number, number]> = {
  Organization: [10, 30], Person: [7, 20], Message: [6, 11], Thread: [6, 12], Entity: [6, 15],
};
const COMMUNITY = ["#6d5bd0", "#1f8fbf", "#d9822b", "#2f9e6e", "#c2417a", "#8a6d1f", "#3b6fd1", "#b4532a",
  "#4f8f3a", "#7a5aa6"];

const ORG_LINKS = 3;  // strongest COMMUNICATES links kept per organization

export type ColorMode = "type" | "community";
export type Layout = "forceDirected2d" | "concentric2d" | "forceatlas2";

function subLabel(type: NodeType, props: Record<string, unknown>): string {
  if (type === "Organization") return `${props.people ?? 0} people`;
  if (type === "Entity") return String(props.kind ?? "").toLowerCase();
  if (type === "Message") return formatDate(props.sentAt as string);
  if (type === "Thread") return `${props.messages ?? 0} messages`;
  return "";
}

export function useGraphExplorer(caseId: string) {
  const graph = useMemo(() => new Graph({ type: "directed", multi: false, allowSelfLoops: false }), []);
  if (import.meta.env.DEV) (window as unknown as { __graph: Graph }).__graph = graph;   // inspect from devtools
  const [version, setVersion] = useState(0);              // bumps when the graph changes
  const [trail, setTrail] = useState<TrailStep[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);
  const [path, setPath] = useState<Set<string> | null>(null);
  const [colorMode, setColorMode] = useState<ColorMode>("type");
  const [layout, setLayout] = useState<Layout>("forceDirected2d");
  const [hidden, setHidden] = useState<Set<NodeType>>(new Set());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const focusRef = useRef<(ids: string[]) => void>(() => {});
  const loadSeq = useRef(0);

  /** Adds nodes and edges the API returned; existing ones keep their data, refreshed where it changed. */
  const merge = useCallback((p: GraphPayload): number => {
    let fresh = 0;
    for (const n of p.nodes) {
      if (!graph.hasNode(n.id)) fresh++;
      graph.mergeNode(n.id, { label: n.label, nodeType: n.type, weight: n.weight, props: n.props });
    }
    for (const e of p.edges) {
      if (graph.hasNode(e.source) && graph.hasNode(e.target) && e.source !== e.target) {
        graph.mergeEdgeWithKey(e.id, e.source, e.target, { relType: e.type, weight: e.weight });
      }
    }
    setVersion((v) => v + 1);
    return fresh;
  }, [graph]);

  const run = useCallback(async (job: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try { await job(); } catch (e) { setError(e instanceof Error ? e.message : "Something went wrong"); }
    finally { setBusy(false); }
  }, []);

  const loadOverview = useCallback(() => run(async () => {
    const seq = ++loadSeq.current;
    const p = await graphApi.overview(caseId);
    if (seq !== loadSeq.current) return;            // a newer load started; drop this result
    graph.clear();
    setPath(null);
    setSelected(null);
    setTrail([]);
    merge(p);
    focusRef.current(p.nodes.map((n) => n.id));
  }), [caseId, graph, merge, run]);

  const expand = useCallback((nodeId: string, rel?: string) => run(async () => {
    const p = await graphApi.expand(caseId, nodeId, rel);
    const added = merge(p);
    const a = graph.getNodeAttributes(nodeId);
    setTrail((t) => [...t, { nodeId, label: a.label, type: a.nodeType, rel: rel ?? "default", added }]);
    setSelected(nodeId);
    setPath(null);
    focusRef.current([nodeId, ...p.nodes.map((n) => n.id)]);
  }), [caseId, graph, merge, run]);

  const reveal = useCallback((n: { id: string }) => run(async () => {
    if (!graph.hasNode(n.id)) merge(await graphApi.expand(caseId, n.id));
    setSelected(n.id);
    focusRef.current([n.id]);
  }), [caseId, graph, merge, run]);

  const findPath = useCallback((source: string, target: string) => run(async () => {
    const p = await graphApi.path(caseId, source, target);
    if (!p.nodes.length) throw new Error("No connection within 6 steps");
    merge(p);
    setPath(new Set([...p.nodes.map((n) => n.id), ...p.edges.map((e) => e.id)]));
    focusRef.current(p.nodes.map((n) => n.id));
  }), [caseId, merge, run]);

  const toggleType = useCallback((t: NodeType) => setHidden((h) => {
    const next = new Set(h);
    if (next.has(t)) next.delete(t); else next.add(t);
    return next;
  }), []);

  /** What reagraph draws: sized per type, coloured by type or Louvain cluster, hidden types left out. */
  const view = useMemo(() => {
    const community: Record<string, number> = colorMode === "community" && graph.order > 1 && graph.size > 0
      ? louvain(graph) : {};
    const max: Partial<Record<NodeType, number>> = {};
    graph.forEachNode((_, a) => { max[a.nodeType as NodeType] = Math.max(max[a.nodeType as NodeType] ?? 1, a.weight); });
    const nodes: RagNode[] = [];
    graph.forEachNode((id, a) => {
      const type = a.nodeType as NodeType;
      if (hidden.has(type)) return;
      const [lo, hi] = SIZE[type];
      const t = Math.log1p(a.weight) / Math.log1p(max[type] ?? 1);
      const c = community[id] ?? 0;
      nodes.push({
        id, label: shorten(a.label, 26), subLabel: subLabel(type, a.props),
        fill: colorMode === "community" ? COMMUNITY[c % COMMUNITY.length] : NODE_COLOR[type],
        data: { size: lo + (hi - lo) * (Number.isFinite(t) ? t : 0), type, community: `Cluster ${c + 1}` },
      });
    });
    const shown = new Set(nodes.map((n) => n.id));
    // Organizations all write to each other; draw only each one's strongest links so the shape shows.
    const backbone = new Set<string>();
    graph.forEachNode((id, a) => {
      if (a.nodeType !== "Organization") return;
      graph.edges(id).filter((e) => graph.getEdgeAttribute(e, "relType") === "COMMUNICATES")
        .sort((x, y) => graph.getEdgeAttribute(y, "weight") - graph.getEdgeAttribute(x, "weight"))
        .slice(0, ORG_LINKS).forEach((e) => backbone.add(e));
    });
    const edges: RagEdge[] = [];
    graph.forEachEdge((id, a, s, t) => {
      if (a.relType === "COMMUNICATES" && !backbone.has(id)) return;
      if (shown.has(s) && shown.has(t)) edges.push({ id, source: s, target: t, label: String(a.relType).toLowerCase(),
        size: Math.min(0.6 + Math.log1p(a.weight) / 2, 3) });
    });
    return { nodes, edges };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [graph, version, hidden, colorMode]);

  /** Highlight: a found path, else the hovered or selected node and its neighbours. */
  const actives = useMemo(() => {
    if (path) return [...path];
    const focus = hovered ?? selected;
    if (!focus || !graph.hasNode(focus)) return [];
    return [focus, ...graph.neighbors(focus), ...graph.edges(focus)];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [graph, version, hovered, selected, path]);

  const counts = useMemo(() => {
    const c: Partial<Record<NodeType, number>> = {};
    graph.forEachNode((_, a) => { c[a.nodeType as NodeType] = (c[a.nodeType as NodeType] ?? 0) + 1; });
    return c;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [graph, version]);

  return {
    graph, version, view, actives, trail, selected, setSelected, setHovered, path, clearPath: () => setPath(null),
    colorMode, setColorMode, layout, setLayout, hidden, toggleType, busy, error, counts, focusRef,
    loadOverview, expand, reveal, findPath,
  };
}

export type Explorer = ReturnType<typeof useGraphExplorer>;
