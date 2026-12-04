"use client";
import { useCallback, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ReactFlow,
  Background,
  Controls,
  Handle,
  Position,
  useNode,
  type Node,
  type NodeProps,
  type Edge,
  type OnNodesChange,
} from "@xyflow/react";
import { showNumber, titleCase, ingredient } from "@/lib/domain";
import type { Graph, Run } from "@/types/api";
export interface CardData extends Record<string, unknown> {
  label: string;
  kind: string;
  detail: string;
  mark?: string;
  expand?: () => void;
  expanded?: boolean;
}
export type CardNode = { id: string; data: CardData };
export type Connection = {
  from_node_id: string;
  to_node_id: string;
  type: string;
  mark?: string;
};
const marks: Record<string, string> = {
  added: "+ ADDED",
  removed: "− REMOVED",
  modified: "~ MODIFIED",
  adapted: "SUBSTITUTE active",
  texture: "IDDSI adaptation",
};
function Card({ id }: NodeProps<Node<CardData>>) {
  const data = useNode<Node<CardData>>(id)?.data;
  if (!data) return null;
  return (
    <div data-kind={data.kind} className={"flow-card " + (data.mark ?? "")}>
      <Handle type="target" position={Position.Left} />
      <small>{data.kind}</small>
      <strong>{data.label}</strong>
      <code>{data.detail}</code>
      {data.mark && <small>{marks[data.mark]}</small>}
      {data.expand && (
        <button aria-expanded={data.expanded} onClick={data.expand}>
          {data.expanded ? "Collapse" : "Expand"} sub-recipe
        </button>
      )}
      <Handle type="source" position={Position.Right} />
    </div>
  );
}
const nodeTypes = {
  IngredientNodeCard: Card,
  ProcessNodeCard: Card,
  SubRecipeNodeCard: Card,
  ConsumptionNodeCard: Card,
  RunNodeCard: Card,
};
const cardTypes: Record<string, keyof typeof nodeTypes> = {
  INGREDIENT: "IngredientNodeCard",
  PROCESS: "ProcessNodeCard",
  SUB_RECIPE: "SubRecipeNodeCard",
  CONSUMPTION: "ConsumptionNodeCard",
};
export function recipeNodes(
  graph: Graph,
  marks: Record<string, string> = {},
  expand?: (id: string) => void,
  isOpen?: (id: string) => boolean,
): CardNode[] {
  return graph.nodes.map((n) => ({
    id: n.node_id,
    data: {
      label:
        n.type === "INGREDIENT"
          ? ingredient(n.concept_uri)
          : titleCase(n.node_id),
      kind: n.type,
      mark: marks[n.node_id],
      detail:
        n.type === "INGREDIENT"
          ? showNumber(n.quantity) + " " + n.si_unit
          : n.type === "PROCESS"
            ? titleCase(n.hardware_capability)
            : n.type === "SUB_RECIPE"
              ? n.recipe_uri
              : showNumber(n.servings) + " servings",
      expand:
        n.type === "SUB_RECIPE" && expand ? () => expand(n.node_id) : undefined,
      expanded: isOpen?.(n.node_id),
    },
  }));
}
export function GraphCanvas({
  cards,
  links,
  label,
}: {
  cards: CardNode[];
  links: Connection[];
  label: string;
}) {
  const [sizes, setSizes] = useState<Record<string, { width: number; height: number }>>({});
  const measureNodes = useCallback<OnNodesChange>((changes) => {
    setSizes((current) => {
      let next = current;
      for (const change of changes) {
        if (change.type !== "dimensions" || !change.dimensions) continue;
        const { width, height } = change.dimensions;
        if (!width || !height) continue;
        if (current[change.id]?.width === width && current[change.id]?.height === height) continue;
        if (next === current) next = { ...current };
        next[change.id] = { width, height };
      }
      return next;
    });
  }, []);
  const ids = cards.map((c) => c.id),
    layoutNodes = ids.map((id) => ({ id, width: sizes[id]?.width ?? 0, height: sizes[id]?.height ?? 0 })),
    layoutEdges = links.map((e) => [e.from_node_id, e.to_node_id]),
    signature = JSON.stringify([layoutNodes, layoutEdges]);
  const layout = useQuery({
    queryKey: ["elk", signature],
    enabled: ids.every((id) => Boolean(sizes[id])),
    staleTime: Infinity,
    queryFn: async () => {
      const ELK = (await import("elkjs/lib/elk.bundled.js")).default;
      const graph = await new ELK().layout({
        id: "root",
        layoutOptions: {
          "elk.algorithm": "layered",
          "elk.direction": "RIGHT",
          "elk.spacing.nodeNode": "16",
          "elk.layered.spacing.nodeNodeBetweenLayers": "64",
        },
        // Wrapped labels, annotations and subrecipe controls have different heights.
        // Use React Flow's measured dimensions so adjacent nodes cannot cover them.
        children: layoutNodes,
        edges: layoutEdges.map(([from, to], i) => ({
          id: "e" + i,
          sources: [from],
          targets: [to],
        })),
      });
      return Object.fromEntries(
        (graph.children ?? []).map((n) => [n.id, { x: n.x ?? 0, y: n.y ?? 0 }]),
      );
    },
  });
  const edges: Edge[] = links.map((e, i) => ({
    id: e.type + i,
    source: e.from_node_id,
    target: e.to_node_id,
    label: e.mark ? marks[e.mark] : e.type === "PRECEDES" ? undefined : e.type,
    style: {
      stroke:
        e.mark === "removed"
          ? "var(--flag)"
          : e.mark === "added"
            ? "var(--leaf)"
            : e.type === "SUBSTITUTE"
              ? "var(--gold)"
              : "var(--muted)",
      strokeDasharray:
        e.type === "SUBSTITUTE" || e.mark === "removed" ? "6 4" : undefined,
    },
  }));
  return (
    <div aria-label={label}>
      <div className="graph" style={{ position: "relative" }}>
        <div
          style={{ height: "100%", opacity: layout.data ? 1 : 0 }}
          aria-hidden={!layout.data}
          inert={!layout.data}
        >
          <ReactFlow
            key={signature + (layout.data ? ":ready" : ":measuring")}
            nodes={cards.map((c, i) => ({
              ...c,
              type: cardTypes[c.data.kind] ?? "RunNodeCard",
              position: layout.data?.[c.id] ?? { x: i * 200, y: 0 },
            }))}
            onNodesChange={measureNodes}
            edges={edges}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.16, maxZoom: 1.1 }}
            minZoom={0.06}
            nodesDraggable={false}
            nodesConnectable={false}
          >
            <Background />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
        {!layout.data && (
          <p role="status" style={{ position: "absolute", top: 0, left: 16 }}>
            {layout.error ? "Graph layout unavailable" : "Laying out graph…"}
          </p>
        )}
      </div>
      <details>
        <summary>Accessible node and edge list</summary>
        <ul>
          {cards.map((c) => (
            <li key={c.id}>
              {c.data.kind} · {c.data.label} · {c.data.detail}{" "}
              {marks[c.data.mark ?? ""]}
            </li>
          ))}
        </ul>
        <ul>
          {links.map((e, i) => (
            <li key={i}>
              {e.from_node_id} → {e.to_node_id} · {e.type}
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}
export function RunGraphCanvas({ run }: { run: Run }) {
  const { cards, links } = useMemo(() => {
    const nodes = run.merged_graph.nodes,
      zones = [...new Set(nodes.map((n) => n.zone_id).filter(Boolean))];
    return {
      cards: [
        ...nodes.map((n) => ({
          id: n.id,
          data: {
            kind: n.type,
            label: titleCase(n.step?.node_id ?? n.id),
            detail:
              n.order_ids.join(" + ") +
              " · " +
              (n.mass_g == null ? n.zone_id : showNumber(n.mass_g) + " g"),
          },
        })),
        ...zones.map((z) => ({
          id: "zone:" + z,
          data: { kind: "Zone", label: z, detail: "Service zone" },
        })),
      ],
      links: [
        ...run.merged_graph.edges,
        ...nodes
          .filter(
            (n) =>
              !run.merged_graph.edges.some((e) => e.from_node_id === n.id) &&
              n.zone_id,
          )
          .map((n) => ({
            type: "SERVICE",
            from_node_id: n.id,
            to_node_id: "zone:" + n.zone_id,
          })),
      ],
    };
  }, [run]);
  return (
    <GraphCanvas cards={cards} links={links} label="Merged kitchen run graph" />
  );
}
