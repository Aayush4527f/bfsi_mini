import { useState } from "react";
import { ShieldCheck, ShieldAlert, AlertTriangle, CheckCircle2, XCircle, ChevronDown, ChevronRight } from "lucide-react";

/**
 * Compliance Detail Tab — expanded compliance view for auditors.
 * Shows the same compliance data but with better formatting and SAR validation results.
 */
export default function ComplianceDetailTab({ results }) {
    const compliance = results.compliance_output || "";
    const fincenFiling = results.fincen_filing_data || null;

    return (
        <div className="space-y-6">
            <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-cyan-500" />
                Compliance & FinCEN SAR Validation
            </h3>

            {/* Compliance Agent Results */}
            <section>
                <h4 className="text-md font-semibold text-slate-700 dark:text-slate-300 mb-3">Agent-as-a-Judge Evaluation</h4>
                <div className="bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 rounded-lg p-4">
                    {compliance ? (
                        <ComplianceMarkdown content={compliance} />
                    ) : (
                        <p className="text-sm text-slate-500 italic">No compliance results yet. Run a workflow first.</p>
                    )}
                </div>
            </section>

            {/* FinCEN Filing Data */}
            {fincenFiling && (
                <section>
                    <h4 className="text-md font-semibold text-slate-700 dark:text-slate-300 mb-3 flex items-center gap-2">
                        <ShieldAlert className="w-4 h-4 text-amber-500" />
                        FinCEN SAR Structured Filing Data
                    </h4>
                    <FinCENFilingView data={fincenFiling} />
                </section>
            )}
        </div>
    );
}


function FinCENFilingView({ data }) {
    const [expandedParts, setExpandedParts] = useState({ subjects: true, activity: true });

    const toggle = (key) => setExpandedParts((prev) => ({ ...prev, [key]: !prev[key] }));

    const parts = [
        { key: "subjects", label: "Part I — Subject Information", data: data.subjects },
        { key: "activity", label: "Part II — Suspicious Activity", data: data.suspicious_activity },
        { key: "institution", label: "Part III — Financial Institution", data: data.financial_institution },
        { key: "filer", label: "Part IV — Filing Institution", data: data.filing_institution },
    ];

    return (
        <div className="space-y-2">
            {data.filing_type && (
                <div className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-400 mb-2">
                    <span className="font-medium">Filing Type:</span>
                    <span className="px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-500/20 text-blue-700 dark:text-blue-300 text-xs font-medium">
                        {data.filing_type}
                    </span>
                </div>
            )}

            {parts.map(({ key, label, data: partData }) => {
                if (!partData) return null;
                const isOpen = expandedParts[key];
                return (
                    <div key={key} className="border border-gray-200 dark:border-slate-700 rounded-lg overflow-hidden">
                        <button
                            onClick={() => toggle(key)}
                            className="w-full flex items-center justify-between px-4 py-2.5 bg-gray-50 dark:bg-slate-800 hover:bg-gray-100 dark:hover:bg-slate-750 transition-colors text-left"
                        >
                            <span className="text-sm font-semibold text-slate-700 dark:text-slate-300">{label}</span>
                            {isOpen ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}
                        </button>
                        {isOpen && (
                            <div className="px-4 py-3 bg-white dark:bg-slate-800/50 max-h-80 overflow-y-auto">
                                <pre className="text-xs font-mono text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                                    {JSON.stringify(partData, null, 2)}
                                </pre>
                            </div>
                        )}
                    </div>
                );
            })}
        </div>
    );
}


function ComplianceMarkdown({ content }) {
    const lines = content.split("\n");
    const elements = [];

    for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        if (line.startsWith("### ")) {
            elements.push(<h4 key={i} className="text-md font-semibold text-slate-800 dark:text-slate-200 mt-3 mb-1">{line.slice(4)}</h4>);
        } else if (line.startsWith("#### ")) {
            elements.push(<h5 key={i} className="text-sm font-semibold text-slate-700 dark:text-slate-300 mt-2 mb-1">{line.slice(5)}</h5>);
        } else if (line.includes("PASS") || line.includes("Yes")) {
            elements.push(
                <div key={i} className="flex items-start gap-2 text-sm py-0.5">
                    <CheckCircle2 className="w-4 h-4 text-green-500 shrink-0 mt-0.5" />
                    <span className="text-slate-600 dark:text-slate-300" dangerouslySetInnerHTML={{ __html: line.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>") }} />
                </div>
            );
        } else if (line.includes("FAIL") || line.includes("No —")) {
            elements.push(
                <div key={i} className="flex items-start gap-2 text-sm py-0.5">
                    <XCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
                    <span className="text-slate-600 dark:text-slate-300" dangerouslySetInnerHTML={{ __html: line.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>") }} />
                </div>
            );
        } else if (line.startsWith("- ")) {
            elements.push(<p key={i} className="text-sm text-slate-600 dark:text-slate-300 ml-4">• {line.slice(2)}</p>);
        } else if (line.startsWith("---")) {
            elements.push(<hr key={i} className="border-gray-200 dark:border-slate-700 my-2" />);
        } else if (line.trim()) {
            elements.push(
                <p key={i} className="text-sm text-slate-600 dark:text-slate-300" dangerouslySetInnerHTML={{
                    __html: line.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
                }} />
            );
        }
    }

    return <div className="space-y-0.5">{elements}</div>;
}
