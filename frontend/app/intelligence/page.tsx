"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import cytoscape, { Core } from "cytoscape";
export type Node = {
  cluster: string;
  count?: number;
  id: string;
  type: string;
  label: string;
};
type Edge = {
  source: string;
  target: string;
  relation: string;
  identifier?: string;
};
export type Graph = {
  clusters?: { id: string; size: number; label: string }[];
  nodes: Node[];
  edges: Edge[];
  stats: { investigations: number; nodes: number; edges: number };
};
const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
import {
  Maximize,
  Minus,
  Plus,
  Network,
  List,
  ArrowUpRight,
} from "lucide-react";
import "./graph.css";

const colors: Record<string, string> = {
  investigation: "#800020",
  email: "#ad2c17",
  phone: "#9a5c13",
  url: "#12649a",
  payment: "#405d30",
};
const nightColors: Record<string, string> = {
  investigation: "#f6d47c",
  email: "#ff999d",
  phone: "#ffc782",
  url: "#87ccff",
  payment: "#b4db9f",
};
function NetworkMap({ graph }: { graph: Graph }) {
  const [dark, setDark] = useState(false);
  const palette = dark ? nightColors : colors;
  useEffect(() => {
    const sync = () =>
      setDark(document.documentElement.dataset.theme === "dark");
    sync();
    const observer = new MutationObserver(sync);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    return () => observer.disconnect();
  }, []);
  const [selected, select] = useState("");
  const [preferList, setList] = useState(() => window.innerWidth < 560);
  const canvas = useRef<HTMLDivElement>(null);
  const cy = useRef<Core | null>(null);
  const cases = graph.nodes.filter((n) => n.type === "investigation");
  const identifiers = graph.nodes.filter((n) => n.type !== "investigation");
  const current = graph.nodes.find((n) => n.id === selected);
  const links = graph.edges.filter(
    (e) => e.source === selected || e.target === selected,
  );
  const shared = graph.edges.filter((e) => e.relation === "SHARES_IDENTIFIER");
  const lookup = new Map(graph.nodes.map((n) => [n.id, n]));
  const rows = useMemo(() => {
    // Align both sides within each cluster, even when other clusters have many identifiers.
    const groups = new Map<string, [Node[], Node[]]>();
    for (const node of graph.nodes) {
      const pair: [Node[], Node[]] = groups.get(node.cluster) || [[], []];
      pair[node.type === "investigation" ? 0 : 1].push(node);
      groups.set(node.cluster, pair);
    }
    const positions = new Map<string, number>();
    let offset = 0;
    for (const pair of groups.values()) {
      const span = Math.max(pair[0].length, pair[1].length);
      pair.forEach((column) =>
        column.forEach((n, i) =>
          positions.set(n.id, offset + (span - column.length) / 2 + i),
        ),
      );
      offset += span;
    }
    return { positions, count: offset };
  }, [graph]);
  // Limit the canvas backing store on high-density displays.
  const large = rows.count > 48;
  const list = large || preferList;
  const height = Math.max(380, rows.count * 96 + 32);
  function reset() {
    const instance = cy.current;
    if (!instance) return;
    instance.nodes().positions((n) => n.data("home"));
    instance.reset();
    canvas.current?.parentElement?.scrollTo(0, 0);
    select("");
  }
  useEffect(() => {
    if (!canvas.current || list) return;
    const container = canvas.current;
    const instance = cytoscape({
      container,
      pixelRatio: Math.min(window.devicePixelRatio, 1.5),
      layout: { name: "preset", fit: false },
      minZoom: 0.3,
      maxZoom: 1.6,
      userZoomingEnabled: false,
      boxSelectionEnabled: false,
      autounselectify: true,
      style: [
        {
          selector: "node",
          style: {
            shape: "round-rectangle",
            height: 58,
            "background-color": dark ? "#222325" : "#ffffff",
            "border-color": "data(tint)",
            "border-width": 1.4,
            label: "data(caption)",
            "text-valign": "center",
            "text-halign": "center",
            "text-wrap": "ellipsis",
            "font-size": 14,
            "font-weight": 600,
            "font-family": "system-ui",
            color: dark ? "#f7f4eb" : "#301d20",
          },
        },
        {
          selector: "edge",
          style: {
            "curve-style": "unbundled-bezier",
            "control-point-distances": [0, 0],
            "control-point-weights": [0.28, 0.72],
            width: 2,
            "line-color": dark ? "#918e86" : "#b39683",
          },
        },
        {
          selector: "node[count > 1]",
          style: {
            "border-width": 3,
            "background-color": dark ? "#322e24" : "#f7f3ea",
          },
        },
        { selector: ".dim", style: { opacity: 0.28 } },
        {
          selector: "node.focus",
          style: {
            "border-width": 3,
            "background-color": dark ? "#624c20" : "#fbf0c4",
          },
        },
        {
          selector: "edge.focus",
          style: { "line-color": palette.investigation, width: 3 },
        },
      ],
    });
    cy.current = instance;
    const columns = [
      graph.nodes.filter((n) => n.type === "investigation"),
      graph.nodes.filter((n) => n.type !== "investigation"),
    ];
    // A shared identifier already connects the cases. Keep the derived pair links in the inspector.
    const edges = graph.edges.filter((e) => e.relation !== "SHARES_IDENTIFIER");
    instance.add(
      columns
        .flat()
        .map((n) => ({
          data: {
            ...n,
            tint: palette[n.type] || "#ccc",
            caption: (n.count && n.count > 1 ? n.count + "×  " : "") + n.label,
          },
        })),
    );
    instance.add(edges.map((e, i) => ({ data: { ...e, id: "edge-" + i } })));
    function layout() {
      instance.resize();
      const width = container.clientWidth;
      const box = Math.min(310, width * 0.39);
      instance.nodes().style({ width: box, "text-max-width": box - 26 + "px" });
      columns.forEach((column, side) =>
        column.forEach((n) => {
          const home = {
            x: width * (side ? 0.75 : 0.25),
            y:
              height / 2 +
              ((rows.positions.get(n.id) ?? 0) - (rows.count - 1) / 2) * 96,
          };
          instance.getElementById(n.id).data("home", home).position(home);
        }),
      );
      instance.reset();
    }
    layout();
    const observer = new ResizeObserver(layout);
    observer.observe(container);
    instance.on("tap", (e) =>
      select(
        e.target === instance
          ? ""
          : e.target.isNode()
            ? e.target.id()
            : e.target.target().id(),
      ),
    );
    return () => {
      observer.disconnect();
      instance.destroy();
      cy.current = null;
    };
  }, [graph, list, height, rows, dark, palette]);

  useEffect(() => {
    const instance = cy.current;
    if (!instance) return;
    instance.elements().removeClass("dim focus");
    if (!selected) return;
    if (!instance.getElementById(selected).length) {
      select("");
      return;
    }
    const node = instance.getElementById(selected);
    const near = node.closedNeighborhood();
    instance.elements().difference(near).addClass("dim");
    node.addClass("focus");
    near.edges().addClass("focus");
  }, [selected, list, graph, dark]);

  function zoom(scale: number) {
    const instance = cy.current;
    if (instance)
      instance.zoom({
        level: Math.min(1.6, Math.max(0.3, instance.zoom() * scale)),
        renderedPosition: {
          x: instance.width() / 2,
          y:
            (canvas.current?.parentElement?.scrollTop || 0) +
            Math.min(500, height) / 2,
        },
      });
  }
  function entry(n: Node) {
    return (
      <button
        className="entry"
        key={n.id}
        onClick={() => select(n.id)}
        aria-pressed={n.id === selected}
      >
        <small style={{ color: palette[n.type] }}>
          {n.type}
          {n.count && n.count > 1 ? ` · ${n.count} cases` : ""}
        </small>
        {n.label}
      </button>
    );
  }
  return (
    <section className="network">
      <div className="tools">
        <b>
          {cases.length} case{cases.length === 1 ? "" : "s"} ·{" "}
          {identifiers.length} identifier{identifiers.length === 1 ? "" : "s"} ·{" "}
          {shared.length} shared link{shared.length === 1 ? "" : "s"}
        </b>
        {large ? (
          <small>Filter to a smaller group to use the graph.</small>
        ) : (
          <button onClick={() => setList(!list)}>
            {list ? <Network /> : <List />}
            {list ? "Graph" : "List"}
          </button>
        )}
        {!list && (
          <>
            <button aria-label="Zoom out" onClick={() => zoom(0.8)}>
              <Minus />
            </button>
            <button aria-label="Zoom in" onClick={() => zoom(1.25)}>
              <Plus />
            </button>
            <button aria-label="Reset layout" onClick={reset}>
              <Maximize />
            </button>
          </>
        )}
      </div>
      <div className="plot">
        {list ? (
          <div className="entries">{graph.nodes.map(entry)}</div>
        ) : (
          <>
            <div className="lanes">
              <span>Investigations</span>
              <span>Identifiers</span>
            </div>
            <div className="viewport">
              <div
                ref={canvas}
                style={{ height }}
                aria-label="Evidence network"
              />
            </div>
            <div className="key">
              {Object.entries(palette).map(([type, color]) => (
                <span key={type}>
                  <i style={{ background: color }} />
                  {type === "url" ? "URL" : type}
                </span>
              ))}
            </div>
          </>
        )}
      </div>
      <aside aria-live="polite">
        <p className="eyebrow">{current?.type || "Connection details"}</p>
        {current ? (
          <>
            <h2>{current.label}</h2>
            {current.type === "investigation" && (
              <a
                href={
                  "/investigations/" + encodeURIComponent(current.id.slice(14))
                }
              >
                Open investigation <ArrowUpRight />
              </a>
            )}
            {current.count && current.count > 1 && (
              <p>
                This {current.type} appears in {current.count} active cases.
                Verify the context before inferring a common recruiter.
              </p>
            )}
            <p>
              {links.length} connection{links.length === 1 ? "" : "s"}
            </p>
            {links.map((e, i) => {
              const other = lookup.get(
                e.source === selected ? e.target : e.source,
              );
              return (
                other && (
                  <div key={i}>
                    {e.identifier && (
                      <small>
                        Shared via{" "}
                        {lookup.get(e.identifier)?.label || e.identifier}
                      </small>
                    )}
                    {entry(other)}
                  </div>
                )
              );
            })}
            <button onClick={() => select("")}>Clear selection</button>
          </>
        ) : (
          <>
            <Network size={32} />
            <h2>Trace a connection</h2>
            <p>
              Select a case or identifier to see its full name and all linked
              evidence.
            </p>
            <p>
              A thick outline marks repeated identifiers. Lines indicate exact
              matches only.
            </p>
            {!list && (
              <p>
                Drag nodes to rearrange them. Switch to List to browse by
                keyboard.
              </p>
            )}
            {shared.length > 0 && (
              <>
                <h3>Recurring identifiers</h3>
                {identifiers
                  .filter((n) => (n.count || 0) > 1)
                  .sort((a, b) => (b.count || 0) - (a.count || 0))
                  .slice(0, 5)
                  .map(entry)}
              </>
            )}
          </>
        )}
      </aside>
    </section>
  );
}
function Explorer({ graph }: { graph: Graph }) {
  const [query, setQuery] = useState(""),
    [type, setType] = useState(""),
    [repeat, setRepeat] = useState(false);
  const clusters = graph.clusters || [];
  const [cluster, setCluster] = useState(() => {
    const id = new URLSearchParams(window.location.search).get("case");
    const group = graph.nodes.find(
      (n) => n.id === "investigation:" + id,
    )?.cluster;
    return clusters.find((c) => c.id === group)?.id || "";
  });
  const result = useMemo(() => {
    const q = query.trim().toLowerCase();
    const pool = graph.nodes.filter((n) => !cluster || n.cluster === cluster);
    const cases = new Set(
      pool
        .filter(
          (n) =>
            n.type === "investigation" && n.label.toLowerCase().includes(q),
        )
        .map((n) => n.id),
    );
    const allowed = new Set(
      pool
        .filter(
          (n) =>
            n.type !== "investigation" &&
            (!type || type === n.type) &&
            (!repeat || (n.count || 0) > 1),
        )
        .map((n) => n.id),
    );
    const ids = new Set(
      pool
        .filter((n) => allowed.has(n.id) && n.label.toLowerCase().includes(q))
        .map((n) => n.id),
    );
    for (const e of graph.edges)
      if (cases.has(e.source) && allowed.has(e.target)) ids.add(e.target);
    const visible = new Set(ids);
    if (!type && !repeat) cases.forEach((id) => visible.add(id));
    for (const e of graph.edges) if (ids.has(e.target)) visible.add(e.source);
    return {
      ...graph,
      nodes: pool.filter((n) => visible.has(n.id)),
      edges: graph.edges.filter(
        (e) =>
          visible.has(e.source) &&
          visible.has(e.target) &&
          (!e.identifier || ids.has(e.identifier)),
      ),
    };
  }, [graph, query, cluster, type, repeat]);
  return (
    <>
      <div className="graphFilters">
        <input
          type="search"
          aria-label="Search graph"
          placeholder="Search cases or identifiers"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <select
          aria-label="Identifier type"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option value="">All identifiers</option>
          {Object.keys(colors)
            .slice(1)
            .map((k) => (
              <option key={k} value={k}>
                {k === "url"
                  ? "URL"
                  : k === "payment"
                    ? "Payment ID"
                    : k[0].toUpperCase() + k.slice(1)}
              </option>
            ))}
        </select>
        <select
          aria-label="Case cluster"
          value={cluster}
          onChange={(e) => setCluster(e.target.value)}
        >
          <option value="">All cases · {clusters.length} clusters</option>
          {clusters.map((c, i) => (
            <option key={c.id} value={c.id}>
              Group {i + 1} · {c.size} cases · {c.label}
            </option>
          ))}
        </select>
        <label>
          <input
            type="checkbox"
            checked={repeat}
            onChange={(e) => setRepeat(e.target.checked)}
          />
          Repeated only
        </label>
        <button
          onClick={() => {
            setQuery("");
            setType("");
            setCluster("");
            setRepeat(false);
          }}
        >
          Clear
        </button>
      </div>
      {result.nodes.length ? (
        <NetworkMap graph={result} />
      ) : (
        <p className="empty">No cases match these filters.</p>
      )}
    </>
  );
}
export default function Intelligence() {
  const [graph, setGraph] = useState<Graph>();
  const [error, setError] = useState(false);
  useEffect(() => {
    fetch(api + "/intelligence/graph")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(setGraph)
      .catch(() => setError(true));
  }, []);
  return (
    <main>
      <section className="intro">
        <h1>Connections between cases</h1>
        <p>
          Explore groups linked by shared contacts, URLs or payment IDs. Search
          includes the cases linked to each match.
        </p>
      </section>
      {error ? (
        <p role="alert">
          Could not load evidence. Check the backend connection.
        </p>
      ) : !graph ? (
        <p className="skeleton" role="status">
          Loading evidence…
        </p>
      ) : graph.nodes.length ? (
        <Explorer graph={graph} />
      ) : (
        <div className="empty">
          Check an offer to map shared emails, phone numbers and links.{" "}
          <a href="/workspace">Check an offer</a>
        </div>
      )}
    </main>
  );
}
