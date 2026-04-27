import { useState, useRef, useEffect, useCallback } from "react";
import { applyInlineFeedback } from "../api";
import { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType } from "docx";
import { saveAs } from "file-saver";


export default function NarrativeTab({ results, settings, onResult, loading, setLoading, canSubmitFeedback = true }) {
    const [comments, setComments] = useState([]);
    const [tooltip, setTooltip] = useState(null); // { x, y, selectedText }
    const [tooltipComment, setTooltipComment] = useState("");
    const [tooltipType, setTooltipType] = useState("correction");
    const docRef = useRef(null);
    const tooltipRef = useRef(null);

    // Close tooltip on outside click
    useEffect(() => {
        const handler = (e) => {
            if (tooltipRef.current && !tooltipRef.current.contains(e.target)) {
                setTooltip(null);
                setTooltipComment("");
            }
        };
        document.addEventListener("mousedown", handler);
        return () => document.removeEventListener("mousedown", handler);
    }, []);

    // Handle text selection inside the document
    const handleMouseUp = useCallback(() => {
        if (!canSubmitFeedback) return; // Read-only for non-feedback roles
        const sel = window.getSelection();
        if (!sel || sel.isCollapsed || !sel.toString().trim()) return;

        // Make sure selection is within our document
        if (!docRef.current) return;
        const range = sel.getRangeAt(0);
        if (!docRef.current.contains(range.commonAncestorContainer)) return;

        const text = sel.toString().trim();
        if (text.length < 3) return;

        const rect = range.getBoundingClientRect();
        const containerRect = docRef.current.getBoundingClientRect();

        setTooltip({
            x: rect.left - containerRect.left + rect.width / 2,
            y: rect.bottom - containerRect.top + 8,
            selectedText: text,
        });
        setTooltipComment("");
        setTooltipType("correction");
    }, []);

    const addComment = () => {
        if (!tooltip || !tooltipComment.trim()) return;
        setComments((prev) => [
            ...prev,
            {
                id: Date.now(),
                selectedText: tooltip.selectedText,
                comment: tooltipComment.trim(),
                feedback_type: tooltipType,
            },
        ]);
        setTooltip(null);
        setTooltipComment("");
        window.getSelection()?.removeAllRanges();
    };

    const removeComment = (id) => {
        setComments((prev) => prev.filter((c) => c.id !== id));
    };

    const applyAllFeedback = async () => {
        if (comments.length === 0) return;
        setLoading(true);
        try {
            const payload = {
                comments: comments.map(({ selectedText, comment, feedback_type }) => ({
                    selected_text: selectedText,
                    comment,
                    feedback_type,
                })),
                ...settings,
            };
            const result = await applyInlineFeedback(payload);
            onResult(result);
            setComments([]);
        } catch (err) {
            alert(`Feedback error: ${err.message}`);
        } finally {
            setLoading(false);
        }
    };

    // ── Export helpers ──
    const getNarrativeText = () => results.narrative_output || "";

    const handleDownloadPdf = () => {
        const text = getNarrativeText();
        const printWindow = window.open("", "_blank");
        printWindow.document.write(`<!DOCTYPE html><html><head>
            <title>SAR Narrative</title>
            <style>
                body { font-family: 'Georgia', serif; max-width: 700px; margin: 40px auto; padding: 0 20px; color: #1a1a1a; font-size: 13px; line-height: 1.7; }
                h1 { text-align: center; font-size: 16px; letter-spacing: 2px; text-transform: uppercase; border-bottom: 2px solid #333; padding-bottom: 8px; }
                .conf { text-align: center; font-size: 10px; letter-spacing: 3px; text-transform: uppercase; color: #666; margin-bottom: 4px; }
                h2 { font-size: 12px; text-transform: uppercase; letter-spacing: 1.5px; border-bottom: 1px solid #999; padding-bottom: 4px; margin-top: 24px; }
                p { margin: 6px 0; text-align: justify; }
                @media print { body { margin: 0; } }
            </style></head><body>
            <p class="conf">Confidential — For Regulatory Use Only</p>
            <h1>Suspicious Activity Report</h1>
            ${formatForHtml(text)}
        </body></html>`);
        printWindow.document.close();
        setTimeout(() => { printWindow.print(); }, 400);
    };

    const handleDownloadDocx = async () => {
        const text = getNarrativeText();
        const sections = parseNarrativeSections(text);

        const children = [
            new Paragraph({
                alignment: AlignmentType.CENTER,
                children: [new TextRun({ text: "CONFIDENTIAL — FOR REGULATORY USE ONLY", size: 18, color: "666666", font: "Georgia" })],
                spacing: { after: 100 },
            }),
            new Paragraph({
                alignment: AlignmentType.CENTER,
                heading: HeadingLevel.HEADING_1,
                children: [new TextRun({ text: "SUSPICIOUS ACTIVITY REPORT", bold: true, size: 28, font: "Georgia" })],
                spacing: { after: 200 },
            }),
        ];

        for (const section of sections) {
            if (section.type === "header") {
                children.push(new Paragraph({
                    heading: HeadingLevel.HEADING_2,
                    children: [new TextRun({ text: section.text, bold: true, size: 22, font: "Georgia" })],
                    spacing: { before: 300, after: 100 },
                    border: { bottom: { style: "single", size: 1, color: "999999" } },
                }));
            } else {
                children.push(new Paragraph({
                    children: [new TextRun({ text: section.text, size: 22, font: "Georgia" })],
                    spacing: { after: 80 },
                }));
            }
        }

        const doc = new Document({
            sections: [{ children }],
        });

        const blob = await Packer.toBlob(doc);
        saveAs(blob, "SAR_Narrative.docx");
    };

    const cleaned = cleanNarrative(getNarrativeText());

    return (
        <div className="space-y-6">
            {/* ── Header bar ── */}
            <div className="flex items-center justify-between flex-wrap gap-2">
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200">
                    Generated SAR Narrative
                </h3>
                <div className="flex gap-2 flex-wrap">
                    <button onClick={() => navigator.clipboard.writeText(getNarrativeText())}
                        className="text-xs px-3 py-1.5 bg-slate-700 hover:bg-slate-600 dark:bg-slate-600 dark:hover:bg-slate-500 text-white rounded transition-colors">
                        Copy Text
                    </button>
                    <button onClick={handleDownloadPdf}
                        className="text-xs px-3 py-1.5 bg-slate-700 hover:bg-slate-600 dark:bg-slate-600 dark:hover:bg-slate-500 text-white rounded transition-colors"
                        disabled={!cleaned}>
                        Download PDF
                    </button>
                    <button onClick={handleDownloadDocx}
                        className="text-xs px-3 py-1.5 bg-slate-700 hover:bg-slate-600 dark:bg-slate-600 dark:hover:bg-slate-500 text-white rounded transition-colors"
                        disabled={!cleaned}>
                        Download DOCX
                    </button>
                </div>
            </div>

            {/* ── Instruction banner ── */}
            {cleaned && (
                <p className="text-xs text-slate-500 dark:text-slate-400 italic border border-dashed border-slate-300 dark:border-slate-600 rounded px-3 py-2">
                    Highlight any text in the narrative below to add a comment. Your comments will be used as feedback to regenerate the narrative.
                </p>
            )}

            {/* ── Main layout: Document + Comments sidebar ── */}
            <div className="flex gap-4 items-start">
                {/* Document */}
                <div className="flex-1 min-w-0 relative">
                    <div
                        ref={docRef}
                        onMouseUp={handleMouseUp}
                        className="bg-white dark:bg-[#1a2332] border border-gray-300 dark:border-slate-600 rounded shadow-sm relative select-text"
                        style={{ fontFamily: "'Georgia', 'Times New Roman', serif" }}
                    >
                        <div className="border-b border-gray-300 dark:border-slate-600 px-8 py-4 text-center">
                            <p className="text-[11px] tracking-[0.2em] uppercase text-gray-500 dark:text-gray-400 mb-1">
                                Confidential — For Regulatory Use Only
                            </p>
                            <h2 className="text-lg font-bold text-gray-900 dark:text-gray-100 tracking-wide uppercase">
                                Suspicious Activity Report
                            </h2>
                            <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">Draft Narrative</p>
                        </div>
                        <div className="px-8 py-6">
                            <SarDocument content={cleaned} comments={comments} />
                        </div>
                    </div>

                    {/* ── Floating tooltip ── */}
                    {tooltip && (
                        <div
                            ref={tooltipRef}
                            className="absolute z-50 bg-white dark:bg-slate-800 border border-gray-300 dark:border-slate-600 rounded-lg shadow-xl p-3 w-80"
                            style={{ left: Math.max(0, tooltip.x - 160), top: tooltip.y }}
                        >
                            <p className="text-xs text-slate-500 dark:text-slate-400 mb-1.5 truncate">
                                Selected: <span className="font-medium text-slate-700 dark:text-slate-300">"{tooltip.selectedText.slice(0, 60)}{tooltip.selectedText.length > 60 ? "..." : ""}"</span>
                            </p>
                            <select
                                value={tooltipType}
                                onChange={(e) => setTooltipType(e.target.value)}
                                className="w-full text-xs bg-gray-50 dark:bg-slate-700 border border-gray-200 dark:border-slate-600 text-slate-800 dark:text-slate-200 rounded px-2 py-1 mb-2"
                            >
                                <option value="correction">Correction</option>
                                <option value="addition">Addition</option>
                                <option value="removal">Removal</option>
                                <option value="style">Style Change</option>
                                <option value="general">General Comment</option>
                            </select>
                            <textarea
                                rows={2}
                                value={tooltipComment}
                                onChange={(e) => setTooltipComment(e.target.value)}
                                placeholder="Your comment or correction..."
                                className="w-full text-sm bg-gray-50 dark:bg-slate-700 border border-gray-200 dark:border-slate-600 text-slate-800 dark:text-slate-200 rounded px-2 py-1.5 placeholder-slate-400 dark:placeholder-slate-500 resize-none"
                                autoFocus
                                onKeyDown={(e) => {
                                    if (e.key === "Enter" && !e.shiftKey) {
                                        e.preventDefault();
                                        addComment();
                                    }
                                }}
                            />
                            <div className="flex justify-end gap-2 mt-2">
                                <button
                                    onClick={() => { setTooltip(null); setTooltipComment(""); }}
                                    className="text-xs px-2.5 py-1 text-slate-600 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200 transition-colors"
                                >
                                    Cancel
                                </button>
                                <button
                                    onClick={addComment}
                                    disabled={!tooltipComment.trim()}
                                    className="text-xs px-3 py-1 bg-cyan-600 hover:bg-cyan-700 disabled:bg-slate-400 text-white rounded transition-colors"
                                >
                                    Add Comment
                                </button>
                            </div>
                        </div>
                    )}
                </div>

                {/* ── Comments sidebar ── */}
                {canSubmitFeedback && comments.length > 0 && (
                    <div className="w-72 shrink-0 bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 rounded-lg shadow-sm overflow-hidden">
                        <div className="px-3 py-2 bg-gray-50 dark:bg-slate-700/50 border-b border-gray-200 dark:border-slate-600">
                            <span className="text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wide">
                                Comments ({comments.length})
                            </span>
                        </div>
                        <div className="max-h-125 overflow-y-auto divide-y divide-gray-100 dark:divide-slate-700">
                            {comments.map((c) => (
                                <div key={c.id} className="px-3 py-2.5 group">
                                    <div className="flex items-start justify-between gap-1">
                                        <p className="text-xs text-slate-500 dark:text-slate-400 italic leading-snug">
                                            "{c.selectedText.slice(0, 50)}{c.selectedText.length > 50 ? "..." : ""}"
                                        </p>
                                        <button
                                            onClick={() => removeComment(c.id)}
                                            className="text-slate-400 hover:text-red-500 text-xs opacity-0 group-hover:opacity-100 transition-opacity shrink-0"
                                            title="Remove comment"
                                        >
                                            ✕
                                        </button>
                                    </div>
                                    <span className="inline-block text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-700 text-slate-500 dark:text-slate-400 mt-1 mb-1 uppercase tracking-wide">
                                        {c.feedback_type}
                                    </span>
                                    <p className="text-sm text-slate-800 dark:text-slate-200 leading-snug">
                                        {c.comment}
                                    </p>
                                </div>
                            ))}
                        </div>
                        <div className="px-3 py-2 border-t border-gray-200 dark:border-slate-600">
                            <button
                                onClick={applyAllFeedback}
                                disabled={loading}
                                className="w-full text-sm px-3 py-2 bg-cyan-600 hover:bg-cyan-700 disabled:bg-slate-400 dark:disabled:bg-slate-600 text-white font-medium rounded transition-colors"
                            >
                                {loading ? "Regenerating..." : "Apply All Feedback"}
                            </button>
                        </div>
                    </div>
                )}
            </div>

            {/* ── Compliance Validation ── */}
            <div>
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-2">Compliance Validation</h3>
                <div className="bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 rounded-lg p-4 shadow-sm dark:shadow-none">
                    <ComplianceMarkdown content={results.compliance_output} fallback="Waiting for validation..." />
                </div>
            </div>
        </div>
    );
}


