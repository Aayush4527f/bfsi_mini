import { useState, useMemo } from "react";
import { ChevronDown, ChevronRight, Copy, Check, Search, Filter, Clock, Cpu, AlertCircle } from "lucide-react";

/**
 * Prompt Inspector — Full-fidelity view of every LLM call.
 *
 * Shows: system prompt, user prompt, LLM response, model, timing, errors.
 * Supports search/filter across all prompt content.
 */
export default function PromptInspectorTab({ results }) {
    const logs = results.prompt_logs || [];
    const [expandedIdx, setExpandedIdx] = useState(null);
    const [search, setSearch] = useState("");
    const [filterAgent, setFilterAgent] = useState("all");
    const [filterStep, setFilterStep] = useState("all");
    const [copiedIdx, setCopiedIdx] = useState(null);

    // Extract unique agents and step types for filters
    const agents = useMemo(() => [...new Set(logs.map((l) => l.agent))], [logs]);
    const stepTypes = useMemo(() => [...new Set(logs.map((l) => l.step_type))], [logs]);

    // Filtered + searched logs
    const filtered = useMemo(() => {
        return logs.filter((log, _i) => {
            if (filterAgent !== "all" && log.agent !== filterAgent) return false;
            if (filterStep !== "all" && log.step_type !== filterStep) return false;
            if (search) {
                const q = search.toLowerCase();
                return (
                    (log.system_prompt || "").toLowerCase().includes(q) ||
                    (log.user_prompt || "").toLowerCase().includes(q) ||
                    (log.response || "").toLowerCase().includes(q) ||
                    (log.agent || "").toLowerCase().includes(q) ||
                    (log.model || "").toLowerCase().includes(q)
                );
            }
            return true;
        });
    }, [logs, filterAgent, filterStep, search]);

    const totalTime = useMemo(
        () => logs.reduce((sum, l) => sum + (l.execution_time || 0), 0),
        [logs]
    );

    const copyToClipboard = (text, idx) => {
        navigator.clipboard.writeText(text);
        setCopiedIdx(idx);
        setTimeout(() => setCopiedIdx(null), 1500);
    };

    if (logs.length === 0) {
        return (
            <div className="space-y-4">
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200">Prompt Inspector</h3>
                <div className="flex flex-col items-center justify-center py-16 text-slate-400">
                    <Cpu className="w-12 h-12 mb-3 opacity-40" />
                    <p className="text-sm">No LLM calls recorded yet.</p>
                    <p className="text-xs mt-1">Run a workflow to see full prompt logs here.</p>
                </div>
            </div>
        );
    }

    return (
        <div className="space-y-4">
            {/* Header + Stats */}
            <div className="flex items-center justify-between flex-wrap gap-3">
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200">
                    Prompt Inspector
                </h3>
                <div className="flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
                    <span className="flex items-center gap-1"><Cpu className="w-3.5 h-3.5" /> {logs.length} LLM calls</span>
                    <span className="flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> {totalTime.toFixed(1)}s total</span>
                </div>
            </div>

            {/* Filters bar */}
            <div className="flex flex-wrap gap-3 items-center">
                <div className="relative flex-1 min-w-50 max-w-md">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input
                        type="text"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder="Search in prompts & responses..."
                        className="w-full pl-9 pr-3 py-2 text-sm bg-white dark:bg-slate-700/50 border border-gray-200 dark:border-slate-600 text-slate-800 dark:text-slate-200 rounded-lg focus:ring-2 focus:ring-cyan-500 focus:border-transparent placeholder-slate-400"
                    />
                </div>
                <div className="flex items-center gap-1.5">
                    <Filter className="w-4 h-4 text-slate-400" />
                    <select
                        value={filterAgent}
                        onChange={(e) => setFilterAgent(e.target.value)}
                        className="text-xs bg-white dark:bg-slate-700 border border-gray-200 dark:border-slate-600 text-slate-700 dark:text-slate-300 rounded-lg px-2 py-1.5"
                    >
                        <option value="all">All Agents</option>
                        {agents.map((a) => <option key={a} value={a}>{a}</option>)}
                    </select>
                    <select
                        value={filterStep}
                        onChange={(e) => setFilterStep(e.target.value)}
                        className="text-xs bg-white dark:bg-slate-700 border border-gray-200 dark:border-slate-600 text-slate-700 dark:text-slate-300 rounded-lg px-2 py-1.5"
                    >
                        <option value="all">All Steps</option>
                        {stepTypes.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                </div>
                <span className="text-xs text-slate-400">
                    {filtered.length} of {logs.length} shown
                </span>
            </div>

            {/* Call list */}
            <div className="space-y-2">
                {filtered.map((log, idx) => {
                    const globalIdx = logs.indexOf(log);
                    const isExpanded = expandedIdx === globalIdx;

                    return (
                        <div
                            key={globalIdx}
                            className={`border rounded-lg overflow-hidden transition-all ${
                                isExpanded
                                    ? "border-cyan-500/50 dark:border-cyan-400/30 shadow-sm"
                                    : "border-gray-200 dark:border-slate-700"
                            }`}
                        >
                            {/* Summary row */}
                            <button
                                onClick={() => setExpandedIdx(isExpanded ? null : globalIdx)}
                                className="w-full flex items-center gap-3 px-4 py-3 bg-gray-50 dark:bg-slate-800/80 hover:bg-gray-100 dark:hover:bg-slate-800 transition-colors text-left"
                            >
                                {isExpanded
                                    ? <ChevronDown className="w-4 h-4 text-cyan-500 shrink-0" />
                                    : <ChevronRight className="w-4 h-4 text-slate-400 shrink-0" />
                                }
                                <span className="text-xs font-mono bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300 px-2 py-0.5 rounded">
                                    #{globalIdx + 1}
                                </span>
                                <span className="text-sm font-medium text-slate-800 dark:text-slate-200 truncate">
                                    {log.agent}
                                </span>
                                <span className="text-xs px-2 py-0.5 rounded-full bg-blue-100 dark:bg-blue-500/20 text-blue-700 dark:text-blue-300">
                                    {log.step_type}
                                </span>
                                <span className="text-xs text-slate-500 dark:text-slate-400 ml-auto shrink-0 flex items-center gap-3">
                                    <span className="font-mono">{log.model}</span>
                                    <span>{(log.execution_time || 0).toFixed(2)}s</span>
                                    {log.error && <AlertCircle className="w-3.5 h-3.5 text-red-400" />}
                                </span>
                            </button>

                            {/* Expanded detail */}
                            {isExpanded && (
                                <div className="border-t border-gray-200 dark:border-slate-700 bg-white dark:bg-slate-800/50">
                                    {/* System Prompt */}
                                    {log.system_prompt && (
                                        <PromptSection
                                            label="SYSTEM PROMPT"
                                            color="purple"
                                            content={log.system_prompt}
                                            copyId={`sys-${globalIdx}`}
                                            copiedIdx={copiedIdx}
                                            onCopy={(text) => copyToClipboard(text, `sys-${globalIdx}`)}
                                            searchTerm={search}
                                        />
                                    )}

                                    {/* User Prompt */}
                                    <PromptSection
                                        label="USER PROMPT"
                                        color="blue"
                                        content={log.user_prompt || "(empty)"}
                                        copyId={`usr-${globalIdx}`}
                                        copiedIdx={copiedIdx}
                                        onCopy={(text) => copyToClipboard(text, `usr-${globalIdx}`)}
                                        searchTerm={search}
                                    />

                                    {/* LLM Response */}
                                    <PromptSection
                                        label="LLM RESPONSE"
                                        color="green"
                                        content={log.response || "(empty)"}
                                        copyId={`res-${globalIdx}`}
                                        copiedIdx={copiedIdx}
                                        onCopy={(text) => copyToClipboard(text, `res-${globalIdx}`)}
                                        searchTerm={search}
                                    />

                                    {/* Error */}
                                    {log.error && (
                                        <div className="px-4 py-2 bg-red-50 dark:bg-red-500/10 border-t border-red-200 dark:border-red-500/20">
                                            <p className="text-xs font-semibold text-red-600 dark:text-red-400 mb-1">ERROR</p>
                                            <p className="text-sm text-red-700 dark:text-red-300 font-mono">{log.error}</p>
                                        </div>
                                    )}

                                    {/* Copy full exchange */}
                                    <div className="px-4 py-2 border-t border-gray-100 dark:border-slate-700 flex justify-end">
                                        <button
                                            onClick={() => {
                                                const full = [
                                                    log.system_prompt ? `=== SYSTEM PROMPT ===\n${log.system_prompt}` : "",
                                                    `=== USER PROMPT ===\n${log.user_prompt}`,
                                                    `=== LLM RESPONSE ===\n${log.response}`,
                                                ].filter(Boolean).join("\n\n");
                                                copyToClipboard(full, `full-${globalIdx}`);
                                            }}
                                            className="text-xs px-3 py-1.5 bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 text-slate-600 dark:text-slate-300 rounded transition-colors flex items-center gap-1"
                                        >
                                            {copiedIdx === `full-${globalIdx}` ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                                            Copy Full Exchange
                                        </button>
                                    </div>
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>
    );
}


function PromptSection({ label, color, content, copyId, copiedIdx, onCopy, searchTerm }) {
    const [isCollapsed, setIsCollapsed] = useState(false);

    const colorClasses = {
        purple: "text-purple-600 dark:text-purple-400 border-purple-200 dark:border-purple-500/30 bg-purple-50 dark:bg-purple-500/5",
        blue: "text-blue-600 dark:text-blue-400 border-blue-200 dark:border-blue-500/30 bg-blue-50 dark:bg-blue-500/5",
        green: "text-emerald-600 dark:text-emerald-400 border-emerald-200 dark:border-emerald-500/30 bg-emerald-50 dark:bg-emerald-500/5",
    };

    const highlighted = searchTerm ? highlightSearch(content, searchTerm) : content;

    return (
        <div className="border-t border-gray-100 dark:border-slate-700">
            <div className="flex items-center justify-between px-4 py-2">
                <button
                    onClick={() => setIsCollapsed(!isCollapsed)}
                    className={`text-xs font-bold tracking-wide flex items-center gap-1 ${colorClasses[color]?.split(" ")[0]}`}
                >
                    {isCollapsed ? <ChevronRight className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                    {label}
                    <span className="font-normal text-slate-400 ml-2">
                        ({content.length.toLocaleString()} chars)
                    </span>
                </button>
                <button
                    onClick={() => onCopy(content)}
                    className="text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors flex items-center gap-1"
                >
                    {copiedIdx === copyId ? <Check className="w-3 h-3 text-green-500" /> : <Copy className="w-3 h-3" />}
                </button>
            </div>
            {!isCollapsed && (
                <div className={`mx-4 mb-3 rounded-lg border p-3 max-h-125 overflow-y-auto ${colorClasses[color]}`}>
                    <pre className="text-xs font-mono whitespace-pre-wrap wrap-break-word text-slate-800 dark:text-slate-200 leading-relaxed">
                        {typeof highlighted === "string" ? highlighted : highlighted}
                    </pre>
                </div>
            )}
        </div>
    );
}


function highlightSearch(text, term) {
    if (!term || !text) return text;
    const parts = text.split(new RegExp(`(${escapeRegex(term)})`, "gi"));
    if (parts.length <= 1) return text;

    return parts.map((part, i) =>
        part.toLowerCase() === term.toLowerCase()
            ? <mark key={i} className="bg-yellow-300 dark:bg-yellow-500/40 text-slate-900 dark:text-white rounded px-0.5">{part}</mark>
            : part
    );
}

function escapeRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
