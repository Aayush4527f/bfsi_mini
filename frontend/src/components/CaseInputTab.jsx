import { useState, useEffect } from "react";
import { fetchSampleCases, fetchSampleCaseData } from "../api";

/* Human-readable labels & category grouping for every sample case */
const CASE_META = {
    // Original curated cases
    elder_exploitation:      { label: "Elder Exploitation",          category: "Curated" },
    transaction_fraud:       { label: "Transaction Fraud",           category: "Curated" },
    money_mule:              { label: "Money Mule Network",          category: "Curated" },
    romance_scam:            { label: "Romance Scam",                category: "Curated" },
    sanctions_evasion:       { label: "Sanctions Evasion",           category: "Curated" },
    crypto_layering:         { label: "Crypto Layering",             category: "Curated" },
    // Synthetic dataset
    structuring_smurfing:    { label: "Structuring / Smurfing",      category: "Structuring & Layering" },
    trade_based_ml:          { label: "Trade-Based Money Laundering",category: "Structuring & Layering" },
    funnel_account:          { label: "Funnel Account",              category: "Structuring & Layering" },
    real_estate_laundering:  { label: "Real Estate Laundering",      category: "Structuring & Layering" },
    check_kiting:            { label: "Check Kiting",                category: "Structuring & Layering" },
    pep_corruption:          { label: "PEP / Corruption",            category: "High-Risk Entities" },
    sanctions_transshipment: { label: "Sanctions Transshipment",     category: "High-Risk Entities" },
    terrorist_financing:     { label: "Terrorist Financing",         category: "High-Risk Entities" },
    human_trafficking:       { label: "Human Trafficking",           category: "High-Risk Entities" },
    crypto_mixing:           { label: "Crypto Mixing / Tumbling",    category: "Cyber & Digital" },
    ransomware_laundering:   { label: "Ransomware Laundering",       category: "Cyber & Digital" },
    bec_fraud:               { label: "Business Email Compromise",   category: "Cyber & Digital" },
    account_takeover:        { label: "Account Takeover",            category: "Cyber & Digital" },
    elder_romance_scam:      { label: "Elder Romance Scam",          category: "Fraud & Scams" },
    ponzi_scheme:            { label: "Ponzi Scheme",                category: "Fraud & Scams" },
    payroll_fraud:           { label: "Payroll Fraud",               category: "Fraud & Scams" },
    loan_fraud:              { label: "Loan Fraud",                  category: "Fraud & Scams" },
    drug_proceeds:           { label: "Drug Proceeds",               category: "Narcotics & Gambling" },
    illegal_gambling:        { label: "Illegal Gambling",            category: "Narcotics & Gambling" },
    insider_threat:          { label: "Insider Threat",              category: "Other" },
};

/* Category ordering */
const CATEGORY_ORDER = [
    "Curated",
    "Structuring & Layering",
    "High-Risk Entities",
    "Cyber & Digital",
    "Fraud & Scams",
    "Narcotics & Gambling",
    "Other",
];

function groupCases(caseKeys) {
    const groups = {};
    for (const key of caseKeys) {
        const meta = CASE_META[key] || { label: key.replace(/_/g, " "), category: "Other" };
        if (!groups[meta.category]) groups[meta.category] = [];
        groups[meta.category].push({ key, label: meta.label });
    }
    return CATEGORY_ORDER.filter((c) => groups[c]).map((c) => ({ category: c, cases: groups[c] }));
}

export default function CaseInputTab({ caseJson, setCaseJson }) {
    const [sampleCases, setSampleCases] = useState([]);
    const [selectedCase, setSelectedCase] = useState("");
    const [loadingCase, setLoadingCase] = useState(false);

    useEffect(() => {
        fetchSampleCases()
            .then(setSampleCases)
            .catch(() => setSampleCases(Object.keys(CASE_META)));
    }, []);

    const grouped = groupCases(sampleCases);

    const handleLoad = async () => {
        if (!selectedCase) return;
        setLoadingCase(true);
        try {
            const data = await fetchSampleCaseData(selectedCase);
            setCaseJson(JSON.stringify(data, null, 2));
        } catch (err) {
            alert(`Error loading case: ${err.message}`);
        } finally {
            setLoadingCase(false);
        }
    };

    return (
        <div className="space-y-6">
            <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200">Load Sample Case or Input Custom Data</h3>

            <div className="flex flex-col sm:flex-row gap-3 items-end">
                <div className="flex-1">
                    <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
                        Sample Cases <span className="text-slate-400 font-normal">({sampleCases.length} available)</span>
                    </label>
                    <select
                        value={selectedCase}
                        onChange={(e) => setSelectedCase(e.target.value)}
                        className="w-full bg-white dark:bg-slate-700 border border-gray-300 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg px-3 py-2 focus:ring-2 focus:ring-cyan-500 focus:border-transparent"
                    >
                        <option value="">Select a pre-built sample case</option>
                        {grouped.map((g) => (
                            <optgroup key={g.category} label={`── ${g.category} ──`}>
                                {g.cases.map((c) => (
                                    <option key={c.key} value={c.key}>{c.label}</option>
                                ))}
                            </optgroup>
                        ))}
                    </select>
                </div>
                <button
                    onClick={handleLoad}
                    disabled={!selectedCase || loadingCase}
                    className="px-4 py-2 bg-slate-200 hover:bg-slate-300 dark:bg-slate-600 dark:hover:bg-slate-500 disabled:opacity-50 text-slate-900 dark:text-white rounded-lg transition-colors whitespace-nowrap"
                >
                    {loadingCase ? "Loading..." : "Load Sample"}
                </button>
            </div>

            <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Case Data (JSON)</label>
                <textarea
                    value={caseJson}
                    onChange={(e) => setCaseJson(e.target.value)}
                    rows={25}
                    spellCheck={false}
                    className="w-full bg-gray-50 dark:bg-slate-900 border border-gray-300 dark:border-slate-600 text-slate-800 dark:text-green-400 rounded-lg px-4 py-3 font-mono text-sm focus:ring-2 focus:ring-cyan-500 focus:border-transparent resize-y"
                    placeholder="Paste case data JSON here or load a sample case above..."
                />
            </div>
        </div>
    );
}
