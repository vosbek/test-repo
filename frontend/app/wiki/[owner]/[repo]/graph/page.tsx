"use client";
import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { getGraph, GraphData } from "@/lib/api";
import Link from "next/link";

const KIND_COLORS: Record<string, string> = {
  class: "#3b82f6",
  function: "#10b981",
  method: "#6366f1",
  module: "#f59e0b",
  interface: "#ec4899",
};

export default function GraphPage() {
  const params = useParams();
  const owner = params.owner as string;
  const repo = params.repo as string;
  const svgRef = useRef<SVGSVGElement>(null);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [selectedNode, setSelectedNode] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getGraph(owner, repo)
      .then(setGraphData)
      .catch(() => setGraphData(null))
      .finally(() => setLoading(false));
  }, [owner, repo]);

  useEffect(() => {
    if (!graphData || !svgRef.current) return;

    const renderGraph = async () => {
      const d3 = await import("d3");
      const svg = d3.select(svgRef.current!);
      svg.selectAll("*").remove();

      const width = svgRef.current!.clientWidth || 900;
      const height = svgRef.current!.clientHeight || 600;

      const zoom = d3.zoom<SVGSVGElement, unknown>()
        .scaleExtent([0.1, 4])
        .on("zoom", (event) => {
          container.attr("transform", event.transform);
        });

      svg.call(zoom);
      const container = svg.append("g");

      // Sample nodes (limit for performance)
      const maxNodes = 150;
      const nodes = graphData.nodes.slice(0, maxNodes).map(n => ({ ...n }));
      const nodeIds = new Set(nodes.map(n => n.id));
      const links = graphData.edges
        .filter(e => nodeIds.has(e.source) && nodeIds.has(e.target))
        .slice(0, 300)
        .map(e => ({ source: e.source, target: e.target, kind: e.kind }));

      const simulation = d3.forceSimulation(nodes as d3.SimulationNodeDatum[])
        .force("link", d3.forceLink(links).id((d: d3.SimulationNodeDatum) => (d as { id: string }).id).distance(80))
        .force("charge", d3.forceManyBody().strength(-200))
        .force("center", d3.forceCenter(width / 2, height / 2))
        .force("collision", d3.forceCollide(30));

      // Links
      container.append("g")
        .selectAll("line")
        .data(links)
        .enter().append("line")
        .attr("stroke", "#374151")
        .attr("stroke-width", 1)
        .attr("stroke-opacity", 0.6);

      // Nodes
      const nodeGroup = container.append("g")
        .selectAll("g")
        .data(nodes)
        .enter().append("g")
        .style("cursor", "pointer")
        .call(
          d3.drag<SVGGElement, typeof nodes[number]>()
            .on("start", (event, d) => {
              if (!event.active) simulation.alphaTarget(0.3).restart();
              (d as d3.SimulationNodeDatum).fx = (d as d3.SimulationNodeDatum).x;
              (d as d3.SimulationNodeDatum).fy = (d as d3.SimulationNodeDatum).y;
            })
            .on("drag", (event, d) => {
              (d as d3.SimulationNodeDatum).fx = event.x;
              (d as d3.SimulationNodeDatum).fy = event.y;
            })
            .on("end", (event, d) => {
              if (!event.active) simulation.alphaTarget(0);
              (d as d3.SimulationNodeDatum).fx = null;
              (d as d3.SimulationNodeDatum).fy = null;
            })
        )
        .on("click", (_, d) => setSelectedNode(d.id));

      nodeGroup.append("circle")
        .attr("r", (d) => d.kind === "class" ? 10 : 6)
        .attr("fill", (d) => KIND_COLORS[d.kind] ?? "#6b7280")
        .attr("stroke", "#111827")
        .attr("stroke-width", 1.5);

      nodeGroup.append("text")
        .text((d) => d.name?.length > 20 ? d.name.slice(0, 18) + "…" : d.name)
        .attr("x", 12)
        .attr("y", 4)
        .attr("fill", "#9ca3af")
        .attr("font-size", "10px")
        .attr("font-family", "ui-monospace, monospace");

      const linkElements = container.selectAll("line");

      simulation.on("tick", () => {
        linkElements
          .attr("x1", (d) => ((d as d3.SimulationLinkDatum<d3.SimulationNodeDatum>).source as d3.SimulationNodeDatum).x ?? 0)
          .attr("y1", (d) => ((d as d3.SimulationLinkDatum<d3.SimulationNodeDatum>).source as d3.SimulationNodeDatum).y ?? 0)
          .attr("x2", (d) => ((d as d3.SimulationLinkDatum<d3.SimulationNodeDatum>).target as d3.SimulationNodeDatum).x ?? 0)
          .attr("y2", (d) => ((d as d3.SimulationLinkDatum<d3.SimulationNodeDatum>).target as d3.SimulationNodeDatum).y ?? 0);

        nodeGroup.attr("transform", (d) => `translate(${(d as d3.SimulationNodeDatum).x ?? 0},${(d as d3.SimulationNodeDatum).y ?? 0})`);
      });
    };

    renderGraph();
  }, [graphData]);

  const selectedNodeData = graphData?.nodes.find(n => n.id === selectedNode);

  return (
    <main className="min-h-screen bg-gray-950 flex flex-col">
      <div className="flex items-center gap-4 px-6 py-4 border-b border-gray-800 bg-gray-900">
        <Link href={`/wiki/${owner}/${repo}`} className="text-blue-400 text-sm hover:text-blue-300">
          ← {owner}/{repo}
        </Link>
        <h1 className="text-lg font-semibold text-white">Knowledge Graph</h1>
        {graphData && (
          <span className="text-gray-500 text-sm">
            {graphData.nodes.length} nodes · {graphData.edges.length} edges
          </span>
        )}
        <div className="flex items-center gap-3 ml-auto flex-wrap">
          {Object.entries(KIND_COLORS).map(([kind, color]) => (
            <div key={kind} className="flex items-center gap-1.5">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-gray-400 text-xs">{kind}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="flex-1 relative">
        {loading ? (
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="h-8 w-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : !graphData ? (
          <div className="absolute inset-0 flex items-center justify-center">
            <p className="text-gray-400">Knowledge graph not available. Generate a wiki first.</p>
          </div>
        ) : (
          <svg ref={svgRef} className="w-full h-[calc(100vh-60px)] bg-gray-950" />
        )}

        {selectedNodeData && (
          <div className="absolute bottom-4 left-4 bg-gray-900 border border-gray-700 rounded-xl p-4 max-w-xs shadow-xl">
            <div className="flex items-center gap-2 mb-2">
              <div
                className="w-3 h-3 rounded-full shrink-0"
                style={{ backgroundColor: KIND_COLORS[selectedNodeData.kind] ?? "#6b7280" }}
              />
              <span className="text-white font-semibold text-sm">{selectedNodeData.name}</span>
            </div>
            <p className="text-gray-500 text-xs font-mono">{selectedNodeData.kind}</p>
            <p className="text-gray-500 text-xs font-mono mt-1 truncate">{selectedNodeData.file_path}</p>
            <button
              onClick={() => setSelectedNode(null)}
              className="mt-3 text-xs text-gray-600 hover:text-gray-400"
            >
              Dismiss
            </button>
          </div>
        )}
      </div>
    </main>
  );
}