// ════════════════════════════════════════════════════════════
//  Narrative Rendering Helpers
// ════════════════════════════════════════════════════════════

const SECTION_HEADERS = [
    "SUBJECT IDENTIFICATION",
    "SUSPICIOUS ACTIVITY SUMMARY",
    "AUDIT TRAIL",
    "RED FLAGS IDENTIFIED",
    "RED FLAGS",
    "CONCLUSION",
];

function cleanNarrative(raw) {
    if (!raw) return raw;
    let text = raw;
    text = text.replace(/\*\*/g, "");
    const cutMarkers = [
        "PART C:", "AUDIT ANNOTATIONS", "Here is the complete JSON",
        "Here is the JSON", '"reasoning_steps"', '"audit_annotations"',
    ];
    for (const marker of cutMarkers) {
        const idx = text.indexOf(marker);
        if (idx > 0 && text.slice(0, idx).trim().length > 100) text = text.slice(0, idx).trim();
    }
    let firstHeaderIdx = -1;
    for (const h of SECTION_HEADERS) {
        const idx = text.indexOf(h);
        if (idx >= 0 && (firstHeaderIdx < 0 || idx < firstHeaderIdx)) firstHeaderIdx = idx;
    }
    if (firstHeaderIdx > 0) {
        const before = text.slice(0, firstHeaderIdx);
        if (before.includes('"reasoning_steps"') || before.includes("{") || before.includes("JSON format"))
            text = text.slice(text.lastIndexOf("\n", firstHeaderIdx) + 1);
    }
    text = text.replace(/^SAR Narrative\s*\(.*?\)\s*/i, "").trim();
    text = text.replace(/[\}\]\{]+\s*$/, "").trim();
    return text;
}

