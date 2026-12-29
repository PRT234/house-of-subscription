'use client';

import React, { useState, useEffect, useEffectEvent } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useFeatures } from '@/lib/features';
import { Button } from '@/components/ui/Button';
import {
  ShieldAlert,
  Trash2,
  Mail,
  Building,
  RefreshCcw,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  Loader2,
} from 'lucide-react';

interface DetectedSubscription {
  merchant: string;
  amount: number;
  currency: string;
  frequency: string;
  date: string;
  confidence: number;
  selected?: boolean;
}

interface EmailAccount {
  id: string;
  email_address: string;
  connected_at: string;
  last_scanned_at: string | null;
}

interface BankConnection {
  id: string;
  institution_name: string;
  connected_at: string;
}

export default function PrivacySettingsPage() {
  const router = useRouter();
  const { logout } = useAuth();
  const { features, loading: featuresLoading } = useFeatures();

  const [emailAccounts, setEmailAccounts] = useState<EmailAccount[]>([]);
  const [bankConnections, setBankConnections] = useState<BankConnection[]>([]);
  
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const [scanningId, setScanningId] = useState<string | null>(null);
  const [scanResults, setScanResults] = useState<DetectedSubscription[] | null>(null);
  const [importingCandidates, setImportingCandidates] = useState(false);
  const [scanMessage, setScanMessage] = useState<string | null>(null);

  const fetchEmailAccounts = () => api.get<EmailAccount[]>('/api/email/accounts').then(setEmailAccounts).catch(console.error);
  const fetchBankConnections = () => api.get<BankConnection[]>('/api/plaid/connections').then(setBankConnections).catch(console.error);
  const refreshConnections = useEffectEvent(() => {
    if (!featuresLoading) {
      if (features.email_scan) fetchEmailAccounts();
      if (features.bank_link) fetchBankConnections();
    }
  });
  useEffect(() => { refreshConnections(); }, [featuresLoading, features]);

  const handleDeleteAccount = async () => {
    if (!window.confirm('⚠️ WARNING: This will permanently delete your account, all subscriptions, and remove all associated data. This action CANNOT be undone. Are you sure you want to proceed?')) {
      return;
    }

    setIsDeleting(true);
    setDeleteError(null);
    try {
      await api.delete('/api/auth/delete-account');
      await logout();
      router.push('/login');
    } catch (err: any) {
      setDeleteError(err?.message || 'Failed to delete account');
      setIsDeleting(false);
    }
  };

  const handleDisconnectEmail = async (id: string) => {
    if (!window.confirm('Disconnect this email account?')) return;
    try {
      await api.delete(`/api/email/accounts/${id}`);
      fetchEmailAccounts();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDisconnectBank = async (id: string) => {
    if (!window.confirm('Disconnect this bank account?')) return;
    try {
      await api.delete(`/api/plaid/connections/${id}`);
      fetchBankConnections();
    } catch (e) {
      console.error(e);
    }
  };

  const handleScanEmail = async (id: string) => {
    setScanningId(id);
    setScanMessage(null);
    setScanResults(null);
    try {
      const res = await api.post<{
        status: string;
        detected_subscriptions: DetectedSubscription[];
        count: number;
      }>(`/api/email/scan/${id}`);
      if (res.detected_subscriptions && res.detected_subscriptions.length > 0) {
        setScanResults(res.detected_subscriptions.map(s => ({ ...s, selected: true })));
      } else {
        setScanMessage('Scan complete: No recurring subscription receipts were detected in the past 45 days.');
      }
      fetchEmailAccounts();
    } catch (err: any) {
      setScanMessage(err?.message || 'Email scan failed.');
    } finally {
      setScanningId(null);
    }
  };

  const handleConfirmImport = async () => {
    if (!scanResults) return;
    const toImport = scanResults.filter(s => s.selected);
    if (toImport.length === 0) {
      alert('Please select at least one subscription to import.');
      return;
    }
    setImportingCandidates(true);
    try {
      for (const item of toImport) {
        await api.post('/api/subscriptions/', {
          name: item.merchant,
          amount: item.amount,
          currency: item.currency || 'INR',
          billing_frequency: item.frequency || 'monthly',
          next_renewal_date: item.date || new Date().toISOString().split('T')[0],
          category: 'other',
          status: 'active',
          notes: 'Auto-detected via Gmail receipt scan'
        });
      }
      alert(`Successfully imported ${toImport.length} subscription(s)!`);
      setScanResults(null);
      setScanMessage(`Imported ${toImport.length} subscriptions into your catalog.`);
    } catch (err: any) {
      alert(err?.message || 'Failed to import some subscriptions.');
    } finally {
      setImportingCandidates(false);
    }
  };

  if (featuresLoading) {
    return <div className="text-white text-sm">Loading privacy settings...</div>;
  }

  return (
    <div className="space-y-8 max-w-4xl pb-16">
      <div>
        <h1 className="text-2xl sm:text-3xl font-black text-white tracking-tight">
          Privacy & Integrations
        </h1>
        <p className="text-xs sm:text-sm text-slate-400 mt-1">
          Manage your connected accounts, data integrations, and account deletion.
        </p>
      </div>

      {/* EMAIL SCANNING */}
      {features.email_scan && (
        <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-4">
          <div className="flex items-center gap-3 border-b border-white/5 pb-3">
            <div className="w-9 h-9 rounded-xl bg-purple-600/20 text-purple-400 flex items-center justify-center border border-purple-500/30">
              <Mail className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white tracking-tight">Gmail Inbox Scanning</h3>
              <p className="text-xs text-slate-400 mt-0.5">Allow our AI to securely scan for subscription receipts.</p>
            </div>
          </div>
          
          <div className="space-y-3">
            {scanMessage && (
              <div className="p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                <span>{scanMessage}</span>
              </div>
            )}

            {emailAccounts.length === 0 ? (
              <p className="text-sm text-slate-400">No email accounts connected.</p>
            ) : (
              emailAccounts.map(acc => (
                <div key={acc.id} className="flex flex-col sm:flex-row sm:items-center justify-between p-3.5 rounded-xl bg-white/[0.02] border border-white/5 gap-3">
                  <div>
                    <p className="text-sm font-semibold text-white">{acc.email_address}</p>
                    <p className="text-[11px] text-slate-400">Connected: {new Date(acc.connected_at).toLocaleDateString()}</p>
                    <p className="text-[11px] text-slate-400">
                      Connected: {new Date(acc.connected_at).toLocaleDateString()}
                      {acc.last_scanned_at && ` • Last Scanned: ${new Date(acc.last_scanned_at).toLocaleString()}`}
                    </p>
                  </div>
                  <Button variant="danger" size="sm" onClick={() => handleDisconnectEmail(acc.id)}>Disconnect</Button>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="secondary"
                      size="sm"
                      isLoading={scanningId === acc.id}
                      icon={<Sparkles className="w-3.5 h-3.5 text-purple-400" />}
                      onClick={() => handleScanEmail(acc.id)}
                    >
                      Scan Inbox
                    </Button>
                    <Button variant="danger" size="sm" onClick={() => handleDisconnectEmail(acc.id)}>
                      Disconnect
                    </Button>
                  </div>
                </div>
              ))
            )}

            {/* Candidate Review Table */}
            {scanResults && scanResults.length > 0 && (
              <div className="mt-4 p-4 rounded-xl bg-purple-500/[0.04] border border-purple-500/20 space-y-3 animate-fadeIn">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-bold text-white flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-purple-400" />
                    Detected Subscriptions ({scanResults.length})
                  </h4>
                  <Button
                    variant="primary"
                    size="sm"
                    isLoading={importingCandidates}
                    onClick={handleConfirmImport}
                  >
                    Confirm & Add Selected
                  </Button>
                </div>
                <div className="space-y-2">
                  {scanResults.map((sub, idx) => (
                    <label
                      key={idx}
                      className="flex items-center justify-between p-2.5 rounded-lg bg-black/20 border border-white/5 hover:border-purple-500/30 cursor-pointer transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <input
                          type="checkbox"
                          checked={sub.selected}
                          onChange={(e) => {
                            const updated = [...scanResults];
                            updated[idx].selected = e.target.checked;
                            setScanResults(updated);
                          }}
                          className="w-4 h-4 rounded border-white/20 text-indigo-600 focus:ring-0 bg-transparent"
                        />
                        <div>
                          <p className="text-xs font-bold text-white">{sub.merchant}</p>
                          <p className="text-[10px] text-slate-400">
                            {sub.currency} {sub.amount} • {sub.frequency} • {sub.date}
                          </p>
                        </div>
                      </div>
                      <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        {Math.round(sub.confidence * 100)}% Match
                      </span>
                    </label>
                  ))}
                </div>
              </div>
            )}
            
            <div className="pt-2">
              <Button variant="secondary" size="sm" onClick={() => alert('Connect your Google account with Gmail permissions in Google Cloud Console.')}>
                Connect Gmail Account
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* BANK LINKING */}
      {features.bank_link && (
        <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-4">
          <div className="flex items-center gap-3 border-b border-white/5 pb-3">
            <div className="w-9 h-9 rounded-xl bg-emerald-600/20 text-emerald-400 flex items-center justify-center border border-emerald-500/30">
              <Building className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white tracking-tight">Bank Accounts (Plaid)</h3>
              <p className="text-xs text-slate-400 mt-0.5">Securely link your bank to track subscription charges.</p>
            </div>
          </div>
          
          <div className="space-y-3">
            {bankConnections.length === 0 ? (
              <p className="text-sm text-slate-400">No bank accounts connected.</p>
            ) : (
              bankConnections.map(acc => (
                <div key={acc.id} className="flex items-center justify-between p-3 rounded-xl bg-white/[0.02] border border-white/5">
                  <div>
                    <p className="text-sm font-semibold text-white">{acc.institution_name}</p>
                    <p className="text-[11px] text-slate-400">Connected: {new Date(acc.connected_at).toLocaleDateString()}</p>
                  </div>
                  <Button variant="danger" size="sm" onClick={() => handleDisconnectBank(acc.id)}>Disconnect</Button>
                </div>
              ))
            )}
            
            <div className="pt-2">
              <Button variant="secondary" size="sm" onClick={() => alert('Plaid Link flow placeholder')}>
                Link Bank Account
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* DANGER ZONE */}
      <div className="rounded-2xl bg-rose-500/5 border border-rose-500/20 p-6 space-y-4">
        <div className="flex items-center gap-3 border-b border-rose-500/20 pb-3">
          <div className="w-9 h-9 rounded-xl bg-rose-600/20 text-rose-500 flex items-center justify-center border border-rose-500/30">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-rose-500 tracking-tight">Danger Zone</h3>
            <p className="text-xs text-rose-400/80 mt-0.5">Permanently delete all your data.</p>
          </div>
        </div>
        
        <p className="text-sm text-slate-300 leading-relaxed">
          Deleting your account will immediately remove all your personal data, subscription records, connected accounts, and configuration. <strong>This action cannot be undone.</strong>
        </p>

        {deleteError && (
          <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-rose-400 mt-0.5" />
            <p className="text-sm text-rose-400 font-medium">{deleteError}</p>
          </div>
        )}

        <div className="pt-2">
          <Button 
            variant="danger" 
            size="md" 
            onClick={handleDeleteAccount}
            isLoading={isDeleting}
            className="gap-2 font-bold"
          >
            <Trash2 className="w-4 h-4" />
            Delete My Account
          </Button>
        </div>
      </div>
    </div>
  );
}
