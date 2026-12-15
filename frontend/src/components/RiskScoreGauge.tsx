import { PolarAngleAxis, RadialBar, RadialBarChart, ResponsiveContainer } from "recharts";
import { ShieldAlert, ShieldCheck, ShieldQuestion } from "lucide-react";

export type RiskBand =
  | "LOW_RISK"
  | "MODERATE_RISK"
  | "SUSPICIOUS"
  | "HIGH_RISK"
  | "VERY_HIGH_RISK";

export interface RiskScoreGaugeProps {
  score: number;
  confidence?: number;
  uncertainty?: number;
  band?: RiskBand;
  title?: string;
  disclaimer?: string;
}

interface BandMeta {
  band: RiskBand;
  label: string;
  range: string;
  color: string;
  badgeClass: string;
}

const BAND_METADATA: BandMeta[] = [
  {
    band: "LOW_RISK",
    label: "Low Risk",
    range: "0–20",
    color: "#10b981",
    badgeClass:
      "bg-emerald-100 text-emerald-800 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800",
  },
  {
    band: "MODERATE_RISK",
    label: "Moderate Risk",
    range: "21–40",
    color: "#3b82f6",
    badgeClass:
      "bg-blue-100 text-blue-800 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800",
  },
  {
    band: "SUSPICIOUS",
    label: "Suspicious",
    range: "41–60",
    color: "#f59e0b",
    badgeClass:
      "bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800",
  },
  {
    band: "HIGH_RISK",
    label: "High Risk",
    range: "61–80",
    color: "#f97316",
    badgeClass:
      "bg-orange-100 text-orange-800 border-orange-200 dark:bg-orange-950/60 dark:text-orange-300 dark:border-orange-800",
  },
  {
    band: "VERY_HIGH_RISK",
    label: "Very High Risk",
    range: "81–100",
    color: "#ef4444",
    badgeClass:
      "bg-rose-100 text-rose-800 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800",
  },
];

export function resolveRiskBand(score: number): RiskBand {
  const clamped = Math.max(0, Math.min(100, score));
  if (clamped <= 20) return "LOW_RISK";
  if (clamped <= 40) return "MODERATE_RISK";
  if (clamped <= 60) return "SUSPICIOUS";
  if (clamped <= 80) return "HIGH_RISK";
  return "VERY_HIGH_RISK";
}

export function RiskScoreGauge({
  score,
  confidence = 0.85,
  uncertainty,
  band,
  title = "Hybrid Fraud Risk Score",
  disclaimer = "Probabilistic indicator for decision support; not definitive proof of fraud.",
}: RiskScoreGaugeProps) {
  const clampedScore = Math.round(Math.max(0, Math.min(100, score)) * 10) / 10;
  const activeBand = band ?? resolveRiskBand(clampedScore);
  const meta = BAND_METADATA.find((m) => m.band === activeBand) ?? BAND_METADATA[0];
  const confPct = Math.round(Math.max(0, Math.min(1, confidence)) * 100);
  const uncPct =
    uncertainty !== undefined
      ? Math.round(Math.max(0, Math.min(1, uncertainty)) * 100)
      : 100 - confPct;

  const chartData = [{ name: "Risk", value: clampedScore, fill: meta.color }];

  const StatusIcon =
    activeBand === "LOW_RISK"
      ? ShieldCheck
      : activeBand === "MODERATE_RISK" || activeBand === "SUSPICIOUS"
      ? ShieldQuestion
      : ShieldAlert;

  return (
    <section
      aria-label={title}
      className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">{title}</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Calibrated 0–100 hybrid multi-modal assessment
          </p>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${meta.badgeClass}`}
        >
          <StatusIcon className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{meta.label}</span>
        </span>
      </div>

      <div className="mt-4 grid items-center gap-6 md:grid-cols-2">
        <div
          className="relative mx-auto h-48 w-full max-w-[240px]"
          role="meter"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={clampedScore}
          aria-valuetext={`${clampedScore} out of 100 (${meta.label})`}
        >
          <ResponsiveContainer width="100%" height="100%">
            <RadialBarChart
              cx="50%"
              cy="62%"
              innerRadius="72%"
              outerRadius="100%"
              barSize={16}
              startAngle={180}
              endAngle={0}
              data={chartData}
            >
              <PolarAngleAxis type="number" domain={[0, 100]} angleAxisId={0} tick={false} />
              <RadialBar
                background={{ fill: "rgba(148, 163, 184, 0.22)" }}
                dataKey="value"
                cornerRadius={8}
              />
            </RadialBarChart>
          </ResponsiveContainer>
          <div className="pointer-events-none absolute inset-x-0 bottom-5 text-center">
            <div className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
              {clampedScore}
            </div>
            <div className="text-xs font-medium text-slate-500 dark:text-slate-400">out of 100</div>
          </div>
        </div>

        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
              <div className="text-xs text-slate-500 dark:text-slate-400">Model Confidence</div>
              <div className="mt-1 text-lg font-semibold text-slate-900 dark:text-slate-100">
                {confPct}%
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
              <div className="text-xs text-slate-500 dark:text-slate-400">Uncertainty</div>
              <div className="mt-1 text-lg font-semibold text-slate-900 dark:text-slate-100">
                {uncPct}%
              </div>
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex justify-between text-xs font-medium text-slate-600 dark:text-slate-300">
              <span>5-Tier Risk Scale</span>
              <span>{meta.range}</span>
            </div>
            <div className="grid grid-cols-5 gap-1" aria-label="Risk band segments">
              {BAND_METADATA.map((tier) => {
                const isSelected = tier.band === activeBand;
                return (
                  <div
                    key={tier.band}
                    title={`${tier.label} (${tier.range})`}
                    className={`rounded px-1.5 py-1 text-center text-[10px] font-semibold transition-all ${
                      isSelected
                        ? "ring-2 ring-slate-900 dark:ring-white opacity-100"
                        : "opacity-45"
                    }`}
                    style={{ backgroundColor: tier.color, color: "#ffffff" }}
                  >
                    {tier.range}
                  </div>
                );
              })}
            </div>
          </div>

          <p className="text-xs text-slate-500 dark:text-slate-400">{disclaimer}</p>
        </div>
      </div>
    </section>
  );
}
