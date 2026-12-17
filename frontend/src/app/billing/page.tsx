"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  CreditCard,
  DollarSign,
  FileText,
  Moon,
  Plus,
  Receipt,
  RotateCcw,
  Wallet,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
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
  statusVariant,
  TableEmpty,
  Th,
} from "@/components/ui";
import { apiFetch, downloadFile, formatDateDMY, formatKhr, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function BillingPage() {
  const { locale, can } = useAuth();
  const [tab, setTab] = useState<"folios" | "invoices" | "refunds" | "shifts" | "night_audit">("folios");
  const [folios, setFolios] = useState<any[]>([]);
  const [selectedFolio, setSelectedFolio] = useState<any>(null);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [refunds, setRefunds] = useState<any[]>([]);
  const [shifts, setShifts] = useState<any[]>([]);
  const [nightAudit, setNightAudit] = useState<any>(null);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  // Charge modal
  const [chgOpen, setChgOpen] = useState(false);
  const [chgCode, setChgCode] = useState("MINIBAR");
  const [chgCat, setChgCat] = useState("MINIBAR");
  const [chgDesc, setChgDesc] = useState("");
  const [chgQty, setChgQty] = useState("1");
  const [chgPrice, setChgPrice] = useState("5.00");

  // Payment modal
  const [payOpen, setPayOpen] = useState(false);
  const [payMethod, setPayMethod] = useState("CASH");
  const [payCurrency, setPayCurrency] = useState("USD");
  const [payAmount, setPayAmount] = useState("");
  const [payRef, setPayRef] = useState("");
  const [payLast4, setPayLast4] = useState("");

  // Refund modal
  const [refOpen, setRefOpen] = useState(false);
  const [refAmount, setRefAmount] = useState("");
  const [refReason, setRefReason] = useState("");

  // Close Shift modal
  const [closeShiftTarget, setCloseShiftTarget] = useState<any>(null);
  const [cntUsd, setCntUsd] = useState("0.00");
  const [cntKhr, setCntKhr] = useState("0");

  const load = useCallback(async () => {
    const [fRes, iRes, rRes, sRes, naRes] = await Promise.all([
      apiFetch("/folios"),
      apiFetch("/invoices"),
      apiFetch("/refunds"),
      apiFetch("/cashier-shifts"),
      apiFetch("/night-audit/status"),
    ]);
    setFolios(fRes.items || []);
    setInvoices(iRes.items || []);
    setRefunds(rRes.items || []);
    setShifts(sRes.items || []);
    setNightAudit(naRes);
    if (selectedFolio) {
      const updated = (fRes.items || []).find((x: any) => x.id === selectedFolio.id);
      if (updated) setSelectedFolio(updated);
    } else if ((fRes.items || []).length > 0) {
      setSelectedFolio(fRes.items[0]);
    }
  }, [selectedFolio?.id]);

  useEffect(() => {
    load();
  }, [load]);

  const handlePostCharge = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFolio) return;
    setMsg(null);
    try {
      await apiFetch(`/folios/${selectedFolio.id}/charges`, {
        method: "POST",
        body: JSON.stringify({
          charge_code: chgCode,
          category: chgCat,
          description: chgDesc,
          quantity: chgQty,
          unit_price: chgPrice,
        }),
      });
      setMsg({ type: "success", text: "Charge posted with taxes and journal entry." });
      setChgOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to post charge" });
    }
  };

  const handleVoidCharge = async (chargeId: string) => {
    const reason = window.prompt(tr("Enter mandatory void reason:"));
    if (!reason || !selectedFolio) return;
    setMsg(null);
    try {
      await apiFetch(`/folios/${selectedFolio.id}/charges/${chargeId}/void`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      setMsg({ type: "success", text: "Charge voided (retained visibly in ledger)." });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Cannot void charge" });
    }
  };

  const handleTakePayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFolio) return;
    setMsg(null);
    try {
      const res = await apiFetch("/payments", {
        method: "POST",
        idempotencyKey: crypto.randomUUID(),
        body: JSON.stringify({
          folio_id: selectedFolio.id,
          method: payMethod,
          tendered_currency: payCurrency,
          tendered_amount: payAmount,
          reference: payRef || null,
          card_last4: payLast4 || null,
        }),
      });
      setMsg({
        type: "success",
        text: `Receipt ${res.receipt_number} posted (${res.tendered_amount} ${res.tendered_currency} = ${formatUsd(res.base_amount)})`,
      });
      setPayOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Payment failed" });
    }
  };

  const handleIssueInvoice = async () => {
    if (!selectedFolio) return;
    setMsg(null);
    try {
      const inv = await apiFetch("/invoices", {
        method: "POST",
        idempotencyKey: crypto.randomUUID(),
        body: JSON.stringify({ folio_id: selectedFolio.id, invoice_type: "INVOICE" }),
      });
      setMsg({ type: "success", text: `Invoice ${inv.invoice_number} issued (${formatUsd(inv.grand_total)})` });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Could not issue invoice" });
    }
  };

  const handleRequestRefund = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFolio) return;
    setMsg(null);
    try {
      const r = await apiFetch("/refunds", {
        method: "POST",
        body: JSON.stringify({
          folio_id: selectedFolio.id,
          method: "CASH",
          currency: "USD",
          amount: refAmount,
          reason: refReason,
        }),
      });
      setMsg({ type: "success", text: `Refund ${r.refund_number} submitted for SoD approval.` });
      setRefOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Refund request failed" });
    }
  };

  const handleApproveRefund = async (id: string) => {
    setMsg(null);
    try {
      await apiFetch(`/refunds/${id}/approve`, { method: "POST" });
      setMsg({ type: "success", text: "Refund approved and completed." });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Refund approval failed" });
    }
  };

  const handleOpenShift = async () => {
    setMsg(null);
    try {
      await apiFetch("/cashier-shifts", { method: "POST", body: JSON.stringify({ opening_float: { USD: "200.00", KHR: "400000" } }) });
      setMsg({ type: "success", text: "Cashier shift opened with $200.00 + 400,000 KHR float." });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Could not open shift" });
    }
  };

  const handleCloseShift = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch(`/cashier-shifts/${closeShiftTarget.id}/close`, {
        method: "POST",
        body: JSON.stringify({ counted_cash: { USD: cntUsd, KHR: cntKhr } }),
      });
      setMsg({ type: "success", text: `Shift closed (${res.status}). Expected USD ${res.expected_cash.USD}, KHR ${res.expected_cash.KHR}` });
      setCloseShiftTarget(null);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Shift close failed" });
    }
  };

  const handleRunNightAudit = async () => {
    setMsg(null);
    try {
      const res = await apiFetch("/night-audit/run", {
        method: "POST",
        body: JSON.stringify({ advance_date: true }),
      });
      setMsg({
        type: "success",
        text: res.already_run
          ? `Night audit already completed for ${res.business_date}`
          : `Night audit completed: ${res.rooms_posted} rooms posted, ${res.no_shows_processed} no-shows. New Biz Date: ${formatDateDMY(res.new_business_date)}`,
      });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Night audit failed" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={CreditCard}
        title="Billing & Folios"
        subtitle="Multi-currency USD/KHR folios, A4 invoices, 80mm receipts, SoD refunds, cashier shifts, and night audit"
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex flex-wrap gap-2">
        {[
          { id: "folios", label: `Folios (${folios.length})`, icon: DollarSign },
          { id: "invoices", label: `Invoices & Credit Notes (${invoices.length})`, icon: FileText },
          { id: "refunds", label: `Refunds (${refunds.length})`, icon: RotateCcw },
          { id: "shifts", label: `Cashier Shifts (${shifts.length})`, icon: Wallet },
          { id: "night_audit", label: "Night Audit", icon: Moon },
        ].map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id as any)}
              className={`khmer-safe inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                tab === t.id ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted hover:text-foreground"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {tr(t.label)}
            </button>
          );
        })}
      </div>

      {tab === "folios" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Section title="Active & Closed Folios" flush>
            <div className="divide-y divide-border">
              {folios.map((f) => (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setSelectedFolio(f)}
                  className={`flex w-full items-center justify-between px-4 py-3 text-left text-xs transition ${
                    selectedFolio?.id === f.id ? "bg-accent/50" : "hover:bg-card-muted"
                  }`}
                >
                  <div>
                    <div className="font-mono font-bold text-primary">{f.folio_number}</div>
                    <div className="text-muted">{f.guest_name} · {f.folio_type}</div>
                  </div>
                  <div className="text-right">
                    <div className="tabular-nums font-bold">{formatUsd(f.balance)}</div>
                    <Badge variant={statusVariant(f.status)}>{f.status}</Badge>
                  </div>
                </button>
              ))}
            </div>
          </Section>

          <div className="space-y-4 lg:col-span-2">
            {selectedFolio && (
              <>
                <Section
                  title={`Folio ${selectedFolio.folio_number} — ${selectedFolio.guest_name}`}
                  description={`Net: ${formatUsd(selectedFolio.net_charges)} · Taxes: ${formatUsd(selectedFolio.taxes)} · Paid: ${formatUsd(selectedFolio.payments_allocated)} · Balance: ${formatUsd(selectedFolio.balance)}`}
                  actions={
                    <div className="flex flex-wrap gap-1.5">
                      {can("folios", "create") && (
                        <Button size="sm" variant="secondary" onClick={() => setChgOpen(true)}>
                          <Plus className="h-3.5 w-3.5" />
                          {tr("Post Charge")}
                        </Button>
                      )}
                      {can("payments", "create") && (
                        <Button size="sm" onClick={() => { setPayAmount(selectedFolio.balance); setPayOpen(true); }}>
                          <Wallet className="h-3.5 w-3.5" />
                          {tr("Take Payment")}
                        </Button>
                      )}
                      {can("invoices", "create") && (
                        <Button size="sm" variant="secondary" onClick={handleIssueInvoice}>
                          <FileText className="h-3.5 w-3.5" />
                          {tr("Issue Invoice")}
                        </Button>
                      )}
                      {can("refunds", "create") && (
                        <Button size="sm" variant="danger" onClick={() => setRefOpen(true)}>
                          {tr("Refund")}
                        </Button>
                      )}
                    </div>
                  }
                  flush
                >
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr>
                        <Th>Date</Th>
                        <Th>Description</Th>
                        <Th align="right">Net</Th>
                        <Th align="right">Tax</Th>
                        <Th align="right">Total</Th>
                        <Th>Status</Th>
                        <Th align="right">Action</Th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {selectedFolio.charges.length === 0 ? (
                        <TableEmpty colSpan={7} message="No charges posted yet" />
                      ) : (
                        selectedFolio.charges.map((c: any) => (
                          <tr key={c.id} className={c.status === "VOIDED" ? "opacity-50 line-through" : ""}>
                            <td className="tabular-nums px-4 py-2.5">{formatDateDMY(c.business_date)}</td>
                            <td className="px-4 py-2.5 font-medium">{c.description}</td>
                            <td className="tabular-nums px-4 py-2.5 text-right">{formatUsd(c.net_amount)}</td>
                            <td className="tabular-nums px-4 py-2.5 text-right">{formatUsd(c.tax_amount)}</td>
                            <td className="tabular-nums px-4 py-2.5 text-right font-semibold">{formatUsd(c.gross_amount)}</td>
                            <td className="px-4 py-2.5"><Badge variant={statusVariant(c.status)}>{c.status}</Badge></td>
                            <td className="px-4 py-2.5 text-right">
                              {c.status === "POSTED" && !c.invoice_id && can("folios", "void") && (
                                <button
                                  type="button"
                                  onClick={() => handleVoidCharge(c.id)}
                                  className="text-[11px] font-semibold text-danger hover:underline"
                                >
                                  {tr("Void")}
                                </button>
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </Section>

                <Section title="Allocated Payments & Receipts" flush>
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr>
                        <Th>Receipt</Th>
                        <Th>Method</Th>
                        <Th>Tendered</Th>
                        <Th align="right">Base USD</Th>
                        <Th>Status</Th>
                        <Th align="right">Print</Th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {selectedFolio.payments.length === 0 ? (
                        <TableEmpty colSpan={6} message="No payments allocated" />
                      ) : (
                        selectedFolio.payments.map((p: any) => (
                          <tr key={p.id}>
                            <td className="font-mono px-4 py-2.5 font-bold text-primary">{p.receipt_number}</td>
                            <td className="px-4 py-2.5">{p.method}</td>
                            <td className="tabular-nums px-4 py-2.5">{p.tendered_amount} {p.tendered_currency}</td>
                            <td className="tabular-nums px-4 py-2.5 text-right font-semibold">{formatUsd(p.base_amount)}</td>
                            <td className="px-4 py-2.5"><Badge variant={statusVariant(p.status)}>{p.status}</Badge></td>
                            <td className="px-4 py-2.5 text-right">
                              <Button
                                size="sm"
                                variant="secondary"
                                onClick={() => downloadFile(`/payments/${p.id}/receipt.pdf?lang=${locale}&thermal=true`, `${p.receipt_number}-80mm.pdf`)}
                              >
                                <Receipt className="h-3.5 w-3.5" /> 80mm
                              </Button>
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </Section>
              </>
            )}
          </div>
        </div>
      )}

      {tab === "invoices" && (
        <Section title="Invoices & Credit Notes" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Number</Th>
                <Th>Type</Th>
                <Th>Date</Th>
                <Th>Bill To</Th>
                <Th align="right">Net</Th>
                <Th align="right">Tax</Th>
                <Th align="right">Grand Total</Th>
                <Th align="right">A4 PDF</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {invoices.length === 0 ? (
                <TableEmpty colSpan={8} />
              ) : (
                invoices.map((inv) => (
                  <tr key={inv.id}>
                    <td className="font-mono px-4 py-3 font-bold text-primary">{inv.invoice_number}</td>
                    <td className="px-4 py-3"><Badge variant={inv.invoice_type === "CREDIT_NOTE" ? "warning" : "info"}>{inv.invoice_type}</Badge></td>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(inv.business_date)}</td>
                    <td className="px-4 py-3">{inv.bill_to?.name || "Guest"}</td>
                    <td className="tabular-nums px-4 py-3 text-right">{formatUsd(inv.net_total)}</td>
                    <td className="tabular-nums px-4 py-3 text-right">{formatUsd(inv.tax_total)}</td>
                    <td className="tabular-nums px-4 py-3 text-right font-bold">{formatUsd(inv.grand_total)}</td>
                    <td className="px-4 py-3 text-right">
                      <Button size="sm" variant="secondary" onClick={() => downloadFile(`/invoices/${inv.id}.pdf?lang=${locale}`, `${inv.invoice_number}.pdf`)}>
                        <FileText className="h-3.5 w-3.5" /> PDF
                      </Button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "refunds" && (
        <Section title="Refund Approvals (Separation of Duties)" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Refund No</Th>
                <Th>Method</Th>
                <Th align="right">Amount</Th>
                <Th>Reason</Th>
                <Th>Status</Th>
                <Th align="right">Action</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {refunds.length === 0 ? (
                <TableEmpty colSpan={6} />
              ) : (
                refunds.map((r) => (
                  <tr key={r.id}>
                    <td className="font-mono px-4 py-3 font-bold">{r.refund_number}</td>
                    <td className="px-4 py-3">{r.method}</td>
                    <td className="tabular-nums px-4 py-3 text-right font-bold">{formatUsd(r.amount)}</td>
                    <td className="px-4 py-3">{r.reason}</td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(r.status)} dot>{r.status}</Badge></td>
                    <td className="px-4 py-3 text-right">
                      {r.status === "PENDING" && can("refunds", "approve") && (
                        <Button size="sm" onClick={() => handleApproveRefund(r.id)}>
                          <CheckCircle2 className="h-3.5 w-3.5" /> {tr("Approve")}
                        </Button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "shifts" && (
        <Section
          title="Cashier Shifts (Multi-Currency Accountability)"
          actions={
            can("shifts", "create") && (
              <Button size="sm" onClick={handleOpenShift}>
                <Plus className="h-3.5 w-3.5" /> {tr("Open Shift")}
              </Button>
            )
          }
          flush
        >
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Date</Th>
                <Th>Cashier</Th>
                <Th>Opening Float</Th>
                <Th>Expected Cash</Th>
                <Th>Counted Cash</Th>
                <Th>Status</Th>
                <Th align="right">Action</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {shifts.map((s) => (
                <tr key={s.id}>
                  <td className="tabular-nums px-4 py-3">{formatDateDMY(s.business_date)}</td>
                  <td className="px-4 py-3 font-semibold">{s.cashier_name}</td>
                  <td className="tabular-nums px-4 py-3">{JSON.stringify(s.opening_float)}</td>
                  <td className="tabular-nums px-4 py-3">{s.expected_cash ? JSON.stringify(s.expected_cash) : "—"}</td>
                  <td className="tabular-nums px-4 py-3">{s.counted_cash ? JSON.stringify(s.counted_cash) : "—"}</td>
                  <td className="px-4 py-3"><Badge variant={statusVariant(s.status)} dot>{s.status}</Badge></td>
                  <td className="px-4 py-3 text-right">
                    {s.status === "OPEN" && (
                      <Button size="sm" variant="secondary" onClick={() => setCloseShiftTarget(s)}>
                        {tr("Close Shift")}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "night_audit" && nightAudit && (
        <Section
          title="End-of-Day Night Audit"
          description={`Current Hotel Business Date: ${formatDateDMY(nightAudit.current_business_date)}`}
          actions={
            can("shifts", "approve") && (
              <Button onClick={handleRunNightAudit}>
                <Moon className="h-4 w-4" /> {tr("Run Night Audit")}
              </Button>
            )
          }
          flush
        >
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Business Date</Th>
                <Th align="right">Rooms Posted</Th>
                <Th align="right">No-Shows</Th>
                <Th align="right">Open Shifts</Th>
                <Th>Status</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {(nightAudit.history || []).length === 0 ? (
                <TableEmpty colSpan={5} message="No night audits completed yet" />
              ) : (
                nightAudit.history.map((h: any) => (
                  <tr key={h.id}>
                    <td className="tabular-nums px-4 py-3 font-semibold">{formatDateDMY(h.business_date)}</td>
                    <td className="tabular-nums px-4 py-3 text-right">{h.rooms_posted}</td>
                    <td className="tabular-nums px-4 py-3 text-right">{h.no_shows_processed}</td>
                    <td className="tabular-nums px-4 py-3 text-right">{h.open_shifts_flagged}</td>
                    <td className="px-4 py-3"><Badge variant="success">{h.status}</Badge></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {/* Post Charge Modal */}
      <Modal open={chgOpen} onClose={() => setChgOpen(false)} title="Post Folio Charge">
        <form onSubmit={handlePostCharge} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Charge Code</FieldLabel><Input required value={chgCode} onChange={(e) => setChgCode(e.target.value)} /></div>
            <div>
              <FieldLabel required>Category</FieldLabel>
              <Select
                required
                value={chgCat}
                onChange={setChgCat}
                options={[
                  { value: "MINIBAR", label: "MINIBAR" },
                  { value: "LAUNDRY", label: "LAUNDRY" },
                  { value: "F&B", label: "F&B" },
                  { value: "SPA", label: "SPA" },
                  { value: "FEE", label: "FEE" },
                ]}
              />
            </div>
          </div>
          <div><FieldLabel required>Description</FieldLabel><Input required value={chgDesc} onChange={(e) => setChgDesc(e.target.value)} placeholder="e.g. Minibar Beer x2" /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Quantity</FieldLabel><Input type="number" step="0.001" min={0.01} required value={chgQty} onChange={(e) => setChgQty(e.target.value)} /></div>
            <div><FieldLabel required>Unit Price (USD)</FieldLabel><Input type="number" step="0.01" min={0} required value={chgPrice} onChange={(e) => setChgPrice(e.target.value)} /></div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setChgOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Post Charge")}</Button>
          </div>
        </form>
      </Modal>

      {/* Take Payment Modal */}
      <Modal open={payOpen} onClose={() => setPayOpen(false)} title="Take Payment" subtitle="Supports USD and KHR (with 100-riel cash rounding)">
        <form onSubmit={handleTakePayment} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Method</FieldLabel>
              <Select
                required
                value={payMethod}
                onChange={setPayMethod}
                options={[
                  { value: "CASH", label: "Cash" },
                  { value: "BANK_TRANSFER", label: "Bank Transfer" },
                  { value: "KHQR", label: "KHQR / Wallet" },
                  { value: "CARD_TERMINAL", label: "Card Terminal" },
                ]}
              />
            </div>
            <div>
              <FieldLabel required>Tendered Currency</FieldLabel>
              <Select
                required
                value={payCurrency}
                onChange={setPayCurrency}
                options={[
                  { value: "USD", label: "USD ($)" },
                  { value: "KHR", label: "KHR (៛)" },
                ]}
              />
            </div>
          </div>
          <div>
            <FieldLabel required>Tendered Amount</FieldLabel>
            <Input type="number" step={payCurrency === "KHR" ? "1" : "0.01"} required value={payAmount} onChange={(e) => setPayAmount(e.target.value)} />
            {payCurrency === "KHR" && payAmount && (
              <div className="tabular-nums mt-1 text-xs text-muted">
                ≈ {formatUsd(Number(payAmount) / 4100)} @ 4,100 KHR/USD
              </div>
            )}
          </div>
          {payMethod !== "CASH" && (
            <div className="grid grid-cols-2 gap-3">
              <div><FieldLabel required>Reference / Approval</FieldLabel><Input required value={payRef} onChange={(e) => setPayRef(e.target.value)} placeholder="ABA-12345" /></div>
              {payMethod === "CARD_TERMINAL" && (
                <div><FieldLabel>Card Last 4 (No PAN/CVV)</FieldLabel><Input maxLength={4} value={payLast4} onChange={(e) => setPayLast4(e.target.value)} placeholder="4242" /></div>
              )}
            </div>
          )}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setPayOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Record Payment")}</Button>
          </div>
        </form>
      </Modal>

      {/* Refund Modal */}
      <Modal open={refOpen} onClose={() => setRefOpen(false)} title="Request Refund" subtitle="Requires approval by a different authorised user">
        <form onSubmit={handleRequestRefund} className="space-y-4">
          <div><FieldLabel required>Amount (USD)</FieldLabel><Input type="number" step="0.01" min="0.01" required value={refAmount} onChange={(e) => setRefAmount(e.target.value)} /></div>
          <div><FieldLabel required>Reason</FieldLabel><Input required value={refReason} onChange={(e) => setRefReason(e.target.value)} placeholder="Overpayment / cancellation refund" /></div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setRefOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit" variant="danger">{tr("Submit Request")}</Button>
          </div>
        </form>
      </Modal>

      {/* Close Shift Modal */}
      <Modal open={Boolean(closeShiftTarget)} onClose={() => setCloseShiftTarget(null)} title="Close Cashier Shift (Blind Count)">
        <form onSubmit={handleCloseShift} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Counted USD</FieldLabel><Input type="number" step="0.01" required value={cntUsd} onChange={(e) => setCntUsd(e.target.value)} /></div>
            <div><FieldLabel required>Counted KHR</FieldLabel><Input type="number" step="100" required value={cntKhr} onChange={(e) => setCntKhr(e.target.value)} /></div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCloseShiftTarget(null)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Close Shift")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
