import { useState, useEffect } from "react";

export default function ConfigurationTab({ settings, setSettings, modelChoices }) {
    return (
        <div className="space-y-8">
            {/* Token Status */}
            <section>
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-4">API Token Status</h3>
                <div className="flex items-center gap-2 text-sm text-emerald-600 dark:text-emerald-400">
                    <span className="inline-block w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                    API tokens are managed server-side via environment variables (round-robin pool)
                </div>
            </section>

            {/* Agent Model Selection */}
            <section>
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-4">Agent Model Selection</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
                    <ModelDropdown label="Crime Detection" value={settings.crime_model} choices={modelChoices}
                        onChange={(v) => setSettings({ ...settings, crime_model: v })} />
                    <ModelDropdown label="Planning" value={settings.planning_model} choices={modelChoices}
                        onChange={(v) => setSettings({ ...settings, planning_model: v })} />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
                    <ModelDropdown label="Narrative" value={settings.narrative_model} choices={modelChoices}
                        onChange={(v) => setSettings({ ...settings, narrative_model: v })} />
                    <ModelDropdown label="Compliance" value={settings.compliance_model} choices={modelChoices}
                        onChange={(v) => setSettings({ ...settings, compliance_model: v })} />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <ModelDropdown label="All Typology Agents" value={settings.typology_model} choices={modelChoices}
                        onChange={(v) => setSettings({ ...settings, typology_model: v })} />
                </div>
            </section>

            {/* LLM Generation Parameters */}
            <section>
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-4">LLM Generation Parameters</h3>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
                    <div>
                        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
                            Temperature: {settings.temperature.toFixed(2)}
                        </label>
                        <input
                            type="range" min={0} max={1.5} step={0.05}
                            value={settings.temperature}
                            onChange={(e) => setSettings({ ...settings, temperature: parseFloat(e.target.value) })}
                            className="w-full accent-cyan-500"
                        />
                        <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                            <span>0.00</span><span>1.50</span>
                        </div>
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
                            Top-P: {settings.top_p.toFixed(2)}
                        </label>
                        <input
                            type="range" min={0} max={1} step={0.05}
                            value={settings.top_p}
                            onChange={(e) => setSettings({ ...settings, top_p: parseFloat(e.target.value) })}
                            className="w-full accent-cyan-500"
                        />
                        <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                            <span>0.00</span><span>1.00</span>
                        </div>
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
                            Top-K: {settings.top_k}
                        </label>
                        <input
                            type="range" min={1} max={100} step={1}
                            value={settings.top_k}
                            onChange={(e) => setSettings({ ...settings, top_k: parseInt(e.target.value) })}
                            className="w-full accent-cyan-500"
                        />
                        <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                            <span>1</span><span>100</span>
                        </div>
                    </div>
                </div>
            </section>

            {/* Workflow Feature Toggles */}
            <section>
                <h3 className="text-lg font-semibold text-slate-800 dark:text-slate-200 mb-4">Workflow Feature Toggles</h3>
                <div className="flex flex-wrap gap-6 mb-4">
                    <Toggle label="Enable Privacy Guard (PII anonymization)" checked={settings.enable_privacy_guard}
                        onChange={(v) => setSettings({ ...settings, enable_privacy_guard: v })} />
                    <Toggle label="Enable External Intelligence (MCP)" checked={settings.enable_external_intelligence}
                        onChange={(v) => setSettings({ ...settings, enable_external_intelligence: v })} />
                    <Toggle label="Enable Iterative Refinement" checked={settings.enable_iterative_refinement}
                        onChange={(v) => setSettings({ ...settings, enable_iterative_refinement: v })} />
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                    <div>
                        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
                            Max Refinement Iterations: {settings.max_iterations}
                        </label>
                        <input
                            type="range" min={1} max={5} step={1}
                            value={settings.max_iterations}
                            onChange={(e) => setSettings({ ...settings, max_iterations: parseInt(e.target.value) })}
                            className="w-full accent-cyan-500"
                        />
                        <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                            <span>1</span><span>5</span>
                        </div>
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">
                            Quality Threshold: {settings.quality_threshold.toFixed(2)}
                        </label>
                        <input
                            type="range" min={0.5} max={1} step={0.05}
                            value={settings.quality_threshold}
                            onChange={(e) => setSettings({ ...settings, quality_threshold: parseFloat(e.target.value) })}
                            className="w-full accent-cyan-500"
                        />
                        <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400">
                            <span>0.50</span><span>1.00</span>
                        </div>
                    </div>
                </div>
            </section>
        </div>
    );
}

function ModelDropdown({ label, value, choices, onChange }) {
    return (
        <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">{label}</label>
            <select
                value={value}
                onChange={(e) => onChange(e.target.value)}
                className="w-full bg-white dark:bg-slate-700 border border-gray-300 dark:border-slate-600 text-slate-900 dark:text-slate-200 rounded-lg px-3 py-2 focus:ring-2 focus:ring-cyan-500 focus:border-transparent"
            >
                {choices.map((m) => (
                    <option key={m} value={m}>{m}</option>
                ))}
            </select>
        </div>
    );
}

function Toggle({ label, checked, onChange }) {
    return (
        <label className="flex items-center gap-2 cursor-pointer">
            <input
                type="checkbox"
                checked={checked}
                onChange={(e) => onChange(e.target.checked)}
                className="w-4 h-4 accent-cyan-500 rounded"
            />
            <span className="text-sm text-slate-700 dark:text-slate-300">{label}</span>
        </label>
    );
}
