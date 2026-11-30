// Reagraph (WebGL) view of the explorer's graph: click to inspect, double-click to drill down,
// hover to light up a neighbourhood. Labels use a bundled font so nothing loads from a CDN.
import { Component, useEffect, useRef, type ReactNode } from "react";
import { GraphCanvas as Reagraph, Sphere, lightTheme, type GraphCanvasRef, type NodeRenderer, type Theme } from "reagraph";
import labelFont from "@fontsource/instrument-sans/files/instrument-sans-latin-600-normal.woff?url";
import type { Explorer } from "../hooks/useGraphExplorer";

const MARK_FILL = "#f2c200";
const theme: Theme = {
  ...lightTheme,
  canvas: { background: "#e8ecf1" },
  node: {
    ...lightTheme.node,
    activeFill: MARK_FILL,
    opacity: 1,
    selectedOpacity: 1,
    inactiveOpacity: 0.18,
    label: { ...lightTheme.node.label, color: "#18202b", activeColor: "#18202b", stroke: "#e8ecf1", strokeColor: "#e8ecf1", strokeWidth: 3 },
    subLabel: { color: "#5b6575", activeColor: "#18202b", stroke: "#e8ecf1" },
  },
  ring: { fill: "#18202b", activeFill: "#f2c200" },
  edge: {
    ...lightTheme.edge,
    fill: "#a7b0bd",
    activeFill: "#5b6575",
    opacity: 0.35,
    selectedOpacity: 1,
    inactiveOpacity: 0.08,
    label: { ...lightTheme.edge.label, color: "#5b6575", activeColor: "#18202b", stroke: "#e8ecf1" },
  },
  arrow: { fill: "#9aa5b4", activeFill: "#18202b" },
  lasso: lightTheme.lasso,
  cluster: lightTheme.cluster && {
    ...lightTheme.cluster,
    stroke: "#b9c1cc",
    fill: "#f3f5f8",
    opacity: 0.6,
    label: { ...lightTheme.cluster.label, color: "#5b6575" },
  },
};

const MARK = "#f2c200";

/** A drawing error shows a message with a retry instead of blanking the page. */
class GraphErrorBoundary extends Component<{ resetKey: string; children: ReactNode }, { error: Error | null; key: string }> {
  state = { error: null as Error | null, key: this.props.resetKey };
  static getDerivedStateFromError(error: Error) { return { error }; }
  static getDerivedStateFromProps(p: { resetKey: string }, s: { key: string }) {
    return p.resetKey !== s.key ? { error: null, key: p.resetKey } : null;   // new layout or colours: try again
  }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="graph-error empty" role="alert">
        <h2>The graph could not be drawn</h2>
        <p>{this.state.error.message}</p>
        <button type="button" className="btn" onClick={() => this.setState({ error: null })}>Try again</button>
      </div>
    );
  }
}

/** Keep each node's type or cluster colour when highlighted; only the selected node turns highlighter yellow. */
const renderNode: NodeRenderer = ({ id, size, opacity, animated, node, active, selected }) => (
  <Sphere id={id} size={size} opacity={opacity} animated={animated} node={node} active={active} selected={selected}
    color={selected ? MARK : (node.fill as string)} />
);

export function GraphCanvas({ ex, onSelect }: { ex: Explorer; onSelect: (id: string | null) => void }) {
  const ref = useRef<GraphCanvasRef | null>(null);

  useEffect(() => {
    ex.focusRef.current = (ids: string[]) => {
      // wait for reagraph to place new nodes before moving the camera
      window.setTimeout(() => {
        if (ids.length > 1) ref.current?.fitNodesInView(ids, { animated: true });
        else ref.current?.centerGraph(ids, { animated: true });
      }, 900);
    };
  }, [ex.focusRef]);

  // A new layout places nodes at a different scale (ForceAtlas2 spreads far wider): refit once it settles.
  useEffect(() => {
    const t = window.setTimeout(() => ref.current?.fitNodesInView(undefined, { animated: true }), 1200);
    return () => window.clearTimeout(t);
  }, [ex.layout]);

  return (
    <div className="graph-stage">
      <div className="graph-canvas" role="img" aria-label="Case graph. Click a node to inspect it, double-click to drill down.">
        {ex.view.nodes.length > 0 && (
          <GraphErrorBoundary resetKey={`${ex.layout}-${ex.colorMode}`}>
          <Reagraph
            key={ex.layout}
            ref={ref}
            nodes={ex.view.nodes}
            edges={ex.view.edges}
            theme={theme}
            layoutType={ex.layout}
            sizingType="attribute"
            sizingAttribute="size"
            minNodeSize={6}
            maxNodeSize={30}
            labelType={ex.view.nodes.length <= 80 ? "nodes" : "auto"}
            labelFontUrl={labelFont}
            edgeArrowPosition="none"
            edgeInterpolation="linear"
            renderNode={renderNode}
            // reagraph allows clusters only with force-directed layouts; Atlas and Rings still colour by cluster
            clusterAttribute={ex.colorMode === "community" && ex.layout === "forceDirected2d" ? "community" : undefined}
            selections={ex.selected ? [ex.selected] : []}
            actives={ex.actives}
            draggable
            animated
            onNodeClick={(n) => onSelect(n.id)}
            onNodeDoubleClick={(n) => ex.expand(n.id)}
            onNodePointerOver={(n) => ex.setHovered(n.id)}
            onNodePointerOut={() => ex.setHovered(null)}
            onCanvasClick={() => { ex.clearPath(); onSelect(null); }}
          />
          </GraphErrorBoundary>
        )}
      </div>
      <div className="zoom" role="group" aria-label="Zoom">
        <button type="button" className="icon-btn" onClick={() => ref.current?.zoomIn()} aria-label="Zoom in">+</button>
        <button type="button" className="icon-btn" onClick={() => ref.current?.zoomOut()} aria-label="Zoom out">−</button>
        <button type="button" className="icon-btn" aria-label="Fit graph" onClick={() => ref.current?.fitNodesInView()}>⤢</button>
      </div>
    </div>
  );
}
