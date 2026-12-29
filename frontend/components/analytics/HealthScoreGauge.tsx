'use client';

import React from 'react';
import { ShieldCheck, AlertCircle, Sparkles, CheckCircle2, ChevronRight } from 'lucide-react';

export interface HealthScoreData {
  score: number;
  grade: string;
  breakdown: {
    stale_penalty: number;
    redundancy_penalty: number;
    trial_penalty: number;
    creep_penalty: number;
  };
  action_items: string[];
}

interface HealthScoreGaugeProps {
  data: HealthScoreData | null;
  isLoading?: boolean;
}

export const HealthScoreGauge: React.FC<HealthScoreGaugeProps> = ({
  data,
  isLoading = false,
}) => {
  if (isLoading || !data) {
    return (
      <div className="rounded-2xl glass-card border border-white/10 p-6 flex flex-col justify-center items-center h-full min-h-[280px] animate-pulse">
        <div className="w-32 h-32 rounded-full bg-white/5 mb-4" />
        <div className="h-4 w-28 bg-white/10 rounded mb-2" />
        <div className="h-3 w-40 bg-white/5 rounded" />
      </div>
    );
  }

  const { score, grade, breakdown, action_items } = data;

  // Grade color mapping
  const getColor = (s: number) => {
    if (s >= 90) return { stroke: '#10B981', text: 'text-emerald-400', bg: 'bg-emerald-500/10', border: 'border-emerald-500/20' };
    if (s >= 75) return { stroke: '#6366F1', text: 'text-indigo-400', bg: 'bg-indigo-500/10', border: 'border-indigo-500/20' };
    if (s >= 50) return { stroke: '#F59E0B', text: 'text-amber-400', bg: 'bg-amber-500/10', border: 'border-amber-500/20' };
    return { stroke: '#F43F5E', text: 'text-rose-400', bg: 'bg-rose-500/10', border: 'border-rose-500/20' };
  };

  const colorMeta = getColor(score);
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className="rounded-2xl glass-card border border-white/10 p-6 flex flex-col justify-between h-full">
      <div className="flex items-center justify-between pb-3 border-b border-white/5">
        <div>
          <h3 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-indigo-400" />
            Subscription Health Score
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Optimized rating based on renewals, audits, and redundancies
          </p>
        </div>
        <span className={`px-2.5 py-1 rounded-full text-xs font-bold border ${colorMeta.bg} ${colorMeta.text} ${colorMeta.border}`}>
          {grade}
        </span>
      </div>

      {/* Center Gauge & Breakdown */}
      <div className="grid grid-cols-1 sm:grid-cols-12 gap-6 items-center my-4">
        {/* Radial Gauge SVG */}
        <div className="sm:col-span-5 flex flex-col items-center justify-center">
          <div className="relative w-36 h-36 flex items-center justify-center">
            <svg className="w-full h-full -rotate-90 transform" viewBox="0 0 128 128">
              {/* Background circle */}
              <circle
                cx="64"
                cy="64"
                r={radius}
                className="text-white/10"
                strokeWidth="10"
                stroke="currentColor"
                fill="transparent"
              />
              {/* Progress arc */}
              <circle
                cx="64"
                cy="64"
                r={radius}
                stroke={colorMeta.stroke}
                strokeWidth="10"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                fill="transparent"
                style={{ transition: 'stroke-dashoffset 1s ease-in-out' }}
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
              <span className="text-3xl font-black text-white tracking-tight">{score}</span>
              <span className="text-[10px] text-slate-400 uppercase tracking-widest font-semibold mt-0.5">/ 100</span>
            </div>
          </div>
        </div>

        {/* Penalty breakdown chips */}
        <div className="sm:col-span-7 space-y-2">
          <div className="flex items-center justify-between text-xs p-2 rounded-xl bg-white/[0.02] border border-white/5">
            <span className="text-slate-400">90-Day Audit Freshness</span>
            <span className={breakdown.stale_penalty > 0 ? 'text-amber-400 font-semibold' : 'text-emerald-400 font-semibold'}>
              {breakdown.stale_penalty > 0 ? `-${breakdown.stale_penalty} pts` : 'Optimal'}
            </span>
          </div>

          <div className="flex items-center justify-between text-xs p-2 rounded-xl bg-white/[0.02] border border-white/5">
            <span className="text-slate-400">Category Redundancies</span>
            <span className={breakdown.redundancy_penalty > 0 ? 'text-amber-400 font-semibold' : 'text-emerald-400 font-semibold'}>
              {breakdown.redundancy_penalty > 0 ? `-${breakdown.redundancy_penalty} pts` : 'No Duplicates'}
            </span>
          </div>

          <div className="flex items-center justify-between text-xs p-2 rounded-xl bg-white/[0.02] border border-white/5">
            <span className="text-slate-400">Expiring Trials</span>
            <span className={breakdown.trial_penalty > 0 ? 'text-rose-400 font-semibold' : 'text-emerald-400 font-semibold'}>
              {breakdown.trial_penalty > 0 ? `-${breakdown.trial_penalty} pts` : 'Safe'}
            </span>
          </div>

          <div className="flex items-center justify-between text-xs p-2 rounded-xl bg-white/[0.02] border border-white/5">
            <span className="text-slate-400">Price Creep Management</span>
            <span className={breakdown.creep_penalty > 0 ? 'text-rose-400 font-semibold' : 'text-emerald-400 font-semibold'}>
              {breakdown.creep_penalty > 0 ? `-${breakdown.creep_penalty} pts` : 'Reviewed'}
            </span>
          </div>
        </div>
      </div>

      {/* Action Items List */}
      <div className="mt-2 pt-3 border-t border-white/5">
        <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
          Smart Recommendations
        </h4>
        <div className="space-y-1.5">
          {action_items.slice(0, 3).map((item, idx) => (
            <div key={idx} className="flex items-start gap-2 text-xs text-slate-400">
              <ChevronRight className="w-3.5 h-3.5 text-indigo-400 flex-shrink-0 mt-0.5" />
              <span>{item}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
