'use client';

import React from 'react';
import { AlertCircle, Bell, BellOff, BellRing, CheckCircle2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface PushNotificationsSectionProps {
  pushPermission: NotificationPermission;
  isPushSubscribed: boolean;
  isPushLoading: boolean;
  pushMessage: { type: 'success' | 'error'; text: string } | null;
  onTogglePush: () => void;
}

export function PushNotificationsSection({
  pushPermission,
  isPushSubscribed,
  isPushLoading,
  pushMessage,
  onTogglePush,
}: PushNotificationsSectionProps) {
  return (
    <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-4">
      <div className="flex items-center justify-between pb-3 border-b border-white/5">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-blue-600/20 text-blue-400 flex items-center justify-center border border-blue-500/30">
            <Bell className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white tracking-tight">Browser Push Notifications</h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Receive native desktop and mobile renewal reminders 24h in advance
            </p>
          </div>
        </div>

        <div>
          {isPushSubscribed ? (
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Subscribed</span>
            </span>
          ) : pushPermission === 'denied' ? (
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/10 border border-rose-500/30 text-rose-300 flex items-center gap-1.5">
              <AlertCircle className="w-3.5 h-3.5" />
              <span>Blocked in Browser</span>
            </span>
          ) : (
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-500/10 border border-slate-500/30 text-slate-400">
              Disabled
            </span>
          )}
        </div>
      </div>

      <p className="text-xs text-slate-300 leading-relaxed">
        Stay on top of charges before they hit your bank card. When enabled, your browser will securely register a web push token to receive renewal notifications even when House of Subscriptions isn&apos;t open.
      </p>

      {pushMessage && (
        <div
          role="status"
          className={`p-3 rounded-xl border text-xs flex items-center gap-2 ${
            pushMessage.type === 'success'
              ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300'
              : 'bg-rose-500/10 border-rose-500/20 text-rose-300'
          }`}
        >
          {pushMessage.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          ) : (
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
          )}
          <span>{pushMessage.text}</span>
        </div>
      )}

      <div className="p-4 rounded-xl bg-white/[0.02] border border-white/5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold text-white block">Renewal Alert Push Channel</span>
          <span className="text-[11px] text-slate-400">
            {isPushSubscribed
              ? 'Active • Web Push notifications will trigger 24h prior to subscription renewals'
              : 'Inactive • Click Enable to grant browser permission and receive instant alerts'}
          </span>
        </div>

        <Button
          variant={isPushSubscribed ? 'secondary' : 'primary'}
          size="sm"
          onClick={onTogglePush}
          isLoading={isPushLoading}
          icon={isPushSubscribed ? <BellOff className="w-4 h-4" /> : <BellRing className="w-4 h-4" />}
        >
          {isPushSubscribed ? 'Disable Push Alerts' : 'Enable Push Notifications'}
        </Button>
      </div>
    </div>
  );
}
