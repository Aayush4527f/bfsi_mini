import { useState, useEffect, useRef, useCallback } from "react";
import {
    Landmark,
    ArrowRightLeft,
    User,
    MoveRight,
    AlertTriangle,
    X,
    BarChart3,
} from "lucide-react";

// ════════════════════════════════════════════════════════════
//  Color / style constants
// ════════════════════════════════════════════════════════════
const NODE_STYLES = {
    account: { bg: "#3b82f6", border: "#2563eb", text: "#fff", Icon: Landmark },
    transaction: { bg: "#f59e0b", border: "#d97706", text: "#fff", Icon: ArrowRightLeft },
    subject: { bg: "#8b5cf6", border: "#7c3aed", text: "#fff", Icon: User },
};

const RISK_COLORS = {
    high: "#ef4444",
    critical: "#dc2626",
    medium: "#f59e0b",
    low: "#22c55e",
};

// ════════════════════════════════════════════════════════════
//  Improved force-directed layout
//  - Stronger repulsion to keep nodes well separated
//  - Edge-node repulsion: pushes non-endpoint nodes away
//    from edge lines so nodes never sit on top of edges
//  - Minimum distance enforcement
// ════════════════════════════════════════════════════════════

function pointToSegmentDist(px, py, ax, ay, bx, by) {
    const dx = bx - ax;
    const dy = by - ay;
    const lenSq = dx * dx + dy * dy;
    if (lenSq === 0) return Math.sqrt((px - ax) ** 2 + (py - ay) ** 2);
    let t = ((px - ax) * dx + (py - ay) * dy) / lenSq;
    t = Math.max(0, Math.min(1, t));
    const cx = ax + t * dx;
    const cy = ay + t * dy;
    return Math.sqrt((px - cx) ** 2 + (py - cy) ** 2);
}

