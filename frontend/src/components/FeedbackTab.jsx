import { useState } from "react";

const FEEDBACK_TYPES = ["correction", "addition", "removal", "style", "general"];

export default function FeedbackTab({ settings, onResult, loading, setLoading }) {
    const [feedbackType, setFeedbackType] = useState("general");
    const [originalText, setOriginalText] = useState("");
    const [suggestedText, setSuggestedText] = useState("");
    const [reason, setReason] = useState("");

    const handleApply = async () => {
        if (!suggestedText && !originalText) {
            alert("Please provide feedback text (original text or suggested change).");
            return;
        }
        setLoading(true);
        try {
            // Dynamically import api to avoid circular dependency issues if any, though standard import is fine.
            // Keeping consistent with previous file but simplification:
            const { applyFeedback } = await import("../api");
            const payload = {
                feedback_type: feedbackType,
                feedback_original: originalText,
                feedback_suggested: suggestedText,
                feedback_reason: reason,
                ...settings,
            };
            const result = await applyFeedback(payload);
            onResult(result);
        } catch (err) {
            alert(`Feedback error: ${err.message}`);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="space-y-6">
            <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200">Human-in-the-Loop Feedback</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400">Provide structured feedback to refine the narrative.</p>

            <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Feedback Type</label>
                <select
                    value={feedbackType}
                    onChange={(e) => setFeedbackType(e.target.value)}
                    className="w-full sm:w-64 bg-white dark:bg-slate-700 border border-gray-300 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg px-3 py-2 focus:ring-2 focus:ring-cyan-500 focus:border-transparent"
                >
                    {FEEDBACK_TYPES.map((t) => (
                        <option key={t} value={t}>{t}</option>
                    ))}
                </select>
            </div>

            <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Original Text (if correcting)</label>
                <textarea
                    rows={2}
                    value={originalText}
                    onChange={(e) => setOriginalText(e.target.value)}
                    className="w-full bg-white dark:bg-slate-700 border border-gray-300 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg px-3 py-2 focus:ring-2 focus:ring-cyan-500 focus:border-transparent placeholder-slate-400 dark:placeholder-slate-500"
                />
            </div>

            <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Suggested Text / Feedback</label>
                <textarea
                    rows={4}
                    value={suggestedText}
                    onChange={(e) => setSuggestedText(e.target.value)}
                    className="w-full bg-white dark:bg-slate-700 border border-gray-300 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg px-3 py-2 focus:ring-2 focus:ring-cyan-500 focus:border-transparent placeholder-slate-400 dark:placeholder-slate-500"
                />
            </div>

            <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Reason for Change</label>
                <textarea
                    rows={2}
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    className="w-full bg-white dark:bg-slate-700 border border-gray-300 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg px-3 py-2 focus:ring-2 focus:ring-cyan-500 focus:border-transparent placeholder-slate-400 dark:placeholder-slate-500"
                />
            </div>

            <button
                onClick={handleApply}
                disabled={loading}
                className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-400 dark:disabled:bg-slate-600 text-white font-medium rounded-lg transition-colors flex items-center gap-2"
            >
                {loading ? "Re-generating..." : "Apply Feedback & Re-generate Narrative"}
            </button>
        </div>
    );
}
