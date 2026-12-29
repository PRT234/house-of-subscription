'use client';

import React from 'react';
import { User } from 'lucide-react';

interface ProfileSectionProps {
  displayName?: string;
  email?: string;
  authProvider?: string;
}

export function ProfileSection({ displayName, email, authProvider }: ProfileSectionProps) {
  return (
    <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-4">
      <div className="flex items-center gap-3 pb-3 border-b border-white/5">
        <div className="w-9 h-9 rounded-xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center border border-indigo-500/30">
          <User className="w-5 h-5" />
        </div>
        <div>
          <h3 className="text-base font-bold text-white tracking-tight">Account Profile</h3>
          <p className="text-xs text-slate-400 mt-0.5">Your identity and authentication provider</p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
        <div>
          <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block">
            Display Name
          </span>
          <span className="text-sm font-bold text-white mt-1 block">
            {displayName || 'Member'}
          </span>
        </div>

        <div>
          <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block">
            Email Address
          </span>
          <span className="text-sm font-bold text-white mt-1 block truncate">
            {email}
          </span>
        </div>

        <div>
          <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block">
            Auth Provider
          </span>
          <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-white/5 border border-white/10 text-slate-300 mt-1 inline-block uppercase">
            {authProvider || 'Email'}
          </span>
        </div>
      </div>
    </div>
  );
}
