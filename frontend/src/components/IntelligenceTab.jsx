export default function IntelligenceTab({ results }) {
    return (
        <div className="space-y-6">
            <div>
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-2">External Intelligence & Analytical Tools</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400 mb-4">
                    Results from sanctions screening, PEP checks, adverse media searches,
                    risk indicator extraction, and account linking analysis.
                </p>
                <div className="bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 rounded-lg p-4 shadow-sm dark:shadow-none">
                    <SimpleMarkdown content={results.external_intel_output} fallback="Waiting for workflow..." />
                </div>
            </div>

            <div>
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-2">Privacy Guard Report</h3>
                <div className="bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 rounded-lg p-4 shadow-sm dark:shadow-none">
                    <SimpleMarkdown content={results.privacy_output} fallback="Waiting for workflow..." />
                </div>
            </div>
        </div>
    );
}

function SimpleMarkdown({ content, fallback }) {
    const text = content || fallback || "";
    const lines = text.split("\n");
    const elements = [];
    let inCodeBlock = false;
    let codeLines = [];
    let codeKey = 0;

    for (let i = 0; i < lines.length; i++) {
        const line = lines[i];

        if (line.startsWith("```")) {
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

        if (line.startsWith("### ")) {
            elements.push(<h4 key={i} className="text-md font-semibold text-slate-800 dark:text-slate-200 mt-3 mb-1">{line.slice(4)}</h4>);
        } else if (line.startsWith("---")) {
            elements.push(<hr key={i} className="border-gray-200 dark:border-slate-700 my-2" />);
        } else if (line.startsWith("- ")) {
            elements.push(<p key={i} className="text-sm text-slate-600 dark:text-slate-300 ml-4">• {line.slice(2)}</p>);
        } else if (line.trim()) {
            elements.push(<p key={i} className="text-sm text-slate-600 dark:text-slate-300" dangerouslySetInnerHTML={{
                __html: line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            }} />);
        }
    }

    return <div className="space-y-0.5">{elements}</div>;
}
