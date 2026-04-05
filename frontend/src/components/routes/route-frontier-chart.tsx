// made by murari ambati
"use client";

import { useEffect, useRef } from "react";
import * as d3 from "d3";
import type { SimulationResult, PolicyPoint } from "@/types/simulation";
import { useSimulationStore } from "@/stores/simulation-store";

interface RouteFrontierChartProps {
  simulationResult: SimulationResult | null;
  isRunning: boolean;
}

/**
 * THE signature visualization of ScreenRoute.
 *
 * Plots screening policies on a benefit (cancer detection rate) vs
 * harm (false positive rate / overdiagnosis) plane. The Pareto frontier
 * is drawn as a curve. Guidelines are labeled. The user's personalized
 * optimal policy is highlighted.
 */
export function RouteFrontierChart({
  simulationResult,
  isRunning,
}: RouteFrontierChartProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const { selectPolicy } = useSimulationStore();

  useEffect(() => {
    if (!svgRef.current) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const margin = { top: 30, right: 120, bottom: 60, left: 70 };
    const width = 800 - margin.left - margin.right;
    const height = 500 - margin.top - margin.bottom;

    const g = svg
      .attr("viewBox", `0 0 800 500`)
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    // Demo data if no simulation result
    const frontierPoints: PolicyPoint[] = simulationResult?.frontierPoints ?? [
      { name: "No Screening", benefit: 0, harm: 0, isPareto: true, isPolicyRecommendation: false, intervalMonths: 0, modality: "none", supplementalModality: null, metadata: {} },
      { name: "Biennial 50-74", benefit: 0.62, harm: 0.08, isPareto: true, isPolicyRecommendation: false, intervalMonths: 24, modality: "mammogram", supplementalModality: null, metadata: {} },
      { name: "Annual 40-74", benefit: 0.78, harm: 0.15, isPareto: true, isPolicyRecommendation: false, intervalMonths: 12, modality: "mammogram", supplementalModality: null, metadata: {} },
      { name: "Annual + MRI", benefit: 0.92, harm: 0.22, isPareto: true, isPolicyRecommendation: false, intervalMonths: 12, modality: "mammogram", supplementalModality: "mri", metadata: {} },
    ];

    const guidelinePoints: PolicyPoint[] = simulationResult?.guidelinePoints ?? [
      { name: "USPSTF", benefit: 0.64, harm: 0.09, isPareto: false, isPolicyRecommendation: false, intervalMonths: 24, modality: "mammogram", supplementalModality: null, metadata: {} },
      { name: "ACS", benefit: 0.73, harm: 0.12, isPareto: false, isPolicyRecommendation: false, intervalMonths: 12, modality: "mammogram", supplementalModality: null, metadata: {} },
      { name: "ACR", benefit: 0.76, harm: 0.13, isPareto: false, isPolicyRecommendation: false, intervalMonths: 12, modality: "mammogram", supplementalModality: null, metadata: {} },
      { name: "NCCN", benefit: 0.82, harm: 0.17, isPareto: false, isPolicyRecommendation: false, intervalMonths: 12, modality: "mammogram", supplementalModality: "mri", metadata: {} },
    ];

    const personalizedPoint = simulationResult?.personalizedPoint ?? {
      name: "ScreenRoute",
      benefit: 0.80,
      harm: 0.11,
      isPareto: true,
      isPolicyRecommendation: true,
      intervalMonths: 18,
      modality: "mammogram",
      supplementalModality: null,
      metadata: {},
    };

    // Scales
    const xScale = d3.scaleLinear().domain([0, 0.35]).range([0, width]);
    const yScale = d3.scaleLinear().domain([0, 1.0]).range([height, 0]);

    // Axes
    g.append("g")
      .attr("transform", `translate(0,${height})`)
      .call(d3.axisBottom(xScale).ticks(7).tickFormat(d3.format(".0%")))
      .append("text")
      .attr("x", width / 2)
      .attr("y", 45)
      .attr("fill", "currentColor")
      .style("font-size", "13px")
      .text("Harm (False Positive Rate + Overdiagnosis)");

    g.append("g")
      .call(d3.axisLeft(yScale).ticks(5).tickFormat(d3.format(".0%")))
      .append("text")
      .attr("transform", "rotate(-90)")
      .attr("x", -height / 2)
      .attr("y", -50)
      .attr("fill", "currentColor")
      .style("font-size", "13px")
      .text("Benefit (Cancer Detection Rate)");

    // Pareto frontier curve
    const line = d3
      .line<PolicyPoint>()
      .x((d) => xScale(d.harm))
      .y((d) => yScale(d.benefit))
      .curve(d3.curveMonotoneX);

    const sortedFrontier = [...frontierPoints].sort((a, b) => a.harm - b.harm);

    g.append("path")
      .datum(sortedFrontier)
      .attr("fill", "none")
      .attr("stroke", "hsl(217, 91%, 60%)")
      .attr("stroke-width", 2.5)
      .attr("stroke-dasharray", "6,3")
      .attr("d", line);

    // Frontier area fill
    const area = d3
      .area<PolicyPoint>()
      .x((d) => xScale(d.harm))
      .y0(height)
      .y1((d) => yScale(d.benefit))
      .curve(d3.curveMonotoneX);

    g.append("path")
      .datum(sortedFrontier)
      .attr("fill", "hsla(217, 91%, 60%, 0.05)")
      .attr("d", area);

    // Frontier points
    g.selectAll(".frontier-dot")
      .data(frontierPoints)
      .join("circle")
      .attr("class", "frontier-dot")
      .attr("cx", (d) => xScale(d.harm))
      .attr("cy", (d) => yScale(d.benefit))
      .attr("r", 5)
      .attr("fill", "hsl(217, 91%, 60%)")
      .attr("stroke", "white")
      .attr("stroke-width", 2)
      .style("cursor", "pointer")
      .on("click", (_, d) => selectPolicy(d));

    // Guideline points
    g.selectAll(".guideline-dot")
      .data(guidelinePoints)
      .join("circle")
      .attr("class", "guideline-dot")
      .attr("cx", (d) => xScale(d.harm))
      .attr("cy", (d) => yScale(d.benefit))
      .attr("r", 6)
      .attr("fill", "hsl(210, 40%, 96%)")
      .attr("stroke", "hsl(215, 16%, 47%)")
      .attr("stroke-width", 2)
      .style("cursor", "pointer")
      .on("click", (_, d) => selectPolicy(d));

    // Guideline labels
    g.selectAll(".guideline-label")
      .data(guidelinePoints)
      .join("text")
      .attr("class", "guideline-label")
      .attr("x", (d) => xScale(d.harm) + 10)
      .attr("y", (d) => yScale(d.benefit) + 4)
      .text((d) => d.name)
      .style("font-size", "11px")
      .attr("fill", "hsl(215, 16%, 47%)");

    // Personalized policy (star)
    const starPath = d3.symbol().type(d3.symbolStar).size(200);
    g.append("path")
      .attr("d", starPath()!)
      .attr(
        "transform",
        `translate(${xScale(personalizedPoint.harm)},${yScale(personalizedPoint.benefit)})`,
      )
      .attr("fill", "hsl(142, 76%, 36%)")
      .attr("stroke", "white")
      .attr("stroke-width", 2)
      .style("cursor", "pointer")
      .on("click", () => selectPolicy(personalizedPoint));

    g.append("text")
      .attr("x", xScale(personalizedPoint.harm) + 14)
      .attr("y", yScale(personalizedPoint.benefit) + 5)
      .text("Your ScreenRoute")
      .style("font-size", "12px")
      .style("font-weight", "bold")
      .attr("fill", "hsl(142, 76%, 36%)");

    // Title
    g.append("text")
      .attr("x", width / 2)
      .attr("y", -10)
      .attr("text-anchor", "middle")
      .style("font-size", "15px")
      .style("font-weight", "600")
      .text("Benefit–Harm Frontier: Your Screening Route");
  }, [simulationResult, selectPolicy]);

  if (isRunning) {
    return (
      <div className="flex h-[500px] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto mb-4 h-12 w-12 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          <p className="text-muted-foreground">
            Running Monte Carlo simulation...
          </p>
        </div>
      </div>
    );
  }

  return <svg ref={svgRef} className="h-auto w-full" />;
}
