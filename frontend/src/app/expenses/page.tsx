"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, DollarSign, Paperclip, Plus, RotateCcw, XCircle } from "lucide-react";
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
import { apiFetch, formatDateDMY, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function ExpensesPage() {
  const { can } = useAuth();
  const [categories, setCategories] = useState<any[]>([]);
  const [expenses, setExpenses] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [newOpen, setNewOpen] = useState(false);
  const [catId, setCatId] = useState("");
  const [expDate, setExpDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [payee, setPayee] = useState("");
  const [desc, setDesc] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [amount, setAmount] = useState("");
  const [fileId, setFileId] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);

  const load = useCallback(async () => {
    const res = await apiFetch("/expenses");
    setCategories(res.categories || []);
    setExpenses(res.items || []);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setMsg(null);
    const fd = new FormData();
    fd.append("category", "expense_receipt");
    fd.append("file", f);
    try {
      const up = await apiFetch("/attachments", { method: "POST", body: fd });
      setFileId(up.id);
      setFileName(up.filename);
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Attachment rejected (check file signature)" });
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/expenses", {
        method: "POST",
        body: JSON.stringify({
          category_id: catId,
          expense_date: expDate,
          payee,
          description: desc,
          currency,
          amount,
          payment_method: "CASH",
          attachment_file_id: fileId,
        }),
      });
      setMsg({ type: "success", text: `Expense ${res.expense_number} submitted for approval.` });
      setNewOpen(false);
      setFileId(null);
      setFileName(null);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to register expense" });
    }
  };

  const approveExp = async (id: string) => {
    setMsg(null);
    try {
      await apiFetch(`/expenses/${id}/approve`, { method: "POST" });
      setMsg({ type: "success", text: "Expense approved and posted to journal." });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Approval failed" });
    }
  };

  const rejectExp = async (id: string) => {
    const reason = window.prompt(tr("Enter rejection reason:"));
    if (!reason) return;
    await apiFetch(`/expenses/${id}/reject`, { method: "POST", body: JSON.stringify({ reason }) });
    load();
  };

  const reverseExp = async (id: string) => {
    const reason = window.prompt(tr("Enter reversal reason:"));
    if (!reason) return;
    await apiFetch(`/expenses/${id}/reverse`, { method: "POST", body: JSON.stringify({ reason }) });
    load();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={DollarSign}
        title="Expenses"
        subtitle="Operating expense registration, document attachments, role-limit & SoD approvals"
        action={
          can("expenses", "create") && (
            <Button onClick={() => setNewOpen(true)}>
              <Plus className="h-4 w-4" /> {tr("Register Expense")}
            </Button>
          )
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <Section title="Operating Expenses Register" flush>
        <table className="w-full text-left text-xs">
          <thead>
            <tr>
              <Th>Expense No</Th>
              <Th>Date</Th>
              <Th>Category</Th>
              <Th>Payee & Description</Th>
              <Th align="right">Tendered</Th>
              <Th align="right">Base USD</Th>
              <Th>Status</Th>
              <Th align="right">Actions</Th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {expenses.length === 0 ? <TableEmpty colSpan={8} /> : expenses.map((e) => (
              <tr key={e.id}>
                <td className="font-mono px-4 py-3 font-bold text-primary">{e.expense_number}</td>
                <td className="tabular-nums px-4 py-3">{formatDateDMY(e.expense_date)}</td>
                <td className="px-4 py-3">{e.category_name}</td>
                <td className="px-4 py-3">
                  <div className="font-semibold">{e.payee}</div>
                  <div className="text-[11px] text-muted">{e.description}</div>
                </td>
                <td className="tabular-nums px-4 py-3 text-right">{e.amount} {e.currency}</td>
                <td className="tabular-nums px-4 py-3 text-right font-bold">{formatUsd(e.base_amount)}</td>
                <td className="px-4 py-3"><Badge variant={statusVariant(e.status)} dot>{e.status}</Badge></td>
                <td className="px-4 py-3 text-right">
                  <div className="flex justify-end gap-1.5">
                    {e.status === "SUBMITTED" && can("expenses", "approve") && (
                      <>
                        <Button size="sm" onClick={() => approveExp(e.id)}>
                          <CheckCircle2 className="h-3.5 w-3.5" /> {tr("Approve")}
                        </Button>
                        <Button size="sm" variant="danger" onClick={() => rejectExp(e.id)}>
                          <XCircle className="h-3.5 w-3.5" />
                        </Button>
                      </>
                    )}
                    {e.status === "APPROVED" && can("expenses", "approve") && (
                      <Button size="sm" variant="secondary" onClick={() => reverseExp(e.id)}>
                        <RotateCcw className="h-3.5 w-3.5" />
                      </Button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Section>

      <Modal open={newOpen} onClose={() => setNewOpen(false)} title="Register Operating Expense">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Category</FieldLabel>
              <Select required value={catId} onChange={setCatId} options={categories.map((c) => ({ value: c.id, label: c.name_en }))} />
            </div>
            <div><FieldLabel required>Expense Date</FieldLabel><Input type="date" required value={expDate} onChange={(e) => setExpDate(e.target.value)} /></div>
          </div>
          <div><FieldLabel required>Payee / Vendor</FieldLabel><Input required value={payee} onChange={(e) => setPayee(e.target.value)} /></div>
          <div><FieldLabel required>Description</FieldLabel><Input required value={desc} onChange={(e) => setDesc(e.target.value)} /></div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Currency</FieldLabel>
              <Select required value={currency} onChange={setCurrency} options={[{ value: "USD", label: "USD" }, { value: "KHR", label: "KHR" }]} />
            </div>
            <div><FieldLabel required>Amount</FieldLabel><Input type="number" step="0.01" min="0.01" required value={amount} onChange={(e) => setAmount(e.target.value)} /></div>
          </div>
          <div>
            <FieldLabel>Supporting Document (PDF / PNG / JPG)</FieldLabel>
            <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-border bg-card-muted px-3 py-2.5 text-xs text-muted hover:border-primary/50">
              <Paperclip className="h-4 w-4 text-primary" />
              <span>{fileName ? fileName : tr("Attach receipt or invoice...")}</span>
              <input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" onChange={handleUpload} className="hidden" />
            </label>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Submit Expense")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
