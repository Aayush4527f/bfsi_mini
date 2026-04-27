/**
 * API client for Axiom backend.
 * All fetch calls to the FastAPI backend are centralized here.
 */

const API_BASE = "/api";

/**
 * Determine the WebSocket base URL from the current page location.
 */
function getWsBase() {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    return `${proto}//${window.location.host}${API_BASE}`;
}

export async function fetchModels() {
    const res = await fetch(`${API_BASE}/models`);
    if (!res.ok) throw new Error("Failed to fetch models");
    const data = await res.json();
    return data.models;
}

export async function fetchSampleCases() {
    const res = await fetch(`${API_BASE}/sample-cases`);
    if (!res.ok) throw new Error("Failed to fetch sample cases");
    const data = await res.json();
    return data.cases;
}

export async function fetchSampleCaseData(caseType) {
    const res = await fetch(`${API_BASE}/sample-cases/${caseType}`);
    if (!res.ok) throw new Error(`Failed to fetch case: ${caseType}`);
    return await res.json();
}

/**
 * Run the workflow over WebSocket with real-time progress callbacks.
 *
 * @param {object}   payload       - WorkflowRequest fields (case_json, models, etc.)
 * @param {function} onProgress    - Called with { type, message, step_index } for progress updates.
 * @param {function} onStep        - Called with { type, step: {Step, Agent, Status, Time}, step_index } per completed step.
 * @param {function} onResult      - Called with the full WorkflowResponse data when done.
 * @param {function} onError       - Called with an error string on failure.
 * @returns {function} abort — call this to close the WebSocket early.
 */
export function runWorkflowWs(payload, { onProgress, onStep, onResult, onError }) {
    const ws = new WebSocket(`${getWsBase()}/ws/workflow/run`);

    ws.onopen = () => {
        ws.send(JSON.stringify(payload));
    };

    ws.onmessage = (event) => {
        try {
            const msg = JSON.parse(event.data);
            switch (msg.type) {
                case "progress":
                    onProgress?.(msg);
                    break;
                case "step":
                    onStep?.(msg);
                    break;
                case "result":
                    onResult?.(msg.data);
                    break;
                case "error":
                    onError?.(msg.detail || "Unknown error");
                    break;
                default:
                    break;
            }
        } catch {
            // ignore malformed frames
        }
    };

    ws.onerror = () => {
        onError?.("WebSocket connection error");
    };

    ws.onclose = () => {
        // no-op — result already delivered
    };

    // Return an abort handle
    return () => {
        try { ws.close(); } catch { /* ignore */ }
    };
}

export async function runWorkflow(payload) {
    const res = await fetch(`${API_BASE}/workflow/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Workflow failed");
    }
    return await res.json();
}

export async function applyFeedback(payload) {
    const res = await fetch(`${API_BASE}/workflow/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Feedback failed");
    }
    return await res.json();
}

export async function applyInlineFeedback(payload) {
    const res = await fetch(`${API_BASE}/workflow/inline-feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Inline feedback failed");
    }
    return await res.json();
}

export async function validateSAR(payload) {
    const res = await fetch(`${API_BASE}/sar/validate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "SAR validation failed");
    }
    return await res.json();
}
