import { createContext, useContext, useState, useCallback } from "react";

/**
 * Role-based access control for Axiom.
 *
 * Roles:
 *   admin      — Full access: config, debug, prompt inspector, all tabs
 *   analyst    — Case input, run workflow, narrative, intelligence, visualize, feedback
 *   reviewer   — Read-only: narrative, compliance, intelligence, visualize
 *   auditor    — Read-only: narrative, compliance, debug (prompt logs), visualize
 */

const ROLES = {
    admin: {
        label: "Admin",
        description: "Full system access including configuration and prompt debugging",
        tabs: ["config", "case", "run", "debug", "prompt_inspector", "intel", "narrative", "compliance_detail", "visualize"],
        canRunWorkflow: true,
        canEditConfig: true,
        canViewPrompts: true,
        canSubmitFeedback: true,
    },
    analyst: {
        label: "Analyst",
        description: "Run investigations, generate narratives, and provide feedback",
        tabs: ["case", "run", "intel", "narrative", "visualize"],
        canRunWorkflow: true,
        canEditConfig: false,
        canViewPrompts: false,
        canSubmitFeedback: true,
    },
    reviewer: {
        label: "Reviewer",
        description: "Review generated narratives and compliance results",
        tabs: ["narrative", "intel", "visualize"],
        canRunWorkflow: false,
        canEditConfig: false,
        canViewPrompts: false,
        canSubmitFeedback: false,
    },
    auditor: {
        label: "Auditor",
        description: "Audit narratives, compliance, and full prompt logs",
        tabs: ["narrative", "debug", "prompt_inspector", "intel", "compliance_detail", "visualize"],
        canRunWorkflow: false,
        canEditConfig: false,
        canViewPrompts: true,
        canSubmitFeedback: false,
    },
};

// Demo users — in production this would be backed by an auth service
const DEMO_USERS = {
    admin: { username: "admin", password: "admin", role: "admin", name: "System Admin" },
    analyst: { username: "analyst", password: "analyst", role: "analyst", name: "SAR Analyst" },
    reviewer: { username: "reviewer", password: "reviewer", role: "reviewer", name: "Compliance Reviewer" },
    auditor: { username: "auditor", password: "auditor", role: "auditor", name: "Internal Auditor" },
};

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [user, setUser] = useState(() => {
        const saved = localStorage.getItem("axiom_user");
        if (saved) {
            try { return JSON.parse(saved); } catch { return null; }
        }
        return null;
    });

    const login = useCallback((username, password) => {
        const found = Object.values(DEMO_USERS).find(
            (u) => u.username === username && u.password === password
        );
        if (!found) return { success: false, error: "Invalid credentials" };
        const userData = { username: found.username, role: found.role, name: found.name };
        setUser(userData);
        localStorage.setItem("axiom_user", JSON.stringify(userData));
        return { success: true };
    }, []);

    const logout = useCallback(() => {
        setUser(null);
        localStorage.removeItem("axiom_user");
    }, []);

    const hasTab = useCallback((tabId) => {
        if (!user) return false;
        return ROLES[user.role]?.tabs.includes(tabId) ?? false;
    }, [user]);

    const can = useCallback((permission) => {
        if (!user) return false;
        return ROLES[user.role]?.[permission] ?? false;
    }, [user]);

    return (
        <AuthContext.Provider value={{ user, login, logout, hasTab, can, roles: ROLES }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const ctx = useContext(AuthContext);
    if (!ctx) throw new Error("useAuth must be used within AuthProvider");
    return ctx;
}

export { ROLES, DEMO_USERS };
