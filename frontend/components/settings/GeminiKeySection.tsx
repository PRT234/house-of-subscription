'use client';

import React from 'react';
import { AlertCircle, CheckCircle2, ExternalLink, KeyRound, ShieldCheck, Sparkles, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

interface GeminiKeySectionProps {
  hasOwnKey: boolean;
  aiImportsUsed: number;
  geminiKeyInput: string;
  setGeminiKeyInput: (val: string) => void;
  isSavingKey: boolean;
  keySuccess: string | null;
  keyError: string | null;
  onSaveKey: (e: React.FormEvent) => void;
  onRemoveKey: () => void;
}

export function GeminiKeySection({
  hasOwnKey,
  aiImportsUsed,
  geminiKeyInput,
  setGeminiKeyInput,
  isSavingKey,
  keySuccess,
  keyError,
  onSaveKey,
  onRemoveKey,
}: GeminiKeySectionProps) {
  return (
    <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-5">
      <div className="flex items-center justify-between pb-3 border-b border-white/5">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-amber-500/20 text-amber-400 flex items-center justify-center border border-amber-500/30">
            <KeyRound className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white tracking-tight">AI Statement Key (BYOK)</h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Bring Your Own Key for unlimited bank statement & PDF extractions
            </p>
          </div>
        </div>

        {hasOwnKey ? (
          <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Custom Key Active</span>
          </span>
        ) : (
          <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/10 border border-amber-500/30 text-amber-300">
            Free Tier ({10 - aiImportsUsed}/10 free)
          </span>
        )}
      </div>

      <p className="text-xs text-slate-300 leading-relaxed">
        We provide 10 free AI extractions per account. You can connect your personal Google Gemini API key to unlock unlimited extractions. Your key is encrypted using{' '}
        <strong className="text-white">Fernet 128-bit AES encryption</strong> in our database and is never exposed to the client.
      </p>

      {keySuccess && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{keySuccess}</span>
        </div>
      )}

      {keyError && (
        <div role="alert" className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{keyError}</span>
        </div>
      )}

      {hasOwnKey ? (
        <div className="p-4 rounded-xl bg-emerald-500/[0.04] border border-emerald-500/20 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <span className="text-xs font-bold text-white block">Personal Gemini Key Configured</span>
            <span className="text-[11px] text-slate-400">
              Encrypted with Fernet • Unlimited statement parsing enabled
            </span>
          </div>
          <Button
            variant="danger"
            size="sm"
            onClick={onRemoveKey}
            icon={<Trash2 className="w-3.5 h-3.5" />}
          >
            Remove Key
          </Button>
        </div>
      ) : (
        <form onSubmit={onSaveKey} className="space-y-3">
          <Input
            label="Gemini API Key"
            type="password"
            placeholder="AIzaSy..."
            value={geminiKeyInput}
            onChange={(e) => setGeminiKeyInput(e.target.value)}
            helperText="Get your free API key from Google AI Studio"
            rightElement={
              <a
                href="https://aistudio.google.com/app/apikey"
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-indigo-400 hover:text-indigo-300 flex items-center gap-1 font-medium hover:underline"
              >
                <span>Get Key</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            }
          />

          <div className="flex justify-end">
            <Button
              type="submit"
              variant="primary"
              size="md"
              isLoading={isSavingKey}
              icon={<Sparkles className="w-4 h-4 text-amber-300" />}
            >
              Save & Encrypt Key
            </Button>
          </div>
        </form>
      )}
    </div>
  );
}
