import { useState } from "react";

export default function DebugOutputTab({ results }) {
    const info = results.ingestion_info;

    return (
        <div className="space-y-4">
            <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200">Detailed Agent Outputs</h3>

            {/* Data Ingestion */}
            <Accordion title="📥 Data Ingestion" defaultOpen={true}>
                {info ? (
                    <div className="space-y-3">
                        {info.summary && (
                            <MarkdownContent content={info.summary} fallback="" />
                        )}
                        <hr className="border-gray-200 dark:border-slate-700" />
                        <p className="text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">Quick Stats</p>
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                            <StatCard label="Transactions" value={info.enrichments?.transaction_count ?? 0} />
                            <StatCard label="Subjects" value={info.enrichments?.subject_count ?? 0} />
                            <StatCard label="Accounts" value={info.enrichments?.account_count ?? 0} />
                            <StatCard label="Risk Score" value={info.enrichments?.initial_risk_score != null ? (info.enrichments.initial_risk_score * 100).toFixed(0) + "%" : "—"} />
                        </div>
                        <p className="text-xs text-slate-400">
                            Records parsed: {info.parsed_record_count ?? 0} / {info.raw_record_count ?? 0}
                        </p>
                    </div>
                ) : (
                    <p className="text-sm text-slate-400">Waiting for workflow...</p>
                )}
            </Accordion>

            {/* Privacy Guard */}
            <Accordion title="Privacy Guard" defaultOpen={true}>
                <MarkdownContent content={results.privacy_output} fallback="Waiting for workflow..." />
            </Accordion>

            <Accordion title="LLM Call History (All Prompts & Responses)" defaultOpen={false}>
                <MarkdownContent content={results.llm_debug} fallback="Waiting for workflow..." />
            </Accordion>

            <Accordion title="Crime Detection Agent" defaultOpen={false}>
                <MarkdownContent content={results.crime_debug} fallback="Waiting for workflow..." />
            </Accordion>

            <Accordion title="Typology Detection Agents" defaultOpen={false}>
                <MarkdownContent content={results.typology_debug} fallback="Waiting for workflow..." />
            </Accordion>

            <Accordion title="Raw JSON Output" defaultOpen={false}>
                <pre className="bg-gray-100 dark:bg-slate-900 text-slate-800 dark:text-green-400 p-4 rounded-lg overflow-x-auto text-sm font-mono max-h-96 overflow-y-auto border border-gray-200 dark:border-transparent">
                    {results.raw_output || "Waiting for workflow..."}
                </pre>
            </Accordion>
        </div>
    );
}

function StatCard({ label, value }) {
    return (
        <div className="bg-gray-50 dark:bg-slate-700/50 rounded-lg p-2.5 border border-gray-200 dark:border-slate-600">
            <p className="text-[10px] uppercase tracking-wide text-slate-400 dark:text-slate-500 mb-0.5">{label}</p>
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-200 truncate">{value}</p>
        </div>
    );
}

function Accordion({ title, defaultOpen = false, children }) {
    const [open, setOpen] = useState(defaultOpen);

    return (
        <div className="border border-gray-200 dark:border-slate-700 rounded-lg overflow-hidden">
            <button
                onClick={() => setOpen(!open)}
                className="w-full flex items-center justify-between px-4 py-3 bg-gray-100 hover:bg-gray-200 dark:bg-slate-800 dark:hover:bg-slate-750 text-left transition-colors"
            >
                <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">{title}</span>
                <span className="text-slate-500 dark:text-slate-400 text-lg">{open ? "▾" : "▸"}</span>
            </button>
            {open && (
                <div className="px-4 py-3 bg-white dark:bg-slate-800/50 max-h-[500px] overflow-y-auto">
                    {children}
                </div>
            )}
        </div>
    );
}