function isSectionHeader(trimmed) {
    for (const h of SECTION_HEADERS) {
        if (trimmed.startsWith(h)) return h;
    }
    return null;
}


function SarDocument({ content, comments }) {
    if (!content || content === "No narrative generated.") {
        return <p className="text-base text-gray-400 italic">The generated narrative will appear here after running the workflow.</p>;
    }

    const lines = content.split("\n");
    const elements = [];

    for (let i = 0; i < lines.length; i++) {
        const trimmed = lines[i].trim();
        if (!trimmed) { elements.push(<div key={i} className="h-2" />); continue; }

        const headerMatch = isSectionHeader(trimmed);
        if (headerMatch) {
            const colonIdx = trimmed.indexOf(":");
            const afterColon = colonIdx >= 0 ? trimmed.slice(colonIdx + 1).trim() : "";
            elements.push(
                <h3 key={`h-${i}`}
                    className="text-sm font-bold text-gray-900 dark:text-gray-100 tracking-wider uppercase mt-6 mb-2 border-b border-gray-300 dark:border-gray-600 pb-1"
                    style={{ fontFamily: "'Inter', 'Helvetica Neue', sans-serif" }}>
                    {headerMatch}
                </h3>
            );
            if (afterColon) elements.push(<p key={`p-${i}`} className="text-base text-gray-800 dark:text-gray-200 leading-relaxed mb-2">{highlightComments(afterColon, comments)}</p>);
            continue;
        }

        if (/^[-•*]\s/.test(trimmed)) {
            elements.push(
                <p key={i} className="text-base text-gray-800 dark:text-gray-200 leading-relaxed pl-6 mb-1" style={{ textIndent: "-1.2em", paddingLeft: "2em" }}>
                    {"•  "}{highlightComments(trimmed.replace(/^[-•*]\s*/, ""), comments)}
                </p>
            );
            continue;
        }

        if (/^\d+\.\s/.test(trimmed)) {
            elements.push(
                <p key={i} className="text-base text-gray-800 dark:text-gray-200 leading-relaxed pl-6 mb-1.5" style={{ textIndent: "-1.5em", paddingLeft: "2.2em" }}>
                    {highlightComments(trimmed, comments)}
                </p>
            );
            continue;
        }

        elements.push(
            <p key={i} className="text-base text-gray-800 dark:text-gray-200 leading-relaxed mb-2">
                {highlightComments(trimmed, comments)}
            </p>
        );
    }

    return <div>{elements}</div>;
}