function forceLayout(nodes, edges, width, height) {
    if (!nodes.length) return {};

    const N = nodes.length;
    const area = width * height;
    const k = Math.sqrt(area / Math.max(N, 1)) * 1.1;
    const MIN_DIST = 100;
    const EDGE_NODE_REPEL = 110;
    const MAIN_ITERS = 250;
    const POST_ITERS = 100;           // dedicated edge-separation pass

    const pos = {};
    nodes.forEach((n, i) => {
        pos[n.id] = { x: 0, y: 0, vx: 0, vy: 0 };
    });

    // ── Initial placement: spread by type in well-separated rows ──
    const byType = { subject: [], account: [], transaction: [] };
    nodes.forEach((n) => { (byType[n.type] || byType.account).push(n); });

    const rowGap = height / (Object.keys(byType).length + 1);
    let rowY = rowGap * 0.8;
    for (const type of ["subject", "account", "transaction"]) {
        const group = byType[type] || [];
        if (!group.length) { rowY += rowGap; continue; }
        const usableW = width - 200;
        const spacing = usableW / Math.max(group.length, 1);
        group.forEach((n, i) => {
            pos[n.id].x = 100 + spacing * (i + 0.5);
            pos[n.id].y = rowY;
        });
        rowY += rowGap;
    }

    // ══════════════════════════════════════════════════════
    //  Phase 1: Main force simulation
    // ══════════════════════════════════════════════════════
    for (let iter = 0; iter < MAIN_ITERS; iter++) {
        const cooling = 1 - iter / MAIN_ITERS;
        const temp = k * cooling * 1.2;

        // Node-node repulsion
        for (let i = 0; i < N; i++) {
            for (let j = i + 1; j < N; j++) {
                const a = pos[nodes[i].id];
                const b = pos[nodes[j].id];
                let dx = a.x - b.x;
                let dy = a.y - b.y;
                let dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 1) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; dist = 1; }
                let force = (k * k) / dist;
                if (dist < MIN_DIST) force += (MIN_DIST - dist) * 5;
                const fx = (dx / dist) * force * cooling;
                const fy = (dy / dist) * force * cooling;
                a.vx += fx; a.vy += fy;
                b.vx -= fx; b.vy -= fy;
            }
        }

        // Edge attraction (mild)
        edges.forEach((e) => {
            const a = pos[e.source]; const b = pos[e.target];
            if (!a || !b) return;
            const dx = a.x - b.x; const dy = a.y - b.y;
            const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 1);
            const force = (dist * dist) / k;
            const fx = (dx / dist) * force * cooling * 0.025;
            const fy = (dy / dist) * force * cooling * 0.025;
            a.vx -= fx; a.vy -= fy;
            b.vx += fx; b.vy += fy;
        });

        // Edge-node repulsion during main sim
        _applyEdgeNodeRepulsion(nodes, edges, pos, EDGE_NODE_REPEL, 2.0 * cooling);

        // Apply velocities
        _applyVelocities(nodes, pos, temp, width, height);
    }

    // ══════════════════════════════════════════════════════
    //  Phase 2: Post-processing — ONLY edge-node repulsion
    //  No attraction forces, so nodes only move AWAY from
    //  edges they don't belong to. Guaranteed to separate.
    // ══════════════════════════════════════════════════════
    for (let iter = 0; iter < POST_ITERS; iter++) {
        const cooling = 1 - iter / POST_ITERS;

        // Mild node-node repulsion to prevent collisions during adjustment
        for (let i = 0; i < N; i++) {
            for (let j = i + 1; j < N; j++) {
                const a = pos[nodes[i].id]; const b = pos[nodes[j].id];
                let dx = a.x - b.x; let dy = a.y - b.y;
                let dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < MIN_DIST && dist > 0) {
                    const push = (MIN_DIST - dist) * 1.5 * cooling;
                    const ux = dx / dist; const uy = dy / dist;
                    a.vx += ux * push; a.vy += uy * push;
                    b.vx -= ux * push; b.vy -= uy * push;
                }
            }
        }

        // Strong edge-node repulsion
        _applyEdgeNodeRepulsion(nodes, edges, pos, EDGE_NODE_REPEL, 3.0 * cooling);

        _applyVelocities(nodes, pos, k * cooling * 0.8, width, height);
    }

    // ══════════════════════════════════════════════════════
    //  Phase 3: Final nudge — any still-overlapping nodes
    //  get forcibly relocated perpendicular to the edge
    // ══════════════════════════════════════════════════════
    const FINAL_CLEAR = 60; // nodes must be at least this far from non-incident edges
    edges.forEach((e) => {
        const a = pos[e.source]; const b = pos[e.target];
        if (!a || !b) return;
        nodes.forEach((n) => {
            if (n.id === e.source || n.id === e.target) return;
            const p = pos[n.id];
            const d = pointToSegmentDist(p.x, p.y, a.x, a.y, b.x, b.y);
            if (d < FINAL_CLEAR) {
                // Force-push to exactly FINAL_CLEAR distance
                const edgeDx = b.x - a.x; const edgeDy = b.y - a.y;
                const lenSq = edgeDx * edgeDx + edgeDy * edgeDy;
                let t = lenSq > 0 ? ((p.x - a.x) * edgeDx + (p.y - a.y) * edgeDy) / lenSq : 0;
                t = Math.max(0, Math.min(1, t));
                const cx = a.x + t * edgeDx; const cy = a.y + t * edgeDy;
                let awayX = p.x - cx; let awayY = p.y - cy;
                const awayLen = Math.sqrt(awayX * awayX + awayY * awayY);
                if (awayLen > 0.1) {
                    awayX /= awayLen; awayY /= awayLen;
                } else {
                    const el = Math.max(Math.sqrt(lenSq), 1);
                    awayX = -edgeDy / el; awayY = edgeDx / el;
                }
                p.x = cx + awayX * (FINAL_CLEAR + 10);
                p.y = cy + awayY * (FINAL_CLEAR + 10);
                p.x = Math.max(80, Math.min(width - 80, p.x));
                p.y = Math.max(80, Math.min(height - 80, p.y));
            }
        });
    });

    return pos;
}