function MarkdownContent({ content, fallback }) {
    const text = content || fallback || "";

    const lines = text.split("\n");
    const elements = [];
    let inCodeBlock = false;
    let codeLines = [];
    let codeKey = 0;
    let inTable = false;
    let tableRows = [];
    let tableKey = 0;

    const flushTable = () => {
        if (tableRows.length === 0) return;

        const headerCells = tableRows[0];
        const dataRows = tableRows.slice(2); // skip header separator row

        elements.push(
            <div key={`table-${tableKey++}`} className="overflow-x-auto my-2">
                <table className="min-w-full text-xs border-collapse">
                    <thead>
                        <tr className="bg-gray-100 dark:bg-slate-700">
                            {headerCells.map((cell, i) => (
                                <th key={i} className="border border-gray-300 dark:border-slate-600 px-2 py-1 text-left text-slate-700 dark:text-slate-300 font-semibold">
                                    {cell.trim()}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {dataRows.map((row, ri) => (
                            <tr key={ri} className={ri % 2 === 0 ? "" : "bg-gray-50 dark:bg-slate-700/30"}>
                                {row.map((cell, ci) => (
                                    <td key={ci} className="border border-gray-300 dark:border-slate-600 px-2 py-1 text-slate-600 dark:text-slate-300">
                                        {renderInlineCode(cell.trim())}
                                    </td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        );
        tableRows = [];
    };

    for (let i = 0; i < lines.length; i++) {
        const line = lines[i];

        if (line.startsWith("```")) {
            if (inTable) { flushTable(); inTable = false; }
            if (inCodeBlock) {
                elements.push(
                    <pre key={`code-${codeKey++}`} className="bg-gray-100 dark:bg-slate-900 text-slate-800 dark:text-green-400 p-3 rounded-lg overflow-x-auto text-xs font-mono my-2 border border-gray-200 dark:border-transparent">
                        {codeLines.join("\n")}
                    </pre>
                );
                codeLines = [];
                inCodeBlock = false;
            } else {
                inCodeBlock = true;
            }
            continue;
        }

        if (inCodeBlock) {
            codeLines.push(line);
            continue;
        }

        // Table detection
        if (line.startsWith("|")) {
            const cells = line.split("|").filter((_, idx, arr) => idx > 0 && idx < arr.length - 1);
            if (cells.every(c => /^[\s-:]+$/.test(c))) {
                // separator row
                tableRows.push(cells);
                inTable = true;
                continue;
            }
            tableRows.push(cells);
            inTable = true;
            continue;
        } else if (inTable) {
            flushTable();
            inTable = false;
        }

        if (line.startsWith("#### ")) {
            elements.push(<h5 key={i} className="text-sm font-semibold text-slate-800 dark:text-slate-200 mt-3 mb-1">{line.slice(5)}</h5>);
        } else if (line.startsWith("### ")) {
            elements.push(<h4 key={i} className="text-md font-semibold text-slate-800 dark:text-slate-200 mt-3 mb-1">{line.slice(4)}</h4>);
        } else if (line.startsWith("**") && line.endsWith("**")) {
            elements.push(<p key={i} className="text-sm font-semibold text-slate-700 dark:text-slate-300">{line.replace(/\*\*/g, "")}</p>);
        } else if (line.startsWith("---")) {
            elements.push(<hr key={i} className="border-gray-300 dark:border-slate-700 my-2" />);
        } else if (line.startsWith("- ")) {
            elements.push(<p key={i} className="text-sm text-slate-600 dark:text-slate-300 ml-4">• {renderInlineFormatting(line.slice(2))}</p>);
        } else if (line.startsWith("_") && line.endsWith("_")) {
            elements.push(<p key={i} className="text-xs italic text-slate-400 dark:text-slate-500">{line.slice(1, -1)}</p>);
        } else if (line.trim()) {
            elements.push(<p key={i} className="text-sm text-slate-600 dark:text-slate-300" dangerouslySetInnerHTML={{
                __html: line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/`(.*?)`/g, '<code class="bg-gray-200 dark:bg-slate-700 px-1 py-0.5 rounded text-xs font-mono">$1</code>')
            }} />);
        }
    }

    if (inTable) flushTable();

    return <div className="space-y-0.5">{elements}</div>;
}

function renderInlineCode(text) {
    if (!text) return text;
    const parts = text.split(/`(.*?)`/g);
    if (parts.length === 1) return text;
    return parts.map((part, i) =>
        i % 2 === 1
            ? <code key={i} className="bg-gray-200 dark:bg-slate-700 px-1 py-0.5 rounded text-xs font-mono">{part}</code>
            : part
    );
}

function renderInlineFormatting(text) {
    return text.replace(/\*\*(.*?)\*\*/g, '$1');
}
