"use client";

import React, { useMemo, useState } from "react";
import { Check, Grid, ListFilter, Shield, Sliders } from "lucide-react";
import { AlertBanner, Badge, Button, Section, Tooltip, cn } from "@/components/ui";
import { apiFetch } from "@/lib/api";
import { tr } from "@/lib/i18n";

interface ModuleMeta {
  code: string;
  domain: string;
  label: string;
  actions: string[];
}

interface RoleRecord {
  id: string;
  code: string;
  name_en: string;
  name_km?: string | null;
  description?: string | null;
  mfa_required: boolean;
  is_system: boolean;
  permissions: Array<{
    module: string;
    action: string;
    scope?: string | null;
    limit_amount?: string | null;
    limit_percent?: string | null;
  }>;
}

const FLAG_ORDER = ["view", "create", "edit", "approve", "export", "void", "manage"];

function getTierChip(actions: string[]): { code: string; label: string; cls: string } {
  if (actions.length === 0) return { code: "—", label: "No access", cls: "text-muted bg-transparent border-transparent" };
  if (actions.includes("manage")) return { code: "M", label: `Manage (${actions.join(", ")})`, cls: "bg-primary text-primary-foreground border-primary" };
  if (actions.includes("approve")) return { code: "A", label: `Approve (${actions.join(", ")})`, cls: "bg-warning-soft text-warning border-warning/30" };
  if (actions.includes("create") || actions.includes("edit") || actions.includes("void"))
    return { code: "W", label: `Write (${actions.join(", ")})`, cls: "bg-info-soft text-info border-info/25" };
  return { code: "V", label: `View (${actions.join(", ")})`, cls: "bg-success-soft text-success border-success/25" };
}

