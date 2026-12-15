import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  FileSearch,
  LayoutDashboard,
  Link2,
  MailWarning,
  Menu,
  Moon,
  ShieldCheck,
  Sun,
  UserCheck,
  X,
} from "lucide-react";
import { RiskScoreGauge } from "./components/RiskScoreGauge";

interface HealthPayload {
  service: string;
  version: string;
  status: string;
  database: string;
  disclaimer: string;
}

const NAV_ITEMS = [
  { id: "overview", label: "Platform Overview", icon: LayoutDashboard },
  { id: "job-analysis", label: "Job Posting Scan", icon: FileSearch },
  { id: "url-check", label: "URL & Phishing Check", icon: Link2 },
  { id: "recruiter-verify", label: "Recruiter Verification", icon: UserCheck },
  { id: "message-scan", label: "Email & Message Scan", icon: MailWarning },
];

export default function App() {
  const [darkMode, setDarkMode] = useState<boolean>(false);
  const [sidebarOpen, setSidebarOpen] = useState<boolean>(false);
  const [activeNav, setActiveNav] = useState<string>("overview");
  const [previewScore, setPreviewScore] = useState<number>(74);
  const [health, setHealth] = useState<HealthPayload | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
  }, [darkMode]);

  useEffect(() => {
    const apiBase = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
    fetch(`${apiBase}/health/`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<HealthPayload>;
      })
      .then((data) => {
        setHealth(data);
        setHealthError(null);
      })
      .catch(() => {
        setHealthError("Backend API offline (start Django server on port 8000)");
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <div className="flex min-h-screen">
        {/* Sidebar */}
        <aside
          className={`fixed inset-y-0 left-0 z-30 w-64 transform border-r border-slate-200 bg-white p-4 transition-transform dark:border-slate-800 dark:bg-slate-900 lg:static lg:translate-x-0 ${
            sidebarOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="mb-8 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-7 w-7 text-indigo-600 dark:text-indigo-400" />
              <div>
                <h1 className="text-base font-bold tracking-tight">JobGuard AI</h1>
                <p className="text-xs text-slate-500 dark:text-slate-400">Recruitment Fraud Intelligence</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="rounded-lg p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden"
              aria-label="Close navigation"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <nav className="space-y-1" aria-label="Primary Navigation">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeNav === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setActiveNav(item.id);
                    setSidebarOpen(false);
                  }}
                  className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                      : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </aside>

        {/* Main content */}
        <div className="flex flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900 sm:px-6">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
                aria-label="Open navigation"
              >
                <Menu className="h-5 w-5" />
              </button>
              <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">
                Enterprise Risk &amp; XAI Console
              </span>
            </div>

            <button
              type="button"
              onClick={() => setDarkMode((prev) => !prev)}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
              aria-label="Toggle color theme"
            >
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              <span>{darkMode ? "Light Mode" : "Dark Mode"}</span>
            </button>
          </header>

          <main className="flex-1 space-y-6 p-4 sm:p-6">
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200">
              <div className="flex items-start gap-2.5">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <p>
                  <strong>Responsible AI Notice:</strong> Risk scores (0–100) are probabilistic decision-support
                  indicators and are never definitive proof of fraud.
                </p>
              </div>
            </div>

            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    API Status
                  </span>
                  <Activity className="h-4 w-4 text-indigo-500" />
                </div>
                <p className="mt-2 text-lg font-semibold">
                  {health ? health.status.toUpperCase() : healthError ? "OFFLINE" : "CHECKING..."}
                </p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {health ? `DB: ${health.database} · v${health.version}` : healthError ?? "Connecting to /api/v1/health/"}
                </p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Hybrid Engine
                </span>
                <p className="mt-2 text-lg font-semibold">8-Stage Architecture</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">NLP + ML + BERT + Recruiter + URL</p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Risk Thresholds
                </span>
                <p className="mt-2 text-lg font-semibold">0 – 100 Scale</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">5 configurable risk bands</p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Project Backlog
                </span>
                <p className="mt-2 text-lg font-semibold">20 Modules / 200 Tasks</p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Milestone M4 ready</p>
              </div>
            </section>

            <section className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900">
                <label
                  htmlFor="risk-gauge-preview"
                  className="text-xs font-medium text-slate-700 dark:text-slate-200"
                >
                  Interactive Risk Band Preview: <span className="font-semibold">{previewScore}/100</span>
                </label>
                <input
                  id="risk-gauge-preview"
                  type="range"
                  min={0}
                  max={100}
                  value={previewScore}
                  onChange={(e) => setPreviewScore(Number(e.target.value))}
                  className="w-full max-w-xs accent-indigo-600"
                />
              </div>
              <RiskScoreGauge score={previewScore} confidence={0.88} uncertainty={0.12} />
            </section>
          </main>
        </div>
      </div>
    </div>
  );
}
