import { useState, useEffect } from "react";
import { AuthProvider, useAuth } from "./components/AuthContext";
import LoginScreen from "./components/LoginScreen";
import ConfigurationTab from "./components/ConfigurationTab";
import CaseInputTab from "./components/CaseInputTab";
import RunWorkflowTab from "./components/RunWorkflowTab";
import DebugOutputTab from "./components/DebugOutputTab";
import PromptInspectorTab from "./components/PromptInspectorTab";
import IntelligenceTab from "./components/IntelligenceTab";
import NarrativeTab from "./components/NarrativeTab";
import ComplianceDetailTab from "./components/ComplianceDetailTab";
import VisualizeTab from "./components/VisualizeTab";
import ThemeToggle from "./components/ThemeToggle";
import { fetchModels, runWorkflowWs } from "./api";
import { Shield, Search, Eye, ClipboardCheck, LogOut } from "lucide-react";

/* ── All available tabs ── */
const ALL_TABS = [
  { id: "config", label: "Configuration" },
  { id: "case", label: "Case Input" },
  { id: "run", label: "Run Workflow" },
  { id: "debug", label: "Debug Output" },
  { id: "prompt_inspector", label: "Prompt Inspector" },
  { id: "intel", label: "Intelligence" },
  { id: "narrative", label: "SAR Narrative" },
  { id: "compliance_detail", label: "Compliance" },
  { id: "visualize", label: "Visualize" },
];

/* ── Role badge colours & icons ── */
const ROLE_META = {
  admin: { color: "text-red-600 dark:text-red-400", bg: "bg-red-50 dark:bg-red-500/20", icon: Shield },
  analyst: { color: "text-blue-600 dark:text-blue-400", bg: "bg-blue-50 dark:bg-blue-500/20", icon: Search },
  reviewer: { color: "text-amber-600 dark:text-amber-400", bg: "bg-amber-50 dark:bg-amber-500/20", icon: Eye },
  auditor: { color: "text-emerald-600 dark:text-emerald-400", bg: "bg-emerald-50 dark:bg-emerald-500/20", icon: ClipboardCheck },
};

const DEFAULT_SETTINGS = {
  crime_model: "Llama 3.1 8B",
  planning_model: "Llama 3.1 8B",
  narrative_model: "Llama 3.1 70B",
  compliance_model: "Llama 3.1 70B",
  typology_model: "Llama 3.1 8B",
  enable_privacy_guard: true,
  enable_external_intelligence: true,
  enable_iterative_refinement: true,
  max_iterations: 3,
  quality_threshold: 0.7,
  temperature: 0.1,
  top_p: 0.9,
  top_k: 20,
};

const EMPTY_RESULTS = {
  steps_table: "",
  crime_debug: "",
  typology_debug: "",
  narrative_output: "",
  compliance_output: "",
  external_intel_output: "",
  privacy_output: "",
  llm_debug: "",
  raw_output: "",
  ingestion_info: null,
  prompt_logs: [],
};

