"""In-memory GraphRepository with the same results as the Neo4j one. For tests and offline UI work only."""

from collections import defaultdict, deque

from src.graph.constants import NodeType
from src.graph.schemas import Counts, GraphEdge, GraphNode, GraphPayload

PATH_RELS = {"EMAILED", "WORKS_AT", "SENT", "RECEIVED", "MENTIONS"}


class MemoryGraphRepository:
    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, dict]] = defaultdict(dict)                      # case -> id -> node
        self.edges: dict[str, dict[tuple[str, str, str], dict]] = defaultdict(dict)     # case -> (rel,a,b) -> props
        self.adj: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))

    async def write_nodes(self, case_id, label, rows):
        for r in rows:
            n = self.nodes[case_id].setdefault(r["id"], {"type": label, "props": {}})
            n["props"].update(r["props"])

    async def write_edges(self, case_id, rel, src, dst, rows):
        for r in rows:
            if r["a"] in self.nodes[case_id] and r["b"] in self.nodes[case_id]:
                self.edges[case_id].setdefault((rel, r["a"], r["b"]), {}).update(r["props"])
                self.adj[case_id][r["a"]].add((rel, r["a"], r["b"]))
                self.adj[case_id][r["b"]].add((rel, r["a"], r["b"]))

    async def clear(self, case_id):
        self.nodes.pop(case_id, None)
        self.edges.pop(case_id, None)
        self.adj.pop(case_id, None)

    # ---- helpers ----------------------------------------------------------------------------

    def _n(self, case, nid) -> GraphNode:
        n = self.nodes[case][nid]
        props = {k: v for k, v in n["props"].items() if k not in ("label", "weight")}
        return GraphNode(id=nid, type=n["type"], label=n["props"].get("label") or nid,
                         weight=n["props"].get("weight") or 1, props=props)

    def _e(self, case, key) -> GraphEdge:
        rel, a, b = key
        props = dict(self.edges[case][key])
        return GraphEdge(id=f"{rel}:{a}->{b}", source=a, target=b, type=rel, weight=props.pop("count", 1) or 1,
                         props=props)

    def _w(self, case, nid) -> float:
        return self.nodes[case][nid]["props"].get("weight") or 0

    def _rels(self, case, nid, rel, direction="both"):
        for key in self.adj[case].get(nid, ()):
            r, a, b = key
            if r != rel:
                continue
            if direction == "out" and a != nid or direction == "in" and b != nid:
                continue
            yield key, (b if a == nid else a)

    def _payload(self, case, ids, keys, focus=None, virtual=()):
        ids = list(dict.fromkeys(i for i in ids if i))
        keep = set(ids)
        edges = [self._e(case, k) for k in dict.fromkeys(keys) if k[1] in keep and k[2] in keep]
        edges += [GraphEdge(id=f"{t}:{a}->{b}", source=a, target=b, type=t, weight=w) for a, b, t, w in virtual]
        return GraphPayload(nodes=[self._n(case, i) for i in ids], edges=edges, focus=focus)

    # ---- reads -------------------------------------------------------------------------------

    async def overview(self, case_id, limit):
        orgs = sorted((i for i, n in self.nodes[case_id].items() if n["type"] == NodeType.ORGANIZATION),
                      key=lambda i: -self._w(case_id, i))[:limit]
        keys = [k for k in self.edges[case_id] if k[0] == "COMMUNICATES"]
        return self._payload(case_id, orgs, keys)

    async def expand(self, case_id, node_id, kind, rel, limit):
        c = case_id
        ids, keys, virtual = [node_id], [], []
        top = lambda pairs, score: sorted(pairs, key=score, reverse=True)[:limit]  # noqa: E731
        if kind == NodeType.ORGANIZATION:
            people = top(list(self._rels(c, node_id, "WORKS_AT", "in")), lambda kv: self._w(c, kv[1]))
            ids += [p for _, p in people]
            keys += [k for k, _ in people] + [k for k in self.edges[c] if k[0] == "EMAILED"]
        elif kind == NodeType.PERSON and rel == "people":
            ids += [o for _, o in self._rels(c, node_id, "WORKS_AT", "out")]
            keys += [k for k, _ in self._rels(c, node_id, "WORKS_AT", "out")]
            em = top(list(self._rels(c, node_id, "EMAILED")), lambda kv: self.edges[c][kv[0]].get("count", 0))
            ids += [q for _, q in em]
            keys += [k for k, _ in em]
        elif kind == NodeType.PERSON and rel == "messages":
            ms = list(self._rels(c, node_id, "SENT", "out")) + list(self._rels(c, node_id, "RECEIVED", "in"))
            ms = top(ms, lambda kv: self.nodes[c][kv[1]]["props"].get("sentAt") or "")
            ids += [m for _, m in ms]
            keys += [k for k, _ in ms]
        elif kind == NodeType.PERSON and rel == "entities":
            score: dict[str, float] = defaultdict(float)
            for _, m in self._rels(c, node_id, "SENT", "out"):
                for k, e in self._rels(c, m, "MENTIONS", "out"):
                    score[e] += self.edges[c][k].get("count", 1)
            best = sorted(score.items(), key=lambda kv: -kv[1])[:limit]
            ids += [e for e, _ in best]
            virtual = [(node_id, e, "MENTIONS", w) for e, w in best]
        elif kind == NodeType.MESSAGE:
            for rel_name, d in (("SENT", "in"), ("RECEIVED", "out"), ("IN_THREAD", "out"), ("MENTIONS", "out")):
                found = list(self._rels(c, node_id, rel_name, d))[:limit]
                ids += [o for _, o in found]
                keys += [k for k, _ in found]
        elif kind == NodeType.THREAD:
            ms = sorted(self._rels(c, node_id, "IN_THREAD", "in"),
                        key=lambda kv: self.nodes[c][kv[1]]["props"].get("sentAt") or "")[:limit]
            for k, m in ms:
                ids.append(m)
                keys.append(k)
                for sk, s in self._rels(c, m, "SENT", "in"):
                    ids.append(s)
                    keys.append(sk)
        elif kind == NodeType.ENTITY and rel == "entities":
            co = top(list(self._rels(c, node_id, "CO_MENTIONED")), lambda kv: self.edges[c][kv[0]].get("count", 0))
            ids += [f for _, f in co]
            keys += [k for k, _ in co]
        elif kind == NodeType.ENTITY and rel == "messages":
            ms = top(list(self._rels(c, node_id, "MENTIONS", "in")), lambda kv: self.edges[c][kv[0]].get("count", 0))
            ids += [m for _, m in ms]
            keys += [k for k, _ in ms]
        elif kind == NodeType.ENTITY and rel == "people":
            score = defaultdict(float)
            for k, m in self._rels(c, node_id, "MENTIONS", "in"):
                for _, p in self._rels(c, m, "SENT", "in"):
                    score[p] += self.edges[c][k].get("count", 1)
            best = sorted(score.items(), key=lambda kv: -kv[1])[:limit]
            ids += [p for p, _ in best]
            virtual = [(p, node_id, "MENTIONS", w) for p, w in best]
        return self._payload(c, ids, keys, focus=node_id, virtual=virtual)

    async def node(self, case_id, node_id):
        if node_id not in self.nodes[case_id]:
            return None
        degree: dict[str, int] = defaultdict(int)
        for rel, _, _ in self.adj[case_id].get(node_id, ()):
            degree[rel] += 1
        return self._n(case_id, node_id), dict(degree)

    async def path(self, case_id, source, target):
        c = case_id
        prev: dict[str, tuple | None] = {source: None}
        queue = deque([(source, 0)])
        while queue:
            cur, depth = queue.popleft()
            if cur == target or depth >= 6:
                continue
            for key in self.adj[c].get(cur, ()):
                if key[0] in PATH_RELS:
                    nxt = key[2] if key[1] == cur else key[1]
                    if nxt not in prev:
                        prev[nxt] = (cur, key)
                        queue.append((nxt, depth + 1))
        if target not in prev:
            return GraphPayload(nodes=[], edges=[])
        ids, keys, cur = [target], [], target
        while prev[cur]:
            cur, key = prev[cur]
            ids.append(cur)
            keys.append(key)
        return self._payload(c, list(reversed(ids)), keys, focus=source)

    async def find(self, case_id, q, limit):
        q = q.lower()
        hits = [i for i, n in self.nodes[case_id].items()
                if n["type"] in (NodeType.PERSON, NodeType.ORGANIZATION, NodeType.ENTITY)
                and q in str(n["props"].get("label", "")).lower()]
        hits.sort(key=lambda i: -self._w(case_id, i))
        return [self._n(case_id, i) for i in hits[:limit]]

    async def counts(self, case_id):
        cases = [case_id] if case_id else list(self.nodes)
        nodes: dict[str, int] = defaultdict(int)
        rels: dict[str, int] = defaultdict(int)
        for c in cases:
            for n in self.nodes[c].values():
                nodes[str(n["type"])] += 1
            for rel, _, _ in self.edges[c]:
                rels[rel] += 1
        return Counts(nodes=dict(nodes), relations=dict(rels))