/**
 * Highlight portions of text that have comments on them.
 */
function highlightComments(text, comments) {
    if (!comments || comments.length === 0) return text;

    // Find all comment matches in this line
    const matches = [];
    for (const c of comments) {
        let idx = text.indexOf(c.selectedText);
        if (idx === -1) {
            // Try a shorter match (first 40 chars)
            const short = c.selectedText.slice(0, 40);
            idx = text.indexOf(short);
            if (idx === -1) continue;
            matches.push({ start: idx, end: idx + short.length, comment: c });
        } else {
            matches.push({ start: idx, end: idx + c.selectedText.length, comment: c });
        }
    }

    if (matches.length === 0) return text;

    // Sort by position
    matches.sort((a, b) => a.start - b.start);

    // Build fragments
    const fragments = [];
    let cursor = 0;
    for (const m of matches) {
        if (m.start < cursor) continue; // Skip overlaps
        if (m.start > cursor) fragments.push(text.slice(cursor, m.start));
        fragments.push(
            <span
                key={`hl-${m.start}`}
                className="bg-yellow-200/60 dark:bg-yellow-500/20 border-b-2 border-yellow-400 dark:border-yellow-500 cursor-help"
                title={`[${m.comment.feedback_type}] ${m.comment.comment}`}
            >
                {text.slice(m.start, m.end)}
            </span>
        );
        cursor = m.end;
    }
    if (cursor < text.length) fragments.push(text.slice(cursor));
    return <>{fragments}</>;
}