/* ═══════════════ Inner app (wrapped by AuthProvider) ═══════════════ */
function AppInner() {
  const { user, logout, hasTab, can } = useAuth();

  /* ── Visible tabs for current role ── */
  const visibleTabs = ALL_TABS.filter((t) => hasTab(t.id));
  const [activeTab, setActiveTab] = useState(visibleTabs[0]?.id ?? "config");

  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [caseJson, setCaseJson] = useState("");
  const [results, setResults] = useState(EMPTY_RESULTS);
  const [loading, setLoading] = useState(false);
  const [modelChoices, setModelChoices] = useState([]);
  const [liveSteps, setLiveSteps] = useState([]);
  const [liveMessages, setLiveMessages] = useState([]);

  useEffect(() => {
    fetchModels()
      .then(setModelChoices)
      .catch(() => {
        setModelChoices([
          "Mistral 7B v0.2", "Mistral 7B v0.3", "Mixtral 8x7B", "Mistral Nemo",
          "Llama 3.2 1B", "Llama 3.2 3B", "Llama 3.1 8B", "Llama 3.3 70B", "Llama 3.1 70B",
          "Phi-3 Mini", "Phi-3.5 Mini",
          "Gemma 2 2B", "Gemma 2 9B", "Gemma 2 27B",
          "Qwen 2.5 3B", "Qwen 2.5 7B", "Qwen 2.5 72B", "Qwen 2.5 Coder 32B",
          "DeepSeek R1", "Hermes 3 8B",
          "Gemini 3.0 Flash", "Gemini 2.5 Flash", "Gemini 2.0 Flash", "Gemini 1.5 Flash", "Gemini 1.5 Pro",
        ]);
      });
  }, []);

  /* ── Keep activeTab valid when role changes ── */
  useEffect(() => {
    if (!visibleTabs.find((t) => t.id === activeTab)) {
      setActiveTab(visibleTabs[0]?.id ?? "config");
    }
  }, [user]);

  const handleRunWorkflow = () => {
    if (!can("canRunWorkflow")) return alert("Your role cannot run workflows.");
    if (!caseJson) return alert("Please load or enter case data in Case Input.");
    setLoading(true);
    setResults(EMPTY_RESULTS);
    setLiveSteps([]);
    setLiveMessages([]);
    setActiveTab("run");

    runWorkflowWs(
      { case_json: caseJson, ...settings },
      {
        onProgress: (msg) => {
          setLiveMessages((prev) => [...prev, msg.message]);
        },
        onStep: (msg) => {
          setLiveSteps((prev) => [...prev, msg.step]);
        },
        onResult: (data) => {
          setResults(data);
          setLoading(false);
        },
        onError: (detail) => {
          alert(`Workflow error: ${detail}`);
          setLoading(false);
        },
      },
    );
  };

  const handleFeedbackResult = (data) => setResults(data);

  /* ── Role badge ── */
  const meta = ROLE_META[user.role] ?? ROLE_META.analyst;
  const RoleIcon = meta.icon;

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-linear-to-br dark:from-slate-900 dark:via-slate-800 dark:to-slate-900 text-slate-900 dark:text-white transition-colors duration-200">
      <div className="max-w-350 mx-auto px-4 py-6">
        {/* ── Header ── */}
        <header className="relative text-center mb-8">
          {/* Top-right controls */}
          <div className="absolute top-0 right-0 flex items-center gap-3">
            <ThemeToggle />
            <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full ${meta.bg} border border-white/10`}>
              <RoleIcon size={14} className={meta.color} />
              <span className={`text-xs font-semibold uppercase tracking-wide ${meta.color}`}>{user.role}</span>
              <span className="text-xs text-slate-400">({user.username})</span>
            </div>
            <button
              onClick={logout}
              className="p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-red-500/10 transition-colors"
              title="Sign out"
            >
              <LogOut size={16} />
            </button>
          </div>

          <h1 className="text-3xl font-bold bg-linear-to-r from-blue-600 to-cyan-600 dark:from-blue-400 dark:to-cyan-400 bg-clip-text text-transparent">
            Axiom
          </h1>
          <h2 className="text-lg text-slate-600 dark:text-slate-400 mt-1">
            A Multi-Agent SAR Generation Agent
          </h2>
          <p className="text-sm text-slate-500 mt-2 max-w-2xl mx-auto italic">
            FinCEN-compliant SAR narratives via Perceive-Reason-Act agents, CoT prompting &amp; Agent-as-a-Judge validation.
          </p>
        </header>

        {/* ── Tabs ── */}
        <div className="border-b border-gray-200 dark:border-slate-700 mb-6 overflow-x-auto">
          <nav className="flex gap-0 min-w-max">
            {visibleTabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-2.5 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${activeTab === tab.id
                  ? "border-cyan-600 text-cyan-700 dark:border-cyan-400 dark:text-cyan-400"
                  : "border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300 dark:text-slate-400 dark:hover:text-slate-200 dark:hover:border-slate-500"
                  }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* ── Tab Content ── */}
        <main className="bg-white dark:bg-slate-800/50 border border-gray-200 dark:border-slate-700 rounded-xl p-6 shadow-sm dark:shadow-none">
          {activeTab === "config" && (
            <ConfigurationTab settings={settings} setSettings={setSettings} modelChoices={modelChoices} />
          )}
          {activeTab === "case" && (
            <CaseInputTab caseJson={caseJson} setCaseJson={setCaseJson} />
          )}
          {activeTab === "run" && (
            <RunWorkflowTab onRun={handleRunWorkflow} loading={loading} results={results} liveSteps={liveSteps} liveMessages={liveMessages} />
          )}
          {activeTab === "debug" && (
            <DebugOutputTab results={results} />
          )}
          {activeTab === "prompt_inspector" && (
            <PromptInspectorTab results={results} />
          )}
          {activeTab === "intel" && (
            <IntelligenceTab results={results} />
          )}
          {activeTab === "narrative" && (
            <NarrativeTab
              results={results}
              settings={settings}
              onResult={handleFeedbackResult}
              loading={loading}
              setLoading={setLoading}
              canSubmitFeedback={can("canSubmitFeedback")}
            />
          )}
          {activeTab === "compliance_detail" && (
            <ComplianceDetailTab results={results} />
          )}
          {activeTab === "visualize" && (
            <VisualizeTab results={results} />
          )}
        </main>
      </div>
    </div>
  );
}

/* ═══════════════ Root component ═══════════════ */
export default function App() {
  return (
    <AuthProvider>
      <AuthGate />
    </AuthProvider>
  );
}

function AuthGate() {
  const { user } = useAuth();
  return user ? <AppInner /> : <LoginScreen />;
}
