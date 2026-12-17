"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BedDouble,
  CalendarCheck,
  CreditCard,
  DollarSign,
  LayoutDashboard,
  Package,
  RefreshCw,
  Sparkles,
  Wallet,
  Wrench,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import {
  Badge,
  Button,
  PageHeader,
  Section,
  Select,
  StatCard,
  statusVariant,
  TableEmpty,
  Th,
} from "@/components/ui";
import { apiFetch, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function DashboardPage() {
  const { user, can } = useAuth();
  const [period, setPeriod] = useState("today");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch(`/dashboard?period=${period}`);
      setData(res);
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    load();
    const timer = setInterval(load, 300000);
    return () => clearInterval(timer);
  }, [load]);

  const occ = data?.occupancy;
  const fin = data?.finance;
  const hk = data?.housekeeping;
  const maxTrend = Math.max(
    1,
    ...(fin?.trend_7d || []).map((d: any) => Math.max(d.revenue || 0, d.expense || 0))
  );

  return (
    <div className="space-y-6">
      <PageHeader
        icon={LayoutDashboard}
        title={`${tr("Welcome")}, ${user?.display_name || tr("Team")}`}
        subtitle="Real-time hotel occupancy, revenue, and operational readiness"
        action={
          <div className="flex items-center gap-2">
            <div className="w-40">
              <Select
                value={period}
                onChange={setPeriod}
                options={[
                  { value: "today", label: "Today" },
                  { value: "yesterday", label: "Yesterday" },
                  { value: "this_week", label: "This Week" },
                  { value: "this_month", label: "This Month" },
                ]}
              />
            </div>
            <Button variant="secondary" onClick={load} disabled={loading}>
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              {tr("Refresh")}
            </Button>
            {can("reservations", "create") && (
              <Link href="/reservations">
                <Button>{tr("New Reservation")}</Button>
              </Link>
            )}
          </div>
        }
      />

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {occ && (
          <StatCard
            label="Current Occupancy"
            value={`${occ.occupancy_rate}%`}
            subvalue={`${occ.occupied_rooms} / ${occ.available_rooms} ${tr("sellable")} (${occ.ooo_rooms} OOO)`}
            footer={`${occ.vacant_remaining} ${tr("vacant rooms remaining tonight")}`}
            icon={BedDouble}
            accent="primary"
          />
        )}
        {occ && (
          <StatCard
            label="Arrivals / Departures Today"
            value={`${occ.arrivals_completed}/${occ.arrivals_expected + occ.arrivals_completed}`}
            subvalue={`${tr("Departures")}: ${occ.departures_completed}/${occ.departures_expected + occ.departures_completed}`}
            footer={`${occ.arrivals_expected} ${tr("expected arrivals pending")}`}
            icon={CalendarCheck}
            accent="info"
          />
        )}
        {fin && (
          <StatCard
            label="Posted Net Revenue"
            value={formatUsd(fin.total_revenue)}
            subvalue={`${tr("Room")}: ${formatUsd(fin.room_revenue)} · ${tr("Svc")}: ${formatUsd(fin.service_revenue)}`}
            footer={fin.revenue_label}
            icon={DollarSign}
            accent="success"
          />
        )}
        {fin && (
          <StatCard
            label="Payments Collected"
            value={formatUsd(fin.payments_collected_total)}
            subvalue={`${tr("In-house AR")}: ${formatUsd(fin.outstanding_inhouse)} · AR: ${formatUsd(fin.outstanding_ar)}`}
            footer="Cash basis collected (separate from revenue)"
            icon={Wallet}
            accent="warning"
          />
        )}
        {hk && !fin && (
          <StatCard
            label="Dirty Rooms"
            value={hk.room_status_counts?.DIRTY ?? 0}
            subvalue={`${tr("Clean")}: ${hk.room_status_counts?.CLEAN ?? 0} · ${tr("Inspected")}: ${hk.room_status_counts?.INSPECTED ?? 0}`}
            footer="Housekeeping readiness queue"
            icon={Sparkles}
            accent="warning"
          />
        )}
        {data?.maintenance && !fin && (
          <StatCard
            label="Open Work Orders"
            value={data.maintenance.open_work_orders}
            subvalue={`${data.maintenance.high_critical_open} ${tr("High / Critical")}`}
            footer="Maintenance queue"
            icon={Wrench}
            accent="danger"
          />
        )}
      </div>

      {/* Finance Trends & Mix */}
      {fin && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Section
            title="7-Day Posted Revenue vs Approved Expenses"
            description="Daily comparison in USD base currency"
            className="lg:col-span-2"
          >
            <div className="flex h-52 items-end gap-3 pt-4">
              {(fin.trend_7d || []).map((d: any) => {
                const revH = Math.max(4, Math.round((d.revenue / maxTrend) * 150));
                const expH = Math.max(4, Math.round((d.expense / maxTrend) * 150));
                return (
                  <div key={d.date} className="flex flex-1 flex-col items-center gap-1.5">
                    <div className="flex w-full items-end justify-center gap-1.5" style={{ height: "160px" }}>
                      <div
                        title={`Revenue: $${d.revenue.toFixed(2)}`}
                        className="w-4 rounded-t-md bg-primary transition-all"
                        style={{ height: `${revH}px` }}
                      />
                      <div
                        title={`Expense: $${d.expense.toFixed(2)}`}
                        className="w-4 rounded-t-md bg-warning transition-all"
                        style={{ height: `${expH}px` }}
                      />
                    </div>
                    <span className="tabular-nums text-[10px] text-muted">{d.date.slice(5)}</span>
                  </div>
                );
              })}
            </div>
            <div className="mt-3 flex items-center gap-4 border-t border-border pt-3 text-xs text-muted">
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-sm bg-primary" /> {tr("Posted Revenue")}
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-sm bg-warning" /> {tr("Approved Expenses")}
              </span>
            </div>
          </Section>

          <Section title="Collections by Method" description="Payments collected in selected period">
            <div className="space-y-3">
              {Object.entries(fin.payments_by_method || {}).length === 0 ? (
                <div className="khmer-safe py-8 text-center text-xs text-muted">{tr("No payments in period")}</div>
              ) : (
                Object.entries(fin.payments_by_method || {}).map(([method, amt]: [string, any]) => (
                  <div key={method} className="flex items-center justify-between rounded-lg border border-border bg-card-muted px-3 py-2">
                    <div className="flex items-center gap-2">
                      <CreditCard className="h-4 w-4 text-primary" />
                      <span className="text-xs font-semibold text-foreground">{method}</span>
                    </div>
                    <span className="tabular-nums text-sm font-bold text-foreground">{formatUsd(amt)}</span>
                  </div>
                ))
              )}
            </div>
          </Section>
        </div>
      )}

      {/* Operational Feeds */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {hk && (
          <Section
            title="Housekeeping Room Readiness"
            description="Live status dimensions across property rooms"
            actions={
              <Link href="/housekeeping" className="khmer-safe inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">
                {tr("Open Board")} <ArrowRight className="h-3 w-3" />
              </Link>
            }
          >
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {["DIRTY", "CLEANING", "CLEAN", "INSPECTED"].map((st) => (
                <div key={st} className="rounded-xl border border-border bg-card-muted p-3 text-center">
                  <Badge variant={statusVariant(st)} dot>{st}</Badge>
                  <div className="tabular-nums mt-2 text-2xl font-bold text-foreground">
                    {hk.room_status_counts?.[st] ?? 0}
                  </div>
                </div>
              ))}
            </div>
          </Section>
        )}

        {data?.reorder_queue && (
          <Section
            title="Low-Stock Reorder Queue"
            description="Items at or below reorder threshold"
            flush
            actions={
              <Link href="/inventory" className="khmer-safe inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">
                {tr("Inventory")} <ArrowRight className="h-3 w-3" />
              </Link>
            }
          >
            <table className="w-full text-left text-xs">
              <thead>
                <tr>
                  <Th>SKU</Th>
                  <Th>Item</Th>
                  <Th align="right">On Hand</Th>
                  <Th align="right">Reorder</Th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.reorder_queue.length === 0 ? (
                  <TableEmpty message="All stock levels healthy" colSpan={4} />
                ) : (
                  data.reorder_queue.map((it: any) => (
                    <tr key={it.id}>
                      <td className="tabular-nums px-4 py-2.5 font-mono font-medium">{it.sku}</td>
                      <td className="px-4 py-2.5 font-medium">{it.name_en}</td>
                      <td className="tabular-nums px-4 py-2.5 text-right text-danger font-bold">{it.qty_on_hand}</td>
                      <td className="tabular-nums px-4 py-2.5 text-right text-muted">{it.reorder_level}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </Section>
        )}
      </div>

      {/* Recent Collections */}
      {fin && (
        <Section title="Recent Payments & Deposits" description="Latest posted receipts" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Receipt</Th>
                <Th>Method</Th>
                <Th>Tendered</Th>
                <Th align="right">Base USD</Th>
                <Th>Status</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {(fin.recent_collections || []).length === 0 ? (
                <TableEmpty colSpan={5} />
              ) : (
                fin.recent_collections.map((p: any) => (
                  <tr key={p.id} className="hover:bg-card-muted/60">
                    <td className="tabular-nums px-4 py-2.5 font-mono font-semibold text-primary">{p.receipt_number}</td>
                    <td className="px-4 py-2.5 font-medium">{p.method}</td>
                    <td className="tabular-nums px-4 py-2.5">{p.tendered}</td>
                    <td className="tabular-nums px-4 py-2.5 text-right font-semibold">{formatUsd(p.base_amount)}</td>
                    <td className="px-4 py-2.5">
                      <Badge variant={statusVariant(p.status)} dot>{p.status}</Badge>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}
    </div>
  );
}
