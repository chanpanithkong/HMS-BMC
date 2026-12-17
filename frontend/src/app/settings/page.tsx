"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Building,
  Coins,
  Database,
  FileClock,
  Plus,
  Settings,
  Shield,
  Users,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { RbacMatrixPanel } from "@/components/settings/rbac-matrix-panel";
import {
  AlertBanner,
  Badge,
  Button,
  FieldLabel,
  Input,
  Modal,
  PageHeader,
  Section,
  Select,
  StatCard,
  statusVariant,
  TableEmpty,
  Th,
} from "@/components/ui";
import { apiFetch, formatDateDMY } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function SettingsPage() {
  const { can } = useAuth();
  const [tab, setTab] = useState<"profile" | "users" | "currency_tax" | "rbac" | "system" | "audit">("profile");
  const [overview, setOverview] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [roles, setRoles] = useState<any[]>([]);
  const [modules, setModules] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  // Profile form
  const [nameEn, setNameEn] = useState("");
  const [nameKm, setNameKm] = useState("");
  const [taxId, setTaxId] = useState("");
  const [phone, setPhone] = useState("");
  const [ciTime, setCiTime] = useState("14:00");
  const [coTime, setCoTime] = useState("12:00");

  // Exchange rate modal
  const [exOpen, setExOpen] = useState(false);
  const [newRate, setNewRate] = useState("4100");
  const [rateSource, setRateSource] = useState("NBC Reference");

  // User modal
  const [userOpen, setUserOpen] = useState(false);
  const [uName, setUName] = useState("");
  const [uEmail, setUEmail] = useState("");
  const [uDisp, setUDisp] = useState("");
  const [uPwd, setUPwd] = useState("HmsBmc@2026!Demo");
  const [uRoleId, setURoleId] = useState("");

  const load = useCallback(async () => {
    const [ov, hl] = await Promise.all([apiFetch("/settings/overview"), apiFetch("/system/health")]);
    setOverview(ov);
    setHealth(hl);
    setNameEn(ov.hotel?.name_en || "");
    setNameKm(ov.hotel?.name_km || "");
    setTaxId(ov.hotel?.tax_id || "");
    setPhone(ov.hotel?.phone || "");
    setCiTime(ov.hotel?.check_in_time || "14:00");
    setCoTime(ov.hotel?.check_out_time || "12:00");

    if (can("users", "view")) {
      const uRes = await apiFetch("/users");
      setUsers(uRes.items || []);
    }
    if (can("roles", "view")) {
      const [rRes, pRes] = await Promise.all([apiFetch("/roles"), apiFetch("/permissions")]);
      setRoles(rRes.items || []);
      setModules(pRes.modules || []);
    }
    if (can("audit", "view")) {
      const aRes = await apiFetch("/audit-logs?limit=60");
      setAuditLogs(aRes.items || []);
    }
  }, [can]);

  useEffect(() => {
    load();
  }, [load]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/settings/profile", {
        method: "PATCH",
        body: JSON.stringify({ name_en: nameEn, name_km: nameKm, tax_id: taxId, phone, check_in_time: ciTime, check_out_time: coTime }),
      });
      setMsg({ type: "success", text: "Hotel configuration saved and audited." });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Save failed" });
    }
  };

  const addExchangeRate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/exchange-rates", {
        method: "POST",
        body: JSON.stringify({ from_currency: "USD", to_currency: "KHR", rate: newRate, source: rateSource }),
      });
      setMsg({ type: "success", text: `Added new USD→KHR rate: ${newRate}` });
      setExOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to add exchange rate" });
    }
  };

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/users", {
        method: "POST",
        body: JSON.stringify({ username: uName, email: uEmail, display_name: uDisp, password: uPwd, role_ids: [uRoleId] }),
      });
      setMsg({ type: "success", text: `User ${uName} created.` });
      setUserOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "User creation failed" });
    }
  };

  const tabs = [
    { id: "profile", label: "Hotel Profile", icon: Building },
    { id: "users", label: "Users & Accounts", count: users.length, icon: Users, show: can("users", "view") },
    { id: "currency_tax", label: "Currencies & Tax", count: overview?.tax_definitions?.length, icon: Coins },
    { id: "rbac", label: "RBAC Matrix", count: roles.length, icon: Shield, show: can("roles", "view") },
    { id: "system", label: "System & Backup", icon: Database },
    { id: "audit", label: "Audit Trail", count: auditLogs.length, icon: FileClock, show: can("audit", "view") },
  ].filter((t) => t.show !== false);

  return (
    <div className="space-y-6">
      <PageHeader
        icon={Settings}
        title="Settings & RBAC"
        subtitle="Hotel profile, currencies, taxes, 14-role RBAC matrix, backups, and immutable audit trail"
      />

      {/* Top 4-Card KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Staff & Portal Users" value={users.length} icon={Users} accent="primary" />
        <StatCard label="RBAC Roles" value={roles.length} icon={Shield} accent="info" />
        <StatCard label="Active Rooms" value={health?.row_counts?.rooms ?? 0} icon={Building} accent="success" />
        <StatCard
          label="PG Backup Status"
          value={health?.pg_backup?.status || "OK"}
          subvalue={health?.pg_backup?.latest_backups?.[0]?.filename || "Scheduled daily 24h"}
          icon={Activity}
          accent={health?.pg_backup?.status === "OK" ? "success" : "warning"}
        />
      </div>

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      {/* Categorized Icon Tab Rail */}
      <div className="flex flex-wrap gap-2 border-b border-border pb-3">
        {tabs.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id as any)}
              className={`khmer-safe inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                tab === t.id ? "bg-primary text-primary-foreground shadow-xs" : "border border-border bg-card text-muted hover:text-foreground"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span>{tr(t.label)}</span>
              {t.count !== undefined && (
                <span className="tabular-nums rounded-full bg-black/10 px-1.5 py-0.5 text-[10px]">
                  {t.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {tab === "profile" && overview && (
        <Section title="Property Profile & Standard Times" description="Changes are audited with before/after values (AT-CFG-03)">
          <form onSubmit={saveProfile} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div><FieldLabel required>Hotel Name (English)</FieldLabel><Input required value={nameEn} onChange={(e) => setNameEn(e.target.value)} /></div>
            <div><FieldLabel>Hotel Name (Khmer)</FieldLabel><Input value={nameKm} onChange={(e) => setNameKm(e.target.value)} /></div>
            <div><FieldLabel>Tax Identification (V-02)</FieldLabel><Input value={taxId} onChange={(e) => setTaxId(e.target.value)} /></div>
            <div><FieldLabel>Phone</FieldLabel><Input value={phone} onChange={(e) => setPhone(e.target.value)} /></div>
            <div><FieldLabel>Standard Check-in Time</FieldLabel><Input value={ciTime} onChange={(e) => setCiTime(e.target.value)} /></div>
            <div><FieldLabel>Standard Check-out Time</FieldLabel><Input value={coTime} onChange={(e) => setCoTime(e.target.value)} /></div>
            <div className="sm:col-span-2 flex justify-end">
              {can("settings", "edit") && <Button type="submit">{tr("Save Profile")}</Button>}
            </div>
          </form>
        </Section>
      )}

      {tab === "users" && (
        <Section
          title="Users & Accounts"
          actions={
            can("users", "create") && (
              <Button size="sm" onClick={() => setUserOpen(true)}>
                <Plus className="h-3.5 w-3.5" /> {tr("New User")}
              </Button>
            )
          }
          flush
        >
          <table className="w-full text-left text-xs">
            <thead>
              <tr><Th>Username</Th><Th>Display Name</Th><Th>Roles</Th><Th>2FA</Th><Th>Status</Th><Th align="right">Action</Th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="font-mono px-4 py-3 font-bold text-primary">{u.username}</td>
                  <td className="px-4 py-3">{u.display_name}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1">{u.roles.map((r: any) => <Badge key={r.id} variant="info">{r.code}</Badge>)}</div>
                  </td>
                  <td className="px-4 py-3"><Badge variant={u.totp_enabled ? "success" : "neutral"}>{u.totp_enabled ? "ENABLED" : "OFF"}</Badge></td>
                  <td className="px-4 py-3"><Badge variant={statusVariant(u.status)} dot>{u.status}</Badge></td>
                  <td className="px-4 py-3 text-right">
                    {can("users", "void") && u.is_active && (
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={async () => {
                          try {
                            await apiFetch(`/users/${u.id}/deactivate`, { method: "POST" });
                            load();
                          } catch (err: any) {
                            setMsg({ type: "danger", text: err?.message || "Cannot deactivate" });
                          }
                        }}
                      >
                        {tr("Deactivate")}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "currency_tax" && overview && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Section
            title="Exchange Rates (Append-Only)"
            description="Used rates are immutable (BR-044, AT-CFG-02)"
            actions={can("settings", "edit") && <Button size="sm" onClick={() => setExOpen(true)}><Plus className="h-3.5 w-3.5" /> {tr("New Rate")}</Button>}
            flush
          >
            <table className="w-full text-left text-xs">
              <thead><tr><Th>Pair</Th><Th align="right">Rate</Th><Th>Source</Th><Th>Used</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {(overview.exchange_rates || []).map((r: any) => (
                  <tr key={r.id}>
                    <td className="px-4 py-2.5 font-bold">{r.from_currency} → {r.to_currency}</td>
                    <td className="tabular-nums px-4 py-2.5 text-right font-semibold">{r.rate}</td>
                    <td className="px-4 py-2.5">{r.source}</td>
                    <td className="px-4 py-2.5"><Badge variant={r.is_used ? "warning" : "neutral"}>{r.is_used ? "LOCKED" : "NEW"}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>

          <Section title="Tax & Service Charge Definitions" description="Calculated per line in calc_order (BR-013)" flush>
            <table className="w-full text-left text-xs">
              <thead><tr><Th>Code</Th><Th>Name</Th><Th align="right">Rate</Th><Th>Order</Th><Th>Effective</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {(overview.tax_definitions || []).map((t: any) => (
                  <tr key={t.id}>
                    <td className="font-mono px-4 py-2.5 font-bold text-primary">{t.code}</td>
                    <td className="px-4 py-2.5">{t.name_en}</td>
                    <td className="tabular-nums px-4 py-2.5 text-right">{(Number(t.rate) * 100).toFixed(2)}%</td>
                    <td className="tabular-nums px-4 py-2.5">{t.calc_order}</td>
                    <td className="tabular-nums px-4 py-2.5">{formatDateDMY(t.effective_from)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
        </div>
      )}

      {tab === "rbac" && (
        <RbacMatrixPanel roles={roles} modules={modules} canEdit={can("roles", "edit")} onRefresh={load} />
      )}

      {tab === "system" && health && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Section title="Infrastructure & Services Health">
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between rounded-lg border border-border p-3">
                <span className="font-semibold">PostgreSQL 16 Database</span>
                <Badge variant="success" dot>{health.database}</Badge>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-border p-3">
                <span className="font-semibold">MinIO S3 Object Storage</span>
                <Badge variant={health.minio === "OK" ? "success" : "warning"} dot>{health.minio}</Badge>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-border p-3">
                <span className="font-semibold">pg_backup Sidecar (14-day Retention)</span>
                <Badge variant={health.pg_backup?.status === "OK" ? "success" : "warning"} dot>{health.pg_backup?.status}</Badge>
              </div>
            </div>
          </Section>
          <Section title="Compressed Database Backups (/backups)" flush>
            <table className="w-full text-left text-xs">
              <thead><tr><Th>Archive</Th><Th align="right">Size</Th><Th>Created At</Th></tr></thead>
              <tbody className="divide-y divide-border">
                {(health.pg_backup?.latest_backups || []).length === 0 ? (
                  <TableEmpty colSpan={3} message="No .dump.gz archives visible yet" />
                ) : (
                  health.pg_backup.latest_backups.map((b: any) => (
                    <tr key={b.filename}>
                      <td className="font-mono px-4 py-2.5 font-semibold text-primary">{b.filename}</td>
                      <td className="tabular-nums px-4 py-2.5 text-right">{(b.size_bytes / 1024).toFixed(1)} KB</td>
                      <td className="tabular-nums px-4 py-2.5 text-muted">{b.modified_at.slice(0, 19)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </Section>
        </div>
      )}

      {tab === "audit" && (
        <Section title="Immutable Audit Trail (INSERT / SELECT Only)" description="Protected by PostgreSQL mutation triggers (FR-AUD-010, AT-AUD-01)" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr><Th>Timestamp</Th><Th>Actor</Th><Th>Action</Th><Th>Entity</Th><Th>Details</Th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {auditLogs.length === 0 ? <TableEmpty colSpan={5} /> : auditLogs.map((a) => (
                <tr key={a.id}>
                  <td className="tabular-nums px-4 py-2.5 text-muted">{a.occurred_at.slice(0, 19).replace("T", " ")}</td>
                  <td className="px-4 py-2.5 font-semibold">{a.actor_username || "system"}</td>
                  <td className="px-4 py-2.5"><Badge variant="info">{a.action}</Badge></td>
                  <td className="px-4 py-2.5">{a.entity_type}</td>
                  <td className="max-w-xs truncate px-4 py-2.5 font-mono text-[11px] text-muted">{JSON.stringify(a.changes || {})}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      <Modal open={exOpen} onClose={() => setExOpen(false)} title="Add Exchange Rate (USD → KHR)">
        <form onSubmit={addExchangeRate} className="space-y-4">
          <div><FieldLabel required>Rate (KHR per 1 USD)</FieldLabel><Input type="number" step="0.01" required value={newRate} onChange={(e) => setNewRate(e.target.value)} /></div>
          <div><FieldLabel required>Source</FieldLabel><Input required value={rateSource} onChange={(e) => setRateSource(e.target.value)} /></div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setExOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save Rate")}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={userOpen} onClose={() => setUserOpen(false)} title="Create User Account">
        <form onSubmit={createUser} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Username</FieldLabel><Input required value={uName} onChange={(e) => setUName(e.target.value)} /></div>
            <div><FieldLabel required>Display Name</FieldLabel><Input required value={uDisp} onChange={(e) => setUDisp(e.target.value)} /></div>
          </div>
          <div><FieldLabel required>Email</FieldLabel><Input type="email" required value={uEmail} onChange={(e) => setUEmail(e.target.value)} /></div>
          <div><FieldLabel required>Temporary Password (12+ chars)</FieldLabel><Input type="password" required value={uPwd} onChange={(e) => setUPwd(e.target.value)} /></div>
          <div>
            <FieldLabel required>Assign Role</FieldLabel>
            <Select required value={uRoleId} onChange={setURoleId} options={roles.map((r) => ({ value: r.id, label: `${r.code} — ${r.name_en}` }))} />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setUserOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Create User")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