/* ── Helper: push non-endpoint nodes away from edges ── */
function _applyEdgeNodeRepulsion(nodes, edges, pos, threshold, strength) {
    const N = nodes.length;
    edges.forEach((e) => {
        const a = pos[e.source]; const b = pos[e.target];
        if (!a || !b) return;
        const edgeDx = b.x - a.x; const edgeDy = b.y - a.y;
        const lenSq = edgeDx * edgeDx + edgeDy * edgeDy;
        for (let ni = 0; ni < N; ni++) {
            const nid = nodes[ni].id;
            if (nid === e.source || nid === e.target) continue;
            const p = pos[nid];
            const d = pointToSegmentDist(p.x, p.y, a.x, a.y, b.x, b.y);
            if (d < threshold) {
                let t = lenSq > 0 ? ((p.x - a.x) * edgeDx + (p.y - a.y) * edgeDy) / lenSq : 0;
                t = Math.max(0, Math.min(1, t));
                const cx = a.x + t * edgeDx;
                const cy = a.y + t * edgeDy;
                let awayX = p.x - cx;
                let awayY = p.y - cy;
                const awayLen = Math.sqrt(awayX * awayX + awayY * awayY);
                if (awayLen > 0.5) {
                    awayX /= awayLen; awayY /= awayLen;
                } else {
                    const el = Math.max(Math.sqrt(lenSq), 1);
                    awayX = -edgeDy / el; awayY = edgeDx / el;
                }
                const f = (threshold - d) * strength;
                p.vx += awayX * f;
                p.vy += awayY * f;
            }
        }
    });
}

/* ── Helper: apply velocities with damping & bounds ── */
function _applyVelocities(nodes, pos, maxSpeed, width, height) {
    nodes.forEach((n) => {
        const p = pos[n.id];
        const speed = Math.sqrt(p.vx * p.vx + p.vy * p.vy);
        if (speed > maxSpeed) {
            p.vx = (p.vx / speed) * maxSpeed;
            p.vy = (p.vy / speed) * maxSpeed;
        }
        p.x += p.vx; p.y += p.vy;
        p.vx *= 0.78; p.vy *= 0.78;
        p.x = Math.max(80, Math.min(width - 80, p.x));
        p.y = Math.max(80, Math.min(height - 80, p.y));
    });
}

