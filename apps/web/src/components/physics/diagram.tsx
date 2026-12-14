"use client";
import { useId } from "react";

type Node = { node_id: string; type: string; uo_id?: string };
type Edge = { from_node_id: string; to_node_id: string; type?: string };
type Props = {
  nodes: Node[];
  edges: Edge[];
  selected: string;
  onSelect: (id: string) => void;
  flagged: Set<string>;
  changed?: Set<string>;
};

export function RecipeDiagram({
  nodes,
  edges,
  selected,
  onSelect,
  flagged,
  changed,
}: Props) {
  const marker = useId().replaceAll(":", "");
  const byId = new Map(nodes.map((n) => [n.node_id, n]));
  const depth = new Map(nodes.map((n) => [n.node_id, 0]));
  const children = new Map(nodes.map((n) => [n.node_id, [] as string[]]));
  const counts = new Map(nodes.map((n) => [n.node_id, 0]));
  for (const e of edges) {
    if (
      e.type === "SUBSTITUTE" ||
      !byId.has(e.from_node_id) ||
      !byId.has(e.to_node_id)
    )
      continue;
    children.get(e.from_node_id)!.push(e.to_node_id);
    counts.set(e.to_node_id, counts.get(e.to_node_id)! + 1);
  }
  const queue = nodes
    .filter((n) => counts.get(n.node_id) === 0)
    .map((n) => n.node_id);
  for (let i = 0; i < queue.length; i++) {
    const id = queue[i];
    for (const child of children.get(id)!) {
      depth.set(child, Math.max(depth.get(child)!, depth.get(id)! + 1));
      const pending = counts.get(child)! - 1;
      counts.set(child, pending);
      if (!pending) queue.push(child);
    }
  }
  const rows = new Map<number, number>();
  const pos = new Map(
    nodes.map((n) => {
      const col = depth.get(n.node_id)!,
        row = rows.get(col) ?? 0;
      rows.set(col, row + 1);
      return [n.node_id, { x: 18 + col * 155, y: 18 + row * 63 }];
    }),
  );
  const width = 155 * (1 + Math.max(0, ...depth.values())) + 24;
  const height = 63 * Math.max(1, ...rows.values()) + 22;
  return (
    <div className="diagram-scroll" aria-label="Scrollable recipe graph">
      <svg
        width={width}
        height={height}
        role="group"
        aria-label="Select a recipe node"
      >
        <defs>
          <marker
            id={marker}
            markerWidth="6"
            markerHeight="6"
            refX="5"
            refY="3"
            orient="auto"
          >
            <path d="M0,0 L6,3 L0,6" fill="currentColor" />
          </marker>
        </defs>
        {edges.map((e, i) => {
          const a = pos.get(e.from_node_id),
            b = pos.get(e.to_node_id);
          if (!a || !b) return null;
          const mid = (a.x + 120 + b.x) / 2;
          return (
            <path
              key={i}
              d={`M${a.x + 120} ${a.y + 21} C${mid} ${a.y + 21} ${mid} ${b.y + 21} ${b.x - 3} ${b.y + 21}`}
              stroke="currentColor"
              fill="none"
              strokeDasharray={e.type === "SUBSTITUTE" ? "4 3" : undefined}
              opacity=".55"
              markerEnd={`url(#${marker})`}
            />
          );
        })}
        {nodes.map((n) => {
          const { x, y } = pos.get(n.node_id)!;
          return (
            <g
              key={n.node_id}
              transform={`translate(${x} ${y})`}
              className="diagram-node"
              tabIndex={0}
              role="button"
              aria-pressed={selected === n.node_id}
              aria-label={n.node_id}
              onClick={() => onSelect(n.node_id)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(n.node_id);
                }
              }}
            >
              <title>{n.node_id}</title>
              <rect
                width="120"
                height="42"
                rx="3"
                stroke="currentColor"
                strokeWidth={selected === n.node_id ? 2.5 : 1}
                fill={
                  flagged.has(n.node_id)
                    ? "#f7dbbf"
                    : changed?.has(n.node_id)
                      ? "#cbe8d5"
                      : "var(--surface)"
                }
              />
              <text x="7" y="13" fontSize="9" fill="currentColor">
                {n.uo_id ?? n.type}
              </text>
              <text x="7" y="31" fontSize="12" fill="currentColor">
                {n.node_id.length > 15
                  ? n.node_id.slice(0, 14) + "…"
                  : n.node_id}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

type Series = Array<{ x: number; y: number }>;
export function Curve({
  points,
  title,
  xUnit,
  yUnit,
}: {
  points: Series;
  title: string;
  xUnit: string;
  yUnit: string;
}) {
  if (points.length < 2) return null;
  const minX = points[0].x,
    maxX = points.at(-1)!.x,
    maxY = Math.max(...points.map((p) => p.y)) || 1;
  return (
    <figure className="physics-curve">
      <figcaption>{title}</figcaption>
      <svg viewBox="0 0 320 120" role="img" aria-label={title}>
        <path d="M42 5v90h268" fill="none" stroke="currentColor" />
        <polyline
          points={points
            .map(
              (p) =>
                `${42 + (265 * (p.x - minX)) / (maxX - minX)},${95 - (85 * p.y) / maxY}`,
            )
            .join(" ")}
          stroke="var(--steel,#2f6690)"
          strokeWidth="3"
          fill="none"
        />
        <g fill="currentColor" fontSize="10">
          <text x="1" y="14">
            {maxY.toPrecision(3)}
          </text>
          <text x="14" y="96">
            0
          </text>
          <text x="40" y="111">
            {minX}
            {xUnit}
          </text>
          <text x="285" y="111">
            {maxX}
            {xUnit}
          </text>
          <text x="2" y="36">
            {yUnit}
          </text>
        </g>
      </svg>
    </figure>
  );
}
