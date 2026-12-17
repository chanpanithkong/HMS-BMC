"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { BookOpen, CheckCircle2, Download, FileBarChart2, FileSpreadsheet, Play, Search } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import {
  AlertBanner,
  Badge,
  Button,
  Input,
  PageHeader,
  Section,
  StatCard,
  TableEmpty,
  Th,
} from "@/components/ui";
import { apiFetch, downloadFile, formatDateDMY, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";

const DOMAINS = ["All", "Occupancy", "Front Office", "Reservations", "Finance", "Operations", "CRM", "Governance"];

export default function ReportsPage() {
  const { can } = useAuth();
  const [mode, setMode] = useState<"explorer" | "journal">("explorer");
  const [catalog, setCatalog] = useState<any[]>([]);
  const [domain, setDomain] = useState("All");
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState("RPT-09");
  const [dateFrom, setDateFrom] = useState(() => {
    const d = new Date();
    d.setDate(1);
    return d.toISOString().slice(0, 10);
  });
  const [dateTo, setDateTo] = useState(() => new Date().toISOString().slice(0, 10));
  const [reportResult, setReportResult] = useState<any>(null);
  const [journalData, setJournalData] = useState<any>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [running, setRunning] = useState(false);

  const loadCatalog = useCallback(async () => {
    const [catRes, jeRes] = await Promise.all([apiFetch("/reports"), apiFetch("/journal")]);
    setCatalog(catRes.items || []);
    setJournalData(jeRes);
    if ((catRes.items || []).length > 0 && !catRes.items.some((r: any) => r.id === selectedId)) {
      setSelectedId(catRes.items[0].id);
    }
  }, [selectedId]);

  useEffect(() => {
    loadCatalog();
  }, [loadCatalog]);

  const filteredCatalog = useMemo(() => {
    return catalog.filter((r) => {
      if (domain !== "All" && r.domain !== domain) return false;
      if (query.trim()) {
        const q = query.toLowerCase();
        return r.id.toLowerCase().includes(q) || r.name.toLowerCase().includes(q);
      }
      return true;
    });
  }, [catalog, domain, query]);

  const runReport = async (id: string = selectedId) => {
    setErrMsg(null);
    setRunning(true);
    try {
      const res = await apiFetch(`/reports/${id}/run`, {
        method: "POST",
        body: JSON.stringify({ date_from: dateFrom, date_to: dateTo, format: "json" }),
      });
      setReportResult(res);
    } catch (err: any) {
      setErrMsg(err?.message || "Report execution failed");
    } finally {
      setRunning(false);
    }
  };

  const applyPreset = (preset: "today" | "month" | "last30") => {
    const now = new Date();
    const todayStr = now.toISOString().slice(0, 10);
    if (preset === "today") {
      setDateFrom(todayStr);
      setDateTo(todayStr);
    } else if (preset === "month") {
      const m1 = new Date(now.getFullYear(), now.getMonth(), 1).toISOString().slice(0, 10);
      setDateFrom(m1);
      setDateTo(todayStr);
    } else {
      const p30 = new Date(now);
      p30.setDate(now.getDate() - 30);
      setDateFrom(p30.toISOString().slice(0, 10));
      setDateTo(todayStr);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={FileBarChart2}
        title="Reports & Journal"
        subtitle="Role-restricted operational & financial reports (PDF / Excel) and Double-Entry Accounting Journal"
        action={
          <div className="flex rounded-xl border border-border bg-card p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setMode("explorer")}
              className={`khmer-safe rounded-lg px-3 py-1.5 transition ${mode === "explorer" ? "bg-primary text-primary-foreground" : "text-muted hover:text-foreground"}`}
            >
              {tr("Report Explorer")}
            </button>
            <button
              type="button"
              onClick={() => setMode("journal")}
              className={`khmer-safe rounded-lg px-3 py-1.5 transition ${mode === "journal" ? "bg-primary text-primary-foreground" : "text-muted hover:text-foreground"}`}
            >
              {tr("Double-Entry Journal")}
            </button>
          </div>
        }
      />

      {errMsg && <AlertBanner variant="danger">{errMsg}</AlertBanner>}

      {mode === "explorer" && (
        <>
          {/* Filter Bar */}
          <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-4 shadow-xs">
            <div className="flex flex-wrap items-center gap-1.5">
              {DOMAINS.map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDomain(d)}
                  className={`khmer-safe rounded-full px-3 py-1 text-xs font-semibold transition ${
                    domain === d ? "bg-primary text-primary-foreground" : "border border-border bg-card-muted text-muted hover:text-foreground"
                  }`}
                >
                  {tr(d)}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="relative w-64">
                <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-muted" />
                <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Filter RPT code or title..." className="pl-8" />
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Button size="sm" variant="secondary" onClick={() => applyPreset("today")}>{tr("Today")}</Button>
                <Button size="sm" variant="secondary" onClick={() => applyPreset("month")}>{tr("This Month")}</Button>
                <Button size="sm" variant="secondary" onClick={() => applyPreset("last30")}>{tr("Last 30 Days")}</Button>
                <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="w-36" />
                <span className="text-xs text-muted">→</span>
                <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="w-36" />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {/* Catalog List */}
            <Section title={`Report Catalogue (${filteredCatalog.length})`} flush>
              <div className="max-h-[540px] divide-y divide-border overflow-y-auto">
                {filteredCatalog.map((r) => (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => {
                      setSelectedId(r.id);
                      runReport(r.id);
                    }}
                    className={`flex w-full items-start justify-between gap-2 px-4 py-3 text-left text-xs transition ${
                      selectedId === r.id ? "bg-accent/55" : "hover:bg-card-muted"
                    }`}
                  >
                    <div>
                      <div className="font-mono font-bold text-primary">{r.id} — {r.name}</div>
                      <div className="mt-0.5 text-[11px] text-muted">{r.measure_label}</div>
                    </div>
                    <Badge variant="neutral">{r.domain}</Badge>
                  </button>
                ))}
              </div>
            </Section>

            {/* Report Output */}
            <div className="space-y-4 lg:col-span-2">
              <Section
                title={reportResult ? `${reportResult.report_id} — ${reportResult.meta.name}` : `${selectedId} Viewer`}
                description={reportResult ? `${reportResult.meta.measure_label} · Period rule: ${reportResult.meta.period_rule}` : "Select a report and click Run"}
                actions={
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" onClick={() => runReport(selectedId)} disabled={running}>
                      <Play className="h-3.5 w-3.5" /> {running ? tr("Running...") : tr("Run Report")}
                    </Button>
                    {can("reports", "export") && (
                      <>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() =>
                            downloadFile(`/reports/${selectedId}/run`, `${selectedId}_${dateFrom}.pdf`, {
                              method: "POST",
                              body: JSON.stringify({ date_from: dateFrom, date_to: dateTo, format: "pdf" }),
                            })
                          }
                        >
                          <Download className="h-3.5 w-3.5" /> {tr("Export PDF")}
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() =>
                            downloadFile(`/reports/${selectedId}/run`, `${selectedId}_${dateFrom}.xlsx`, {
                              method: "POST",
                              body: JSON.stringify({ date_from: dateFrom, date_to: dateTo, format: "xlsx" }),
                            })
                          }
                        >
                          <FileSpreadsheet className="h-3.5 w-3.5" /> {tr("Export Excel")}
                        </Button>
                      </>
                    )}
                  </div>
                }
                flush
              >
                {reportResult ? (
                  <div>
                    <div className="flex flex-wrap gap-4 border-b border-border bg-card-muted px-4 py-3 text-xs">
                      {Object.entries(reportResult.summary || {}).map(([k, v]) => (
                        <div key={k}>
                          <span className="text-muted">{k}: </span>
                          <strong className="tabular-nums text-foreground">{String(v)}</strong>
                        </div>
                      ))}
                    </div>
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr>
                          {(reportResult.columns || []).map((c: string) => (
                            <Th key={c}>{c}</Th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {(reportResult.rows || []).length === 0 ? (
                          <TableEmpty colSpan={(reportResult.columns || []).length || 4} message="No records in selected period" />
                        ) : (
                          reportResult.rows.map((row: any[], idx: number) => (
                            <tr key={idx} className="hover:bg-card-muted/50">
                              {row.map((cell, ci) => (
                                <td key={ci} className="tabular-nums px-4 py-2.5">
                                  {String(cell)}
                                </td>
                              ))}
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="khmer-safe p-8 text-center text-xs text-muted">
                    {tr("Click Run Report or select any report from the catalogue")}
                  </div>
                )}
              </Section>
            </div>
          </div>
        </>
      )}

      {mode === "journal" && journalData && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <StatCard
              label="Total Debits"
              value={formatUsd(journalData.trial_balance.total_debits)}
              icon={BookOpen}
              accent="info"
            />
            <StatCard
              label="Total Credits"
              value={formatUsd(journalData.trial_balance.total_credits)}
              icon={BookOpen}
              accent="primary"
            />
            <StatCard
              label="Trial Balance Status"
              value={journalData.trial_balance.balanced ? "BALANCED" : "UNBALANCED"}
              subvalue="Sum(Debits) == Sum(Credits)"
              icon={CheckCircle2}
              accent={journalData.trial_balance.balanced ? "success" : "danger"}
            />
          </div>

          <Section
            title="Double-Entry Accounting Journal"
            description="Every posted charge, deposit, payment, refund, and approved expense generates balanced debit/credit entries"
            actions={
              <Badge variant={journalData.trial_balance.balanced ? "success" : "danger"} dot>
                {journalData.trial_balance.balanced ? "BALANCED" : "OUT_OF_BALANCE"}
              </Badge>
            }
            flush
          >
            <table className="w-full text-left text-xs">
              <thead>
                <tr>
                  <Th>Entry No</Th>
                  <Th>Date</Th>
                  <Th>Source</Th>
                  <Th>Description & Account Lines</Th>
                  <Th align="right">Debit</Th>
                  <Th align="right">Credit</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {(journalData.items || []).map((je: any) => (
                  <tr key={je.id} className="align-top">
                    <td className="font-mono px-4 py-3 font-bold text-primary">{je.entry_number}</td>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(je.business_date)}</td>
                    <td className="px-4 py-3"><Badge variant="neutral">{je.source_type}</Badge></td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-foreground">{je.description}</div>
                      <div className="mt-1 space-y-0.5 text-[11px] text-muted">
                        {je.lines.map((l: any, idx: number) => (
                          <div key={idx} className="flex justify-between gap-4">
                            <span>{l.account_code} — {l.account_name}</span>
                            <span className="tabular-nums">
                              {Number(l.debit) > 0 ? `Dr ${formatUsd(l.debit)}` : `Cr ${formatUsd(l.credit)}`}
                            </span>
                          </div>
                        ))}
                      </div>
                    </td>
                    <td className="tabular-nums px-4 py-3 text-right font-semibold">{formatUsd(je.debit_total)}</td>
                    <td className="tabular-nums px-4 py-3 text-right font-semibold">{formatUsd(je.credit_total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
        </div>
      )}
    </div>
  );
}
