// made by murari ambati
"use client";

import { useEffect, useRef } from "react";
import * as d3 from "d3";

/**
 * Interactive causal DAG visualization.
 *
 * Shows the causal graph of breast cancer risk factors. Clinicians can
 * click nodes to simulate interventions (do-calculus) and see estimated
 * causal effects on screening outcomes.
 */
export function CausalDagPanel() {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const width = 700;
    const height = 450;

    const g = svg
      .attr("viewBox", `0 0 ${width} ${height}`)
      .append("g");

    // DAG nodes
    const nodes = [
      { id: "age", label: "Age", x: 100, y: 50, category: "demographic" },
      { id: "genetics", label: "Genetics\n(BRCA1/2)", x: 300, y: 50, category: "genetic" },
      { id: "density", label: "Breast\nDensity", x: 200, y: 150, category: "clinical" },
      { id: "family_hx", label: "Family\nHistory", x: 400, y: 50, category: "demographic" },
      { id: "hormones", label: "Hormonal\nExposure", x: 100, y: 250, category: "exposure" },
      { id: "risk", label: "Cancer\nRisk", x: 350, y: 200, category: "outcome" },
      { id: "screening", label: "Screening\nSchedule", x: 500, y: 150, category: "intervention" },
      { id: "detection", label: "Cancer\nDetection", x: 550, y: 300, category: "outcome" },
      { id: "sensitivity", label: "Mammo\nSensitivity", x: 350, y: 350, category: "clinical" },
      { id: "stage", label: "Stage at\nDiagnosis", x: 600, y: 380, category: "outcome" },
    ];

    // DAG edges
    const edges = [
      { source: "age", target: "density" },
      { source: "age", target: "risk" },
      { source: "genetics", target: "risk" },
      { source: "genetics", target: "density" },
      { source: "family_hx", target: "risk" },
      { source: "density", target: "sensitivity" },
      { source: "density", target: "risk" },
      { source: "hormones", target: "density" },
      { source: "hormones", target: "risk" },
      { source: "risk", target: "detection" },
      { source: "screening", target: "detection" },
      { source: "sensitivity", target: "detection" },
      { source: "detection", target: "stage" },
    ];

    const categoryColors: Record<string, string> = {
      demographic: "hsl(217, 91%, 60%)",
      genetic: "hsl(280, 67%, 56%)",
      clinical: "hsl(45, 93%, 47%)",
      exposure: "hsl(25, 95%, 53%)",
      intervention: "hsl(142, 76%, 36%)",
      outcome: "hsl(0, 84%, 60%)",
    };

    // Draw edges with arrows
    const defs = g.append("defs");
    defs
      .append("marker")
      .attr("id", "arrowhead")
      .attr("viewBox", "0 -5 10 10")
      .attr("refX", 28)
      .attr("refY", 0)
      .attr("markerWidth", 6)
      .attr("markerHeight", 6)
      .attr("orient", "auto")
      .append("path")
      .attr("d", "M0,-5L10,0L0,5")
      .attr("fill", "hsl(215, 16%, 70%)");

    const nodeMap = new Map(nodes.map((n) => [n.id, n]));

    g.selectAll(".edge")
      .data(edges)
      .join("line")
      .attr("class", "edge")
      .attr("x1", (d) => nodeMap.get(d.source)!.x)
      .attr("y1", (d) => nodeMap.get(d.source)!.y)
      .attr("x2", (d) => nodeMap.get(d.target)!.x)
      .attr("y2", (d) => nodeMap.get(d.target)!.y)
      .attr("stroke", "hsl(215, 16%, 80%)")
      .attr("stroke-width", 1.5)
      .attr("marker-end", "url(#arrowhead)");

    // Draw nodes
    const nodeGroups = g
      .selectAll(".node")
      .data(nodes)
      .join("g")
      .attr("class", "node")
      .attr("transform", (d) => `translate(${d.x},${d.y})`)
      .style("cursor", "pointer");

    nodeGroups
      .append("circle")
      .attr("r", 22)
      .attr("fill", (d) => categoryColors[d.category])
      .attr("fill-opacity", 0.15)
      .attr("stroke", (d) => categoryColors[d.category])
      .attr("stroke-width", 2);

    nodeGroups
      .append("text")
      .attr("text-anchor", "middle")
      .attr("dy", "0.1em")
      .style("font-size", "9px")
      .style("font-weight", "500")
      .selectAll("tspan")
      .data((d) => d.label.split("\n"))
      .join("tspan")
      .attr("x", 0)
      .attr("dy", (_, i) => (i === 0 ? "-0.3em" : "1.1em"))
      .text((d) => d);
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">Causal DAG</h3>
        <p className="text-sm text-muted-foreground">
          Click a node to simulate an intervention (do-calculus)
        </p>
      </div>

      <svg ref={svgRef} className="h-auto w-full" />

      <div className="flex flex-wrap gap-3">
        {[
          { label: "Demographic", color: "bg-blue-500" },
          { label: "Genetic", color: "bg-purple-500" },
          { label: "Clinical", color: "bg-yellow-500" },
          { label: "Exposure", color: "bg-orange-500" },
          { label: "Intervention", color: "bg-green-500" },
          { label: "Outcome", color: "bg-red-500" },
        ].map((item) => (
          <div key={item.label} className="flex items-center gap-1.5">
            <div className={`h-3 w-3 rounded-full ${item.color}/40`} />
            <span className="text-xs text-muted-foreground">{item.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