// ════════════════════════════════════════════════════════════
//  Detail panel component
// ════════════════════════════════════════════════════════════
function DetailPanel({ node, onClose }) {
    if (!node) return null;
    const style = NODE_STYLES[node.type] || NODE_STYLES.account;
    const details = node.details || {};
    const NodeIcon = style.Icon;

    return (
        <div
            className="absolute z-50 bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-600 rounded-xl shadow-2xl p-5 max-w-sm"
            style={{ top: 16, right: 16, minWidth: 280, animation: "fadeIn 0.2s ease" }}
        >
            <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                    <div className="w-7 h-7 rounded-full flex items-center justify-center" style={{ background: style.bg }}>
                        <NodeIcon size={14} color="#fff" />
                    </div>
                    <h4 className="text-base font-bold text-slate-800 dark:text-slate-100 capitalize">
                        {node.type}: {node.label}
                    </h4>
                </div>
                <button
                    onClick={onClose}
                    className="text-slate-400 hover:text-slate-700 dark:hover:text-white p-0.5"
                >
                    <X size={18} />
                </button>
            </div>
            <div className="space-y-1.5 text-sm">
                {Object.entries(details).map(([key, val]) => {
                    if (val == null || val === "" || (Array.isArray(val) && val.length === 0)) return null;
                    const display = Array.isArray(val) ? val.join(", ") : String(val);
                    return (
                        <div key={key} className="flex gap-2">
                            <span className="text-slate-500 dark:text-slate-400 font-medium min-w-[110px] capitalize">
                                {key.replace(/_/g, " ")}:
                            </span>
                            <span className="text-slate-800 dark:text-slate-200 break-all">{display}</span>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

// ════════════════════════════════════════════════════════════
//  Legend (icons instead of emojis)
// ════════════════════════════════════════════════════════════
function Legend() {
    return (
        <div className="flex flex-wrap gap-5 items-center text-xs text-slate-500 dark:text-slate-400 mb-4">
            {Object.entries(NODE_STYLES).map(([type, s]) => {
                const NodeIcon = s.Icon;
                return (
                    <div key={type} className="flex items-center gap-1.5">
                        <span
                            className="inline-flex items-center justify-center w-4 h-4 rounded-full"
                            style={{ background: s.bg }}
                        >
                            <NodeIcon size={9} color="#fff" />
                        </span>
                        <span className="capitalize">{type}</span>
                    </div>
                );
            })}
            <div className="flex items-center gap-1.5">
                <MoveRight size={16} className="text-slate-400" />
                <span>Money flow</span>
            </div>
        </div>
    );
}

// ════════════════════════════════════════════════════════════
//  Main component
// ════════════════════════════════════════════════════════════
export default function VisualizeTab({ results }) {
    const [graphData, setGraphData] = useState(null);
    const [positions, setPositions] = useState({});
    const [selected, setSelected] = useState(null);
    const [hoveredNode, setHoveredNode] = useState(null);
    const [dragging, setDragging] = useState(null);
    const svgRef = useRef(null);
    const containerRef = useRef(null);

    // Parse graph data from results
    useEffect(() => {
        if (!results?.graph_data) {
            setGraphData(null);
            return;
        }
        try {
            const parsed = typeof results.graph_data === "string"
                ? JSON.parse(results.graph_data)
                : results.graph_data;
            setGraphData(parsed);
            setSelected(null);
        } catch {
            setGraphData(null);
        }
    }, [results?.graph_data]);

    // Compute layout when graph changes
    useEffect(() => {
        if (!graphData?.nodes?.length) return;
        const w = containerRef.current?.clientWidth || 900;
        const h = Math.max(450, graphData.nodes.length * 50);
        const pos = forceLayout(graphData.nodes, graphData.edges || [], w, h);
        setPositions(pos);
    }, [graphData]);

    // Drag handlers
    const onMouseDown = useCallback((e, nodeId) => {
        e.stopPropagation();
        setDragging(nodeId);
    }, []);

    const onMouseMove = useCallback(
        (e) => {
            if (!dragging || !svgRef.current) return;
            const rect = svgRef.current.getBoundingClientRect();
            setPositions((prev) => ({
                ...prev,
                [dragging]: {
                    ...prev[dragging],
                    x: e.clientX - rect.left,
                    y: e.clientY - rect.top,
                },
            }));
        },
        [dragging],
    );

    const onMouseUp = useCallback(() => setDragging(null), []);

    if (!graphData || !graphData.nodes?.length) {
        return (
            <div className="text-center py-16">
                <BarChart3 size={48} className="mx-auto mb-4 text-slate-400 dark:text-slate-500" />
                <h3 className="text-lg font-semibold text-slate-700 dark:text-slate-300 mb-2">
                    No Graph Data Available
                </h3>
                <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
                    Run a SAR workflow first. The interactive transaction graph will appear here once the analysis is complete.
                </p>
            </div>
        );
    }

    const svgWidth = containerRef.current?.clientWidth || 900;
    const svgHeight = Math.max(450, graphData.nodes.length * 50);

    const nodeRadius = (node) => {
        if (node.type === "transaction") {
            const amt = node.details?.amount || 0;
            return Math.max(20, Math.min(38, 16 + Math.sqrt(amt) * 0.15));
        }
        if (node.type === "subject") return 28;
        return 26;
    };

    const nodeColor = (node) => {
        const base = NODE_STYLES[node.type] || NODE_STYLES.account;
        if (node.type === "account") {
            const riskFlags = node.details?.risk_flags || [];
            const riskScore = node.details?.risk_score;
            if (riskFlags.length > 2 || (riskScore && riskScore > 0.7)) return { ...base, bg: RISK_COLORS.high, border: "#b91c1c" };
            if (riskFlags.length > 0 || (riskScore && riskScore > 0.4)) return { ...base, bg: RISK_COLORS.medium, border: "#b45309" };
        }
        if (node.type === "transaction") {
            const riskFlags = node.details?.risk_flags || [];
            if (riskFlags.length > 0) return { ...base, bg: RISK_COLORS.high, border: "#b91c1c" };
        }
        return base;
    };

    return (
        <div className="space-y-4">
            <div className="flex items-center justify-between">
                <div>
                    <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                        <BarChart3 size={20} className="text-cyan-600 dark:text-cyan-400" />
                        Transaction Network Graph
                    </h3>
                    <p className="text-sm text-slate-500 dark:text-slate-400 mt-0.5">
                        Click any node to view details. Drag nodes to rearrange.
                    </p>
                </div>
                <div className="flex gap-3 text-xs text-slate-500 dark:text-slate-400">
                    <span className="bg-slate-100 dark:bg-slate-700 px-2.5 py-1 rounded-full font-medium flex items-center gap-1">
                        <Landmark size={11} /> {graphData.nodes.filter((n) => n.type === "account").length} Accounts
                    </span>
                    <span className="bg-slate-100 dark:bg-slate-700 px-2.5 py-1 rounded-full font-medium flex items-center gap-1">
                        <ArrowRightLeft size={11} /> {graphData.nodes.filter((n) => n.type === "transaction").length} Transactions
                    </span>
                    <span className="bg-slate-100 dark:bg-slate-700 px-2.5 py-1 rounded-full font-medium flex items-center gap-1">
                        <User size={11} /> {graphData.nodes.filter((n) => n.type === "subject").length} Subjects
                    </span>
                </div>
            </div>

            <Legend />

            <div ref={containerRef} className="relative border border-gray-200 dark:border-slate-600 rounded-xl overflow-hidden bg-gradient-to-br from-slate-50 to-slate-100 dark:from-slate-900 dark:to-slate-800">
                {/* fadeIn keyframe */}
                <style>{`@keyframes fadeIn { from { opacity: 0; transform: translateY(-8px); } to { opacity: 1; transform: translateY(0); } }`}</style>

                {/* Detail panel overlay */}
                {selected && (
                    <DetailPanel
                        node={graphData.nodes.find((n) => n.id === selected)}
                        onClose={() => setSelected(null)}
                    />
                )}

                <svg
                    ref={svgRef}
                    width="100%"
                    height={svgHeight}
                    viewBox={`0 0 ${svgWidth} ${svgHeight}`}
                    onMouseMove={onMouseMove}
                    onMouseUp={onMouseUp}
                    onMouseLeave={onMouseUp}
                    style={{ cursor: dragging ? "grabbing" : "default" }}
                >
                    <defs>
                        <marker id="arrowHead" viewBox="0 0 10 10" refX="30" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M0,0 L10,5 L0,10 Z" fill="#94a3b8" />
                        </marker>
                        <marker id="arrowHeadHi" viewBox="0 0 10 10" refX="30" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                            <path d="M0,0 L10,5 L0,10 Z" fill="#60a5fa" />
                        </marker>
                        {/* Colored arrow markers */}
                        <marker id="arrowSubject" viewBox="0 0 10 10" refX="30" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M0,0 L10,5 L0,10 Z" fill="#8b5cf6" />
                        </marker>
                        <marker id="arrowAccount" viewBox="0 0 10 10" refX="30" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M0,0 L10,5 L0,10 Z" fill="#3b82f6" />
                        </marker>
                        <marker id="arrowTransaction" viewBox="0 0 10 10" refX="30" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M0,0 L10,5 L0,10 Z" fill="#f59e0b" />
                        </marker>
                        <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%">
                            <feDropShadow dx="0" dy="2" stdDeviation="3" floodOpacity="0.18" />
                        </filter>
                        <filter id="glow">
                            <feGaussianBlur stdDeviation="4" result="blur" />
                            <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
                        </filter>
                    </defs>

                    {/* Edges — colored by source node type */}
                    {(graphData.edges || []).map((edge, i) => {
                        const from = positions[edge.source];
                        const to = positions[edge.target];
                        if (!from || !to) return null;
                        const isHighlighted = selected === edge.source || selected === edge.target
                            || hoveredNode === edge.source || hoveredNode === edge.target;

                        // Determine color by source node type prefix
                        let edgeColor = "#94a3b8";
                        let arrowId = "arrowHead";
                        if (edge.source.startsWith("subj_")) {
                            edgeColor = "#8b5cf6"; arrowId = "arrowSubject";   // purple
                        } else if (edge.source.startsWith("acct_")) {
                            edgeColor = "#3b82f6"; arrowId = "arrowAccount";   // blue
                        } else if (edge.source.startsWith("txn_")) {
                            edgeColor = "#f59e0b"; arrowId = "arrowTransaction"; // amber
                        }

                        return (
                            <line
                                key={`edge-${i}`}
                                x1={from.x}
                                y1={from.y}
                                x2={to.x}
                                y2={to.y}
                                stroke={isHighlighted ? "#60a5fa" : edgeColor}
                                strokeWidth={isHighlighted ? 2.5 : 1.5}
                                strokeOpacity={isHighlighted ? 1 : 0.5}
                                markerEnd={isHighlighted ? "url(#arrowHeadHi)" : `url(#${arrowId})`}
                                style={{ transition: "all 0.2s ease" }}
                            />
                        );
                    })}

                    {/* Nodes */}
                    {graphData.nodes.map((node) => {
                        const p = positions[node.id];
                        if (!p) return null;
                        const r = nodeRadius(node);
                        const c = nodeColor(node);
                        const isSelected = selected === node.id;
                        const isHovered = hoveredNode === node.id;
                        const scale = isSelected ? 1.15 : isHovered ? 1.08 : 1;
                        const NodeIcon = c.Icon;

                        return (
                            <g
                                key={node.id}
                                transform={`translate(${p.x}, ${p.y}) scale(${scale})`}
                                onClick={() => setSelected(isSelected ? null : node.id)}
                                onMouseDown={(e) => onMouseDown(e, node.id)}
                                onMouseEnter={() => setHoveredNode(node.id)}
                                onMouseLeave={() => setHoveredNode(null)}
                                style={{ cursor: dragging === node.id ? "grabbing" : "pointer", transition: "transform 0.15s ease" }}
                            >
                                {/* Glow ring for selected */}
                                {isSelected && (
                                    <circle r={r + 6} fill="none" stroke="#60a5fa" strokeWidth="2.5" opacity="0.6" filter="url(#glow)" />
                                )}

                                {/* Main circle */}
                                <circle
                                    r={r}
                                    fill={c.bg}
                                    stroke={isSelected ? "#3b82f6" : c.border}
                                    strokeWidth={isSelected ? 3 : 2}
                                    filter="url(#shadow)"
                                />

                                {/* Icon (foreignObject for lucide SVG icon) */}
                                <foreignObject
                                    x={-r * 0.4}
                                    y={-r * 0.4}
                                    width={r * 0.8}
                                    height={r * 0.8}
                                    style={{ pointerEvents: "none" }}
                                >
                                    <div style={{ display: "flex", alignItems: "center", justifyContent: "center", width: "100%", height: "100%" }}>
                                        <NodeIcon size={r * 0.55} color={c.text} strokeWidth={2.2} />
                                    </div>
                                </foreignObject>

                                {/* Label below */}
                                <text
                                    y={r + 14}
                                    textAnchor="middle"
                                    fontSize="10"
                                    fontWeight="600"
                                    fill="currentColor"
                                    className="text-slate-700 dark:text-slate-300"
                                    style={{ pointerEvents: "none", userSelect: "none" }}
                                >
                                    {node.label.length > 16 ? node.label.slice(0, 14) + "..." : node.label}
                                </text>
                            </g>
                        );
                    })}
                </svg>
            </div>

            {/* Summary cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {["account", "transaction", "subject"].map((type) => {
                    const items = graphData.nodes.filter((n) => n.type === type);
                    const s = NODE_STYLES[type];
                    const TypeIcon = s.Icon;
                    return (
                        <div
                            key={type}
                            className="bg-white dark:bg-slate-800/70 border border-gray-200 dark:border-slate-700 rounded-xl p-4"
                        >
                            <div className="flex items-center gap-2 mb-3">
                                <div className="w-6 h-6 rounded-full flex items-center justify-center" style={{ background: s.bg }}>
                                    <TypeIcon size={12} color="#fff" />
                                </div>
                                <h4 className="text-sm font-semibold text-slate-700 dark:text-slate-200 capitalize">
                                    {type}s ({items.length})
                                </h4>
                            </div>
                            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1">
                                {items.map((n) => (
                                    <button
                                        key={n.id}
                                        onClick={() => setSelected(selected === n.id ? null : n.id)}
                                        className={`w-full text-left text-xs px-2.5 py-1.5 rounded-lg transition-colors ${selected === n.id
                                            ? "bg-blue-50 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 font-semibold"
                                            : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700/50"
                                            }`}
                                    >
                                        {n.label}
                                        {n.details?.risk_flags?.length > 0 && (
                                            <span className="ml-1.5 inline-flex items-center gap-0.5 text-red-500 text-[10px]">
                                                <AlertTriangle size={9} /> {n.details.risk_flags.length} flags
                                            </span>
                                        )}
                                        {type === "transaction" && n.details?.amount && (
                                            <span className="ml-1.5 text-slate-400">${n.details.amount.toLocaleString()}</span>
                                        )}
                                    </button>
                                ))}
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