export function RbacMatrixPanel({
  roles,
  modules,
  canEdit,
  onRefresh,
}: {
  roles: RoleRecord[];
  modules: ModuleMeta[];
  canEdit: boolean;
  onRefresh: () => void;
}) {
  const [view, setView] = useState<"matrix" | "editor" | "directory">("matrix");
  const [selectedRoleId, setSelectedRoleId] = useState<string>(roles[0]?.id || "");
  const [draftPerms, setDraftPerms] = useState<Record<string, Set<string>>>({});
  const [dirty, setDirty] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const selectedRole = useMemo(
    () => roles.find((r) => r.id === selectedRoleId) || roles[0],
    [roles, selectedRoleId]
  );

  const loadDraftFromRole = (role: RoleRecord | undefined) => {
    if (!role) return;
    const map: Record<string, Set<string>> = {};
    for (const m of modules) map[m.code] = new Set();
    for (const p of role.permissions) {
      if (!map[p.module]) map[p.module] = new Set();
      map[p.module].add(p.action);
    }
    setDraftPerms(map);
    setDirty(false);
  };

  React.useEffect(() => {
    if (selectedRole && !dirty) {
      loadDraftFromRole(selectedRole);
    }
  }, [selectedRoleId, roles]); // eslint-disable-line react-hooks/exhaustive-deps

  const groupedModules = useMemo(() => {
    const groups: Record<string, ModuleMeta[]> = {};
    for (const m of modules) {
      if (!groups[m.domain]) groups[m.domain] = [];
      groups[m.domain].push(m);
    }
    return groups;
  }, [modules]);

  const toggleFlag = (modCode: string, act: string) => {
    setDraftPerms((prev) => {
      const next = { ...prev };
      const set = new Set(next[modCode] || []);
      if (set.has(act)) set.delete(act);
      else set.add(act);
      next[modCode] = set;
      return next;
    });
    setDirty(true);
  };

  const applyPreset = (mod: ModuleMeta, preset: "none" | "view" | "edit" | "full") => {
    setDraftPerms((prev) => {
      const next = { ...prev };
      if (preset === "none") next[mod.code] = new Set();
      else if (preset === "view") next[mod.code] = new Set(mod.actions.includes("view") ? ["view"] : []);
      else if (preset === "edit") next[mod.code] = new Set(mod.actions.filter((a) => ["view", "create", "edit"].includes(a)));
      else next[mod.code] = new Set(mod.actions);
      return next;
    });
    setDirty(true);
  };

  const saveRolePerms = async () => {
    if (!selectedRole) return;
    setMsg(null);
    const payload: Array<{ module: string; action: string }> = [];
    for (const [mod, set] of Object.entries(draftPerms)) {
      for (const act of set) payload.push({ module: mod, action: act });
    }
    try {
      await apiFetch(`/roles/${selectedRole.id}/permissions`, {
        method: "PUT",
        body: JSON.stringify({ permissions: payload }),
      });
      setDirty(false);
      setMsg({ type: "success", text: `Updated permissions for role ${selectedRole.code}.` });
      onRefresh();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to update role permissions" });
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex rounded-xl border border-border bg-card p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setView("matrix")}
            className={cn("khmer-safe inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5", view === "matrix" ? "bg-primary text-primary-foreground" : "text-muted hover:text-foreground")}
          >
            <Grid className="h-3.5 w-3.5" /> {tr("Cross-Role Matrix")}
          </button>
          <button
            type="button"
            onClick={() => {
              setView("editor");
              loadDraftFromRole(selectedRole);
            }}
            className={cn("khmer-safe inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5", view === "editor" ? "bg-primary text-primary-foreground" : "text-muted hover:text-foreground")}
          >
            <Sliders className="h-3.5 w-3.5" /> {tr("Role Editor")}
          </button>
          <button
            type="button"
            onClick={() => setView("directory")}
            className={cn("khmer-safe inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5", view === "directory" ? "bg-primary text-primary-foreground" : "text-muted hover:text-foreground")}
          >
            <ListFilter className="h-3.5 w-3.5" /> {tr("Role Directory")}
          </button>
        </div>

        <div className="flex items-center gap-2 text-[11px] text-muted">
          <span className="rounded border border-primary bg-primary px-1.5 py-0.5 font-bold text-primary-foreground">M</span> Manage
          <span className="rounded border border-warning/30 bg-warning-soft px-1.5 py-0.5 font-bold text-warning">A</span> Approve
          <span className="rounded border border-info/25 bg-info-soft px-1.5 py-0.5 font-bold text-info">W</span> Write
          <span className="rounded border border-success/25 bg-success-soft px-1.5 py-0.5 font-bold text-success">V</span> View
        </div>
      </div>

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      {/* View 1: Cross-Role Matrix Grid */}
      {view === "matrix" && (
        <Section title="Cross-Role Capability Matrix (14 Roles × 24 Modules)" flush>
          <table className="w-full border-collapse text-left text-[11px]">
            <thead>
              <tr className="border-b border-border bg-card-muted">
                <th className="sticky left-0 z-10 min-w-[180px] border-r border-border bg-card-muted px-3 py-2.5 font-semibold text-muted">
                  {tr("Module")}
                </th>
                {roles.map((r) => (
                  <th key={r.id} className="px-2 py-2.5 text-center font-bold text-foreground">
                    {r.code}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {Object.entries(groupedModules).map(([domain, mods]) => (
                <React.Fragment key={domain}>
                  <tr className="bg-card-muted/60">
                    <td colSpan={roles.length + 1} className="px-3 py-1.5 text-[10px] font-bold uppercase tracking-wider text-primary">
                      {domain}
                    </td>
                  </tr>
                  {mods.map((m) => (
                    <tr key={m.code} className="hover:bg-card-muted/40">
                      <td className="sticky left-0 z-10 border-r border-border bg-card px-3 py-2 font-medium text-foreground">
                        {m.label}
                      </td>
                      {roles.map((r) => {
                        const acts = r.permissions.filter((p) => p.module === m.code).map((p) => p.action);
                        const chip = getTierChip(acts);
                        return (
                          <td key={r.id} className="px-1.5 py-2 text-center">
                            <Tooltip text={chip.label}>
                              <span
                                className={cn(
                                  "inline-flex h-6 w-6 items-center justify-center rounded-md border text-[11px] font-bold",
                                  chip.cls
                                )}
                              >
                                {chip.code}
                              </span>
                            </Tooltip>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {/* View 2: Inline 2-Pane Role Editor */}
      {view === "editor" && selectedRole && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
          <Section title="Roles" flush>
            <div className="divide-y divide-border">
              {roles.map((r) => {
                const cov = Math.round((new Set(r.permissions.map((p) => p.module)).size / Math.max(1, modules.length)) * 100);
                return (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => {
                      setSelectedRoleId(r.id);
                      loadDraftFromRole(r);
                    }}
                    className={cn(
                      "w-full px-3.5 py-2.5 text-left text-xs transition",
                      r.id === selectedRole.id ? "bg-accent/55" : "hover:bg-card-muted"
                    )}
                  >
                    <div className="flex items-center justify-between font-bold">
                      <span>{r.code}</span>
                      <span className="tabular-nums text-[10px] text-muted">{cov}%</span>
                    </div>
                    <div className="truncate text-[11px] text-muted">{r.name_en}</div>
                    <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-border">
                      <div className="h-full bg-primary" style={{ width: `${cov}%` }} />
                    </div>
                  </button>
                );
              })}
            </div>
          </Section>

          <div className="lg:col-span-3">
            <Section
              title={`Editing Role: ${selectedRole.code} — ${selectedRole.name_en}`}
              description={selectedRole.description || ""}
              actions={
                canEdit && (
                  <div className="flex items-center gap-2">
                    {dirty && <Badge variant="warning">UNSAVED</Badge>}
                    <Button size="sm" disabled={!dirty} onClick={saveRolePerms}>
                      <Check className="h-3.5 w-3.5" /> {tr("Save Permissions")}
                    </Button>
                  </div>
                )
              }
              flush
            >
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-border bg-card-muted">
                    <th className="px-3 py-2 font-semibold text-muted">{tr("Module")}</th>
                    {FLAG_ORDER.map((f) => (
                      <th key={f} className="px-2 py-2 text-center text-[10px] font-semibold uppercase text-muted">{f}</th>
                    ))}
                    <th className="px-3 py-2 text-right text-[10px] font-semibold uppercase text-muted">{tr("Presets")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {modules.map((m) => {
                    const activeSet = draftPerms[m.code] || new Set();
                    return (
                      <tr key={m.code} className="hover:bg-card-muted/40">
                        <td className="px-3 py-2 font-medium">{m.label}</td>
                        {FLAG_ORDER.map((act) => {
                          const supported = m.actions.includes(act);
                          const on = activeSet.has(act);
                          return (
                            <td key={act} className="px-1.5 py-2 text-center">
                              {supported ? (
                                <button
                                  type="button"
                                  disabled={!canEdit}
                                  onClick={() => toggleFlag(m.code, act)}
                                  className={cn(
                                    "h-6 w-6 rounded-md border text-[10px] font-bold transition",
                                    on
                                      ? "border-primary bg-primary text-primary-foreground"
                                      : "border-border bg-card-muted text-muted hover:border-primary/40"
                                  )}
                                >
                                  {on ? "✓" : ""}
                                </button>
                              ) : (
                                <span className="text-border">—</span>
                              )}
                            </td>
                          );
                        })}
                        <td className="px-3 py-2 text-right">
                          {canEdit && (
                            <div className="inline-flex gap-1 text-[10px]">
                              {(["none", "view", "edit", "full"] as const).map((pr) => (
                                <button
                                  key={pr}
                                  type="button"
                                  onClick={() => applyPreset(m, pr)}
                                  className="rounded border border-border px-1.5 py-0.5 capitalize text-muted hover:border-primary/50 hover:text-foreground"
                                >
                                  {pr}
                                </button>
                              ))}
                            </div>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </Section>
          </div>
        </div>
      )}

      {/* View 3: Role Directory */}
      {view === "directory" && (
        <Section title="Role Directory & Capability Coverage" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-border bg-card-muted">
                <th className="px-4 py-2.5 font-semibold text-muted">{tr("Role")}</th>
                <th className="px-4 py-2.5 font-semibold text-muted">{tr("Description")}</th>
                <th className="px-4 py-2.5 font-semibold text-muted">{tr("MFA")}</th>
                <th className="px-4 py-2.5 font-semibold text-muted">{tr("Module Coverage")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {roles.map((r) => {
                const modCount = new Set(r.permissions.map((p) => p.module)).size;
                const pct = Math.round((modCount / Math.max(1, modules.length)) * 100);
                return (
                  <tr key={r.id}>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2 font-bold text-primary">
                        <Shield className="h-3.5 w-3.5" /> {r.code}
                      </div>
                      <div className="text-[11px] text-muted">{r.name_en}</div>
                    </td>
                    <td className="px-4 py-3 text-muted">{r.description}</td>
                    <td className="px-4 py-3">
                      <Badge variant={r.mfa_required ? "warning" : "neutral"}>{r.mfa_required ? "REQUIRED" : "OPTIONAL"}</Badge>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-28 overflow-hidden rounded-full bg-border">
                          <div className="h-full bg-primary" style={{ width: `${pct}%` }} />
                        </div>
                        <span className="tabular-nums font-semibold">{modCount}/{modules.length} ({pct}%)</span>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Section>
      )}
    </div>
  );
}
