import { useState } from "react";
import { useAuth, ROLES, DEMO_USERS } from "./AuthContext";
import ThemeToggle from "./ThemeToggle";
import { Lock, User, Shield, Eye, Search, ClipboardCheck } from "lucide-react";

const ROLE_ICONS = {
    admin: Shield,
    analyst: Search,
    reviewer: Eye,
    auditor: ClipboardCheck,
};

const ROLE_COLORS = {
    admin: "from-red-500 to-orange-500",
    analyst: "from-blue-500 to-cyan-500",
    reviewer: "from-emerald-500 to-teal-500",
    auditor: "from-purple-500 to-indigo-500",
};

export default function LoginScreen() {
    const { login } = useAuth();
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [showQuickLogin, setShowQuickLogin] = useState(true);

    const handleSubmit = (e) => {
        e.preventDefault();
        setError("");
        const result = login(username, password);
        if (!result.success) setError(result.error);
    };

    const handleQuickLogin = (role) => {
        const u = DEMO_USERS[role];
        const result = login(u.username, u.password);
        if (!result.success) setError(result.error);
    };

    return (
        <div className="min-h-screen bg-slate-50 dark:bg-slate-900 flex items-center justify-center p-4 transition-colors duration-200">
            <div className="absolute top-4 right-4">
                <ThemeToggle />
            </div>
            <div className="w-full max-w-lg">
                {/* Logo / Title */}
                <div className="text-center mb-8">
                    <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-linear-to-br from-blue-600 to-cyan-600 mb-4 shadow-lg shadow-blue-500/25">
                        <Lock className="w-8 h-8 text-white" />
                    </div>
                    <h1 className="text-3xl font-bold bg-linear-to-r from-blue-600 to-cyan-600 dark:from-blue-400 dark:to-cyan-400 bg-clip-text text-transparent">
                        Axiom
                    </h1>
                    <p className="text-slate-500 dark:text-slate-400 mt-1 text-sm font-medium">
                        Multi-Agent SAR Narrative Generation System
                    </p>
                </div>

                {/* Login form */}
                <div className="bg-white dark:bg-slate-800 rounded-2xl p-8 shadow-xl border border-slate-200/50 dark:border-slate-700">
                    <form onSubmit={handleSubmit} className="space-y-5">
                        <div>
                            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5 font-semibold">Username</label>
                            <div className="relative">
                                <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                                <input
                                    type="text"
                                    value={username}
                                    onChange={(e) => setUsername(e.target.value)}
                                    className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent placeholder:text-slate-400 dark:placeholder:text-slate-500 transition-all"
                                    placeholder="Enter username"
                                    autoFocus
                                />
                            </div>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5 font-semibold">Password</label>
                            <div className="relative">
                                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                                <input
                                    type="password"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent placeholder:text-slate-400 dark:placeholder:text-slate-500 transition-all"
                                    placeholder="Enter password"
                                />
                            </div>
                        </div>

                        {error && (
                            <div className="text-red-600 dark:text-red-400 text-sm bg-red-50 dark:bg-red-500/10 border border-red-100 dark:border-red-500/30 rounded-lg px-3 py-2 font-medium">
                                {error}
                            </div>
                        )}

                        <button
                            type="submit"
                            className="w-full py-2.5 bg-linear-to-r from-blue-600 to-cyan-600 hover:from-blue-700 hover:to-cyan-700 text-white font-bold rounded-lg transition-all shadow-lg shadow-blue-500/25 active:scale-[0.98]"
                        >
                            Sign In
                        </button>
                    </form>

                    {/* Quick login buttons */}
                    <div className="mt-6 pt-6 border-t border-slate-100 dark:border-slate-700">
                        <button
                            onClick={() => setShowQuickLogin(!showQuickLogin)}
                            className="text-xs text-slate-400 dark:text-slate-500 hover:text-slate-600 dark:hover:text-slate-300 transition-colors mb-4 w-full text-center font-medium"
                        >
                            {showQuickLogin ? "Hide" : "Show"} demo quick-login
                        </button>

                        {showQuickLogin && (
                            <div className="grid grid-cols-2 gap-3">
                                {Object.entries(ROLES).map(([role, info]) => {
                                    const Icon = ROLE_ICONS[role];
                                    return (
                                        <button
                                            key={role}
                                            onClick={() => handleQuickLogin(role)}
                                            className="flex items-center gap-3 px-3 py-2.5 bg-white dark:bg-slate-700/50 hover:bg-slate-50 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-600 hover:border-blue-300 dark:hover:border-slate-500 rounded-xl transition-all group text-left shadow-sm"
                                        >
                                            <div className={`w-8 h-8 rounded-lg bg-linear-to-br ${ROLE_COLORS[role]} flex items-center justify-center shrink-0 shadow-sm`}>
                                                <Icon className="w-4 h-4 text-white" />
                                            </div>
                                            <div className="min-w-0">
                                                <p className="text-sm font-bold text-slate-800 dark:text-slate-200 group-hover:text-blue-600 dark:group-hover:text-blue-400 truncate">{info.label}</p>
                                                <p className="text-[10px] text-slate-500 truncate font-medium">{info.description.split(",")[0]}</p>
                                            </div>
                                        </button>
                                    );
                                })}
                            </div>
                        )}
                    </div>
                </div>

                <p className="text-center text-[11px] text-slate-500 dark:text-slate-400 mt-6 font-medium">
                    Demo credentials: username & password match role name (e.g. <span className="text-slate-700 dark:text-slate-300 font-bold">admin / admin</span>)
                </p>
            </div>
        </div>
    );
}
