"use client";

import React, { useCallback, useEffect, useState } from "react";
import { KeyRound, Laptop, Lock, ShieldCheck, UserCircle } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import {
  AlertBanner,
  Badge,
  Button,
  FieldLabel,
  Input,
  PageHeader,
  Section,
  StatCard,
  TableEmpty,
  Th,
} from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function AccountPage() {
  const { user, refreshMe } = useAuth();
  const [sessions, setSessions] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [curPwd, setCurPwd] = useState("");
  const [newPwd, setNewPwd] = useState("");
  const [totpSetup, setTotpSetup] = useState<{ secret: string; provisioning_uri: string } | null>(null);
  const [totpCode, setTotpCode] = useState("");

  const load = useCallback(async () => {
    const [sRes, hRes] = await Promise.all([apiFetch("/auth/sessions"), apiFetch("/auth/login-history")]);
    setSessions(sRes.items || []);
    setHistory(hRes.items || []);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/auth/password/change", {
        method: "POST",
        body: JSON.stringify({ current_password: curPwd, new_password: newPwd }),
      });
      setCurPwd("");
      setNewPwd("");
      setMsg({ type: "success", text: "Password updated and other active sessions revoked." });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Password change failed" });
    }
  };

  const start2faSetup = async () => {
    const res = await apiFetch("/auth/2fa/setup", { method: "POST" });
    setTotpSetup(res);
  };

  const enable2fa = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/auth/2fa/enable", { method: "POST", body: JSON.stringify({ code: totpCode }) });
      setTotpSetup(null);
      setTotpCode("");
      await refreshMe();
      setMsg({ type: "success", text: "TOTP 2FA enabled on your account." });
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Invalid 2FA code" });
    }
  };

  const disable2fa = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/auth/2fa/disable", { method: "POST", body: JSON.stringify({ code: totpCode }) });
      setTotpCode("");
      await refreshMe();
      setMsg({ type: "success", text: "TOTP 2FA disabled." });
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Invalid 2FA code" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={UserCircle}
        title="My Account"
        subtitle="Identity profile, password policy, TOTP 2FA, active sessions, and login audit"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard label="Username" value={user?.username || "—"} subvalue={user?.email} icon={UserCircle} accent="primary" />
        <StatCard label="2FA Authenticator" value={user?.totp_enabled ? "ENABLED" : "OFF"} icon={ShieldCheck} accent={user?.totp_enabled ? "success" : "warning"} />
        <StatCard label="Active Sessions" value={sessions.filter((s) => !s.revoked_at).length} icon={Laptop} accent="info" />
      </div>

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="Change Password" description="Minimum 12 characters with mixed case and digits (BR-039)">
          <form onSubmit={handlePasswordChange} className="space-y-4">
            <div><FieldLabel required>Current Password</FieldLabel><Input type="password" required value={curPwd} onChange={(e) => setCurPwd(e.target.value)} /></div>
            <div><FieldLabel required>New Password</FieldLabel><Input type="password" minLength={12} required value={newPwd} onChange={(e) => setNewPwd(e.target.value)} /></div>
            <Button type="submit"><Lock className="h-4 w-4" /> {tr("Update Password")}</Button>
          </form>
        </Section>

        <Section title="Two-Factor Authentication (TOTP 2FA)" description="Protect financial & admin operations with an authenticator app">
          {!user?.totp_enabled ? (
            !totpSetup ? (
              <Button onClick={start2faSetup}><KeyRound className="h-4 w-4" /> {tr("Setup Authenticator 2FA")}</Button>
            ) : (
              <form onSubmit={enable2fa} className="space-y-3 text-xs">
                <div className="rounded-lg border border-border bg-card-muted p-3">
                  <div className="text-muted">{tr("Add this secret to Google Authenticator / 1Password:")}</div>
                  <div className="mt-1 font-mono text-sm font-bold text-primary">{totpSetup.secret}</div>
                </div>
                <div><FieldLabel required>6-Digit Verification Code</FieldLabel><Input required value={totpCode} onChange={(e) => setTotpCode(e.target.value)} placeholder="123456" /></div>
                <Button type="submit">{tr("Verify & Enable 2FA")}</Button>
              </form>
            )
          ) : (
            <form onSubmit={disable2fa} className="space-y-3 text-xs">
              <Badge variant="success" dot>TOTP 2FA ACTIVE</Badge>
              <div><FieldLabel required>Enter Code to Disable 2FA</FieldLabel><Input required value={totpCode} onChange={(e) => setTotpCode(e.target.value)} placeholder="123456" /></div>
              <Button type="submit" variant="danger">{tr("Disable 2FA")}</Button>
            </form>
          )}
        </Section>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="Active & Recent Sessions" flush>
          <table className="w-full text-left text-xs">
            <thead><tr><Th>IP Address</Th><Th>Created</Th><Th>Status</Th><Th align="right">Action</Th></tr></thead>
            <tbody className="divide-y divide-border">
              {sessions.length === 0 ? <TableEmpty colSpan={4} /> : sessions.map((s) => (
                <tr key={s.id}>
                  <td className="tabular-nums px-4 py-2.5">{s.ip_address || "—"} {s.is_current && <Badge variant="primary">CURRENT</Badge>}</td>
                  <td className="tabular-nums px-4 py-2.5">{s.created_at.slice(0, 16).replace("T", " ")}</td>
                  <td className="px-4 py-2.5"><Badge variant={s.revoked_at ? "danger" : "success"}>{s.revoked_at ? "REVOKED" : "ACTIVE"}</Badge></td>
                  <td className="px-4 py-2.5 text-right">
                    {!s.revoked_at && !s.is_current && (
                      <Button size="sm" variant="danger" onClick={async () => { await apiFetch(`/auth/sessions/${s.id}/revoke`, { method: "POST" }); load(); }}>
                        {tr("Revoke")}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>

        <Section title="Login History Audit" flush>
          <table className="w-full text-left text-xs">
            <thead><tr><Th>Occurred</Th><Th>Event</Th><Th>IP Address</Th></tr></thead>
            <tbody className="divide-y divide-border">
              {history.length === 0 ? <TableEmpty colSpan={3} /> : history.map((h) => (
                <tr key={h.id}>
                  <td className="tabular-nums px-4 py-2.5">{h.occurred_at.slice(0, 19).replace("T", " ")}</td>
                  <td className="px-4 py-2.5"><Badge variant={h.action === "LOGIN_SUCCESS" ? "success" : "warning"}>{h.action}</Badge></td>
                  <td className="tabular-nums px-4 py-2.5">{h.ip_address || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      </div>
    </div>
  );
}
