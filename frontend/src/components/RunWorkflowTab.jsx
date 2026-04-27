export default function RunWorkflowTab({ onRun, loading, results, liveSteps, liveMessages }) {
    return (
        <div className="space-y-6">
            <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200">Execute the Axiom Pipeline</h3>

            <button
                onClick={onRun}
                disabled={loading}
                className="w-full sm:w-auto px-8 py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-400 dark:disabled:bg-slate-600 text-white font-semibold rounded-lg transition-colors text-lg flex items-center justify-center gap-2"
            >
                {loading ? (
                    <>
                        <span className="animate-spin inline-block w-5 h-5 border-2 border-white border-t-transparent rounded-full" />
                        Running...
                    </>
                ) : (
                    "Run Full Workflow"
                )}
            </button>

            {/* ── Live Progress Feed ── */}
            {loading && (liveSteps.length > 0 || liveMessages.length > 0) && (
                <div>
                    <h4 className="text-md font-semibold text-slate-700 dark:text-slate-300 mb-2">Live Progress</h4>
                    <div className="bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 rounded-lg p-4 shadow-sm dark:shadow-none space-y-2 max-h-72 overflow-y-auto">
                        {liveMessages.map((msg, i) => (
                            <div key={`msg-${i}`} className="flex items-center gap-2 text-sm text-slate-500 dark:text-slate-400">
                                <span className="animate-pulse inline-block w-2 h-2 rounded-full bg-cyan-500" />
                                {msg}
                            </div>
                        ))}
                        {liveSteps.length > 0 && (
                            <div className="overflow-x-auto mt-2">
                                <table className="w-full text-sm text-left">
                                    <thead>
                                        <tr className="border-b border-gray-200 dark:border-slate-600">
                                            <th className="px-3 py-2 text-slate-700 dark:text-slate-300 font-semibold">Step</th>
                                            <th className="px-3 py-2 text-slate-700 dark:text-slate-300 font-semibold">Agent</th>
                                            <th className="px-3 py-2 text-slate-700 dark:text-slate-300 font-semibold">Status</th>
                                            <th className="px-3 py-2 text-slate-700 dark:text-slate-300 font-semibold">Time</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {liveSteps.map((s, i) => (
                                            <tr key={i} className="border-b border-gray-100 dark:border-slate-700/50">
                                                <td className="px-3 py-2 text-slate-600 dark:text-slate-300">{s.Step}</td>
                                                <td className="px-3 py-2 text-slate-600 dark:text-slate-300">{s.Agent}</td>
                                                <td className="px-3 py-2">
                                                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${s.Status === "completed" ? "bg-green-100 text-green-700 dark:bg-green-500/20 dark:text-green-400" : s.Status === "failed" ? "bg-red-100 text-red-700 dark:bg-red-500/20 dark:text-red-400" : "bg-amber-100 text-amber-700 dark:bg-amber-500/20 dark:text-amber-400"}`}>
                                                        {s.Status}
                                                    </span>
                                                </td>
                                                <td className="px-3 py-2 text-slate-600 dark:text-slate-300">{s.Time}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* ── Final Results Table ── */}
            <div>
                <h4 className="text-md font-semibold text-slate-700 dark:text-slate-300 mb-2">Workflow Results</h4>
                <div className="bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 rounded-lg p-4 shadow-sm dark:shadow-none">
                    {results.steps_table ? (
                        <MarkdownTable markdown={results.steps_table} />
                    ) : (
                        <p className="text-slate-500 dark:text-slate-400 italic">Click &apos;Run Full Workflow&apos; to start...</p>
                    )}
                </div>
            </div>
        </div>
    );
}

/** Simple markdown table renderer for the steps table. */
function MarkdownTable({ markdown }) {
    if (!markdown) return null;

    const lines = markdown.split("\n").filter((l) => l.trim());
    const headerLines = [];
    const dataLines = [];
    let pastSeparator = false;

    for (const line of lines) {
        if (line.startsWith("###") || line.startsWith("**")) {
            headerLines.push(line);
            continue;
        }
        if (line.match(/^\|[-\s|]+\|$/)) {
            pastSeparator = true;
            continue;
        }
        if (!pastSeparator && line.startsWith("|")) {
            headerLines.push(line);
            continue;
        }
        if (line.startsWith("|")) {
            dataLines.push(line);
        } else {
            headerLines.push(line);
        }
    }

    // Extract header cells
    const headerCells = headerLines
        .filter((l) => l.startsWith("|"))
        .map((l) =>
            l.split("|").filter((c) => c.trim()).map((c) => c.trim())
        )[0] || ["Step", "Agent", "Status", "Time"];

    // Extract data rows
    const rows = dataLines.map((l) =>
        l.split("|").filter((c) => c.trim()).map((c) => c.trim())
    );

    // Get title lines
    const titles = headerLines.filter((l) => !l.startsWith("|"));

    return (
        <div>
            {titles.map((t, i) => (
                <p key={i} className="text-slate-700 dark:text-slate-300 font-semibold mb-2">
                    {t.replace(/^#+\s*/, "")}
                </p>
            ))}
            {rows.length > 0 && (
                <div className="overflow-x-auto">
                    <table className="w-full text-sm text-left">
                        <thead>
                            <tr className="border-b border-gray-200 dark:border-slate-600">
                                {headerCells.map((h, i) => (
                                    <th key={i} className="px-3 py-2 text-slate-700 dark:text-slate-300 font-semibold">{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {rows.map((row, i) => (
                                <tr key={i} className="border-b border-gray-100 dark:border-slate-700/50 hover:bg-gray-50 dark:hover:bg-slate-700/30">
                                    {row.map((cell, j) => (
                                        <td key={j} className="px-3 py-2 text-slate-600 dark:text-slate-300">{cell}</td>
                                    ))}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
            {rows.length === 0 && !titles.length && (
                <p className="text-slate-500 dark:text-slate-400 italic">No steps completed yet...</p>
            )}
        </div>
    );
}