// ════════════════════════════════════════════════════════════
//  Export Helpers
// ════════════════════════════════════════════════════════════

function formatForHtml(text) {
    const cleaned = cleanNarrative(text);
    if (!cleaned) return "<p><em>No narrative.</em></p>";
    const lines = cleaned.split("\n");
    let html = "";
    for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed) continue;
        if (isSectionHeader(trimmed)) {
            const colonIdx = trimmed.indexOf(":");
            html += `<h2>${colonIdx >= 0 ? trimmed.slice(0, colonIdx) : trimmed}</h2>`;
            const after = colonIdx >= 0 ? trimmed.slice(colonIdx + 1).trim() : "";
            if (after) html += `<p>${after}</p>`;
        } else {
            html += `<p>${trimmed}</p>`;
        }
    }
    return html;
}

function parseNarrativeSections(text) {
    const cleaned = cleanNarrative(text);
    if (!cleaned) return [];
    const lines = cleaned.split("\n");
    const sections = [];
    for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed) continue;
        if (isSectionHeader(trimmed)) {
            const colonIdx = trimmed.indexOf(":");
            sections.push({ type: "header", text: colonIdx >= 0 ? trimmed.slice(0, colonIdx) : trimmed });
            const after = colonIdx >= 0 ? trimmed.slice(colonIdx + 1).trim() : "";
            if (after) sections.push({ type: "paragraph", text: after });
        } else {
            sections.push({ type: "paragraph", text: trimmed });
        }
    }
    return sections;
}


// ════════════════════════════════════════════════════════════
//  Compliance Markdown
// ════════════════════════════════════════════════════════════

function ComplianceMarkdown({ content, fallback }) {
    const text = content || fallback || "";
    const lines = text.split("\n");
    const elements = [];
    for (let i = 0; i < lines.length; i++) {
        const line = lines[i];
        if (line.startsWith("### ")) elements.push(<h4 key={i} className="text-md font-semibold text-slate-800 dark:text-slate-200 mt-3 mb-1">{line.slice(4)}</h4>);
        else if (line.startsWith("---")) elements.push(<hr key={i} className="border-gray-200 dark:border-slate-700 my-2" />);
        else if (line.startsWith("- ")) elements.push(<p key={i} className="text-sm text-slate-600 dark:text-slate-300 ml-4" dangerouslySetInnerHTML={{ __html: "• " + line.slice(2).replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />);
        else if (line.trim()) elements.push(<p key={i} className="text-sm text-slate-600 dark:text-slate-300" dangerouslySetInnerHTML={{ __html: line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') }} />);
    }
    return <div className="space-y-0.5">{elements}</div>;
}
