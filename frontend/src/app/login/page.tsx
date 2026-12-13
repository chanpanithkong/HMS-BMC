"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Globe, Hotel, KeyRound, ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { AlertBanner, Button, FieldLabel, Input } from "@/components/ui";
import { tr } from "@/lib/i18n";

const DEMO_ACCOUNTS = [
  { label: "Hotel Manager (GM)", user: "gm" },
  { label: "Receptionist", user: "recept" },
  { label: "Accountant", user: "acct" },
  { label: "System Admin", user: "sysadmin" },
  { label: "Housekeeping Sup", user: "hksup" },
];

export default function LoginPage() {
  const { login, locale, setLocale } = useAuth();
  const router = useRouter();

  const [username, setUsername] = useState("gm");
  const [password, setPassword] = useState("HmsBmc@2026!Demo");
  const [totpCode, setTotpCode] = useState("");
  const [mfaNeeded, setMfaNeeded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const res = await login(username, password, mfaNeeded ? totpCode : undefined);
      if (res.mfaRequired) {
        setMfaNeeded(true);
      } else {
        router.replace("/");
      }
    } catch (err: any) {
      setError(err?.message || "Invalid credentials");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-bg p-4">
      <div className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-xl sm:p-8">
        <div className="mb-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm">
              <Hotel className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-foreground">HMS-BMC</h1>
              <p className="khmer-safe text-xs text-muted">{tr("Angkor Heritage Boutique Hotel")}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setLocale(locale === "en" ? "km" : "en")}
            className="khmer-safe rounded-lg border border-border bg-card-muted px-2.5 py-1 text-xs font-semibold text-foreground"
          >
            {locale === "en" ? "ខ្មែរ" : "EN"}
          </button>
        </div>

        {error && (
          <div className="mb-4">
            <AlertBanner variant="danger">{error}</AlertBanner>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <FieldLabel required>Username or Email</FieldLabel>
            <Input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter username or email"
              required
            />
          </div>
          <div>
            <FieldLabel required>Password</FieldLabel>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              required
            />
          </div>
          {mfaNeeded && (
            <div>
              <FieldLabel required>Authenticator Code (2FA)</FieldLabel>
              <Input
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                placeholder="6-digit TOTP code"
                required
              />
            </div>
          )}
          <Button type="submit" disabled={busy} className="w-full">
            <KeyRound className="h-4 w-4" />
            {busy ? tr("Signing in...") : tr("Sign In")}
          </Button>
        </form>

        <div className="mt-6 border-t border-border pt-4">
          <div className="khmer-safe mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted">
            <ShieldCheck className="h-3.5 w-3.5 text-primary" />
            {tr("Quick Role Demo Accounts")}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.user}
                type="button"
                onClick={() => {
                  setUsername(acc.user);
                  setPassword("HmsBmc@2026!Demo");
                }}
                className="khmer-safe rounded-lg border border-border bg-card-muted px-2.5 py-1 text-[11px] font-medium text-foreground hover:border-primary/50"
              >
                {tr(acc.label)}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-5 flex items-center justify-between border-t border-border pt-4 text-xs">
          <Link href="/portal" className="khmer-safe flex items-center gap-1.5 font-medium text-primary hover:underline">
            <Globe className="h-3.5 w-3.5" />
            {tr("Open Guest Booking Portal")}
          </Link>
          <span className="text-muted">v1.0</span>
        </div>
      </div>
    </div>
  );
}
