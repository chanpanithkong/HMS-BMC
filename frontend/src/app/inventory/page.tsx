"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ArrowDownToLine, ArrowUpFromLine, Package, Plus, ScanBarcode, Search } from "lucide-react";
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
import { apiFetch, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";
import { useBarcodeScanner } from "@/lib/use-barcode-scanner";

export default function InventoryPage() {
  const { can } = useAuth();
  const [tab, setTab] = useState<"items" | "pos" | "movements">("items");
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [pos, setPos] = useState<any[]>([]);
  const [movements, setMovements] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  // Issue Modal
  const [issueOpen, setIssueOpen] = useState(false);
  const [issItemId, setIssItemId] = useState("");
  const [issQty, setIssQty] = useState("1");
  const [issDept, setIssDept] = useState("HOUSEKEEPING");

  // PO Modal
  const [poOpen, setPoOpen] = useState(false);
  const [poSupId, setPoSupId] = useState("");
  const [poItemId, setPoItemId] = useState("");
  const [poQty, setPoQty] = useState("50");
  const [poCost, setPoCost] = useState("1.00");

  // Receive Modal
  const [rcvOpen, setRcvOpen] = useState(false);
  const [rcvPoId, setRcvPoId] = useState("");
  const [rcvItemId, setRcvItemId] = useState("");
  const [rcvQty, setRcvQty] = useState("50");
  const [rcvCost, setRcvCost] = useState("1.00");

  const load = useCallback(async () => {
    const res = await apiFetch(`/inventory/items${query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ""}`);
    setItems(res.items || []);
    setSuppliers(res.suppliers || []);
    setPos(res.purchase_orders || []);
    setMovements(res.movements || []);
  }, [query]);

  useEffect(() => {
    load();
  }, [load]);

  // HID keyboard-wedge barcode scanner (<50ms)
  useBarcodeScanner((barcode) => {
    const match = items.find((it) => it.barcode === barcode || it.sku === barcode);
    if (match) {
      setIssItemId(match.id);
      setIssueOpen(true);
      setMsg({ type: "success", text: `Scanned barcode ${barcode} → ${match.name_en}` });
    } else {
      setQuery(barcode);
    }
  }, true);

  const handleIssue = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/inventory/issues", {
        method: "POST",
        body: JSON.stringify({ item_id: issItemId, quantity: issQty, department: issDept, reason: "Department stock issue" }),
      });
      setMsg({
        type: "success",
        text: `Issued stock (cost ${formatUsd(res.issue_cost)}). New balance: ${res.balance_after}${res.low_stock_alert ? " · LOW STOCK ALERT TRIGGERED" : ""}`,
      });
      setIssueOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Stock issue failed" });
    }
  };

  const handleCreatePo = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/inventory/purchase-orders", {
        method: "POST",
        body: JSON.stringify({
          supplier_id: poSupId,
          lines: [{ item_id: poItemId, ordered_qty: poQty, unit_cost: poCost }],
        }),
      });
      setMsg({ type: "success", text: `Purchase Order ${res.po_number} (${res.status}) created.` });
      setPoOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "PO creation failed" });
    }
  };

  const handleReceive = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/inventory/receipts", {
        method: "POST",
        body: JSON.stringify({
          purchase_order_id: rcvPoId || null,
          lines: [{ item_id: rcvItemId, quantity: rcvQty, unit_cost: rcvCost }],
        }),
      });
      setMsg({ type: "success", text: `Goods Receipt ${res.receipt_number} posted. WAC updated.` });
      setRcvOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Goods receipt failed" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={Package}
        title="Inventory & Purchasing"
        subtitle="Weighted average cost valuation, purchase orders, goods receipts, and HID barcode scanning"
        action={
          <div className="flex flex-wrap gap-2">
            {can("inventory", "edit") && (
              <Button variant="secondary" onClick={() => setIssueOpen(true)}>
                <ArrowUpFromLine className="h-4 w-4" /> {tr("Issue Stock")}
              </Button>
            )}
            {can("inventory", "create") && (
              <>
                <Button variant="secondary" onClick={() => setRcvOpen(true)}>
                  <ArrowDownToLine className="h-4 w-4" /> {tr("Receive Goods")}
                </Button>
                <Button onClick={() => setPoOpen(true)}>
                  <Plus className="h-4 w-4" /> {tr("New PO")}
                </Button>
              </>
            )}
          </div>
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          {[
            { id: "items", label: `Stock Items (${items.length})` },
            { id: "pos", label: `Purchase Orders (${pos.length})` },
            { id: "movements", label: `Movements (${movements.length})` },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id as any)}
              className={`khmer-safe rounded-xl px-4 py-2 text-xs font-semibold ${tab === t.id ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"}`}
            >
              {tr(t.label)}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <span className="hidden items-center gap-1 rounded-full bg-accent px-2.5 py-1 text-[11px] font-medium text-primary sm:inline-flex">
            <ScanBarcode className="h-3.5 w-3.5" /> {tr("Barcode Scanner Ready")}
          </span>
          <div className="relative w-56">
            <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-muted" />
            <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search SKU / Barcode..." className="pl-8" />
          </div>
        </div>
      </div>

      {tab === "items" && (
        <Section title="Stock Levels & Weighted Average Valuation" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>SKU / Barcode</Th>
                <Th>Item Name</Th>
                <Th>Location</Th>
                <Th align="right">On Hand</Th>
                <Th align="right">Reorder</Th>
                <Th align="right">Avg Cost (WAC)</Th>
                <Th align="right">Stock Value</Th>
                <Th>Status</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {items.length === 0 ? <TableEmpty colSpan={8} /> : items.map((it) => (
                <tr key={it.id}>
                  <td className="px-4 py-3 font-mono">
                    <div className="font-bold text-primary">{it.sku}</div>
                    {it.barcode && <div className="text-[10px] text-muted">{it.barcode}</div>}
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-semibold">{it.name_en}</div>
                    {it.name_km && <div className="khmer-safe text-[11px] text-muted">{it.name_km}</div>}
                  </td>
                  <td className="px-4 py-3">{it.storage_location}</td>
                  <td className="tabular-nums px-4 py-3 text-right font-bold">{it.qty_on_hand} {it.unit_code}</td>
                  <td className="tabular-nums px-4 py-3 text-right text-muted">{it.reorder_level}</td>
                  <td className="tabular-nums px-4 py-3 text-right">{formatUsd(it.avg_unit_cost)}</td>
                  <td className="tabular-nums px-4 py-3 text-right font-semibold">{formatUsd(it.valuation)}</td>
                  <td className="px-4 py-3">
                    <Badge variant={it.low_stock ? "danger" : "success"} dot>{it.low_stock ? "LOW_STOCK" : "OK"}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "pos" && (
        <Section title="Purchase Orders" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr><Th>PO No</Th><Th>Status</Th><Th align="right">Total</Th><Th align="right">Action</Th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {pos.length === 0 ? <TableEmpty colSpan={4} /> : pos.map((p) => (
                <tr key={p.id}>
                  <td className="font-mono px-4 py-3 font-bold text-primary">{p.po_number}</td>
                  <td className="px-4 py-3"><Badge variant={statusVariant(p.status)} dot>{p.status}</Badge></td>
                  <td className="tabular-nums px-4 py-3 text-right font-semibold">{formatUsd(p.total_amount)}</td>
                  <td className="px-4 py-3 text-right">
                    {p.status === "PENDING_APPROVAL" && can("inventory", "approve") && (
                      <Button size="sm" onClick={async () => { await apiFetch(`/inventory/purchase-orders/${p.id}/approve`, { method: "POST" }); load(); }}>
                        {tr("Approve")}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "movements" && (
        <Section title="Immutable Stock Movement History" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr><Th>Item</Th><Th>Type</Th><Th align="right">Qty</Th><Th align="right">Unit Cost</Th><Th align="right">Balance After</Th><Th>Ref</Th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {movements.length === 0 ? <TableEmpty colSpan={6} /> : movements.map((m) => (
                <tr key={m.id}>
                  <td className="px-4 py-2.5 font-medium">{m.item_name}</td>
                  <td className="px-4 py-2.5"><Badge variant="info">{m.tx_type}</Badge></td>
                  <td className="tabular-nums px-4 py-2.5 text-right font-semibold">{m.quantity}</td>
                  <td className="tabular-nums px-4 py-2.5 text-right">{formatUsd(m.unit_cost)}</td>
                  <td className="tabular-nums px-4 py-2.5 text-right">{m.balance_after}</td>
                  <td className="px-4 py-2.5 text-muted">{m.source_ref || m.department || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {/* Stock Issue Modal */}
      <Modal open={issueOpen} onClose={() => setIssueOpen(false)} title="Issue Stock to Department">
        <form onSubmit={handleIssue} className="space-y-4">
          <div>
            <FieldLabel required>Item</FieldLabel>
            <Select required value={issItemId} onChange={setIssItemId} options={items.map((i) => ({ value: i.id, label: `${i.sku} — ${i.name_en} (${i.qty_on_hand} ${i.unit_code})` }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Quantity</FieldLabel><Input type="number" step="0.001" min={0.01} required value={issQty} onChange={(e) => setIssQty(e.target.value)} /></div>
            <div><FieldLabel required>Department</FieldLabel><Input required value={issDept} onChange={(e) => setIssDept(e.target.value)} /></div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setIssueOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Issue Stock")}</Button>
          </div>
        </form>
      </Modal>

      {/* New PO Modal */}
      <Modal open={poOpen} onClose={() => setPoOpen(false)} title="Create Purchase Order">
        <form onSubmit={handleCreatePo} className="space-y-4">
          <div>
            <FieldLabel required>Supplier</FieldLabel>
            <Select required value={poSupId} onChange={setPoSupId} options={suppliers.map((s) => ({ value: s.id, label: s.name }))} />
          </div>
          <div>
            <FieldLabel required>Item</FieldLabel>
            <Select required value={poItemId} onChange={setPoItemId} options={items.map((i) => ({ value: i.id, label: `${i.sku} — ${i.name_en}` }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Ordered Qty</FieldLabel><Input type="number" step="0.001" min={0.01} required value={poQty} onChange={(e) => setPoQty(e.target.value)} /></div>
            <div><FieldLabel required>Unit Cost (USD)</FieldLabel><Input type="number" step="0.0001" min={0} required value={poCost} onChange={(e) => setPoCost(e.target.value)} /></div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setPoOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Create PO")}</Button>
          </div>
        </form>
      </Modal>

      {/* Goods Receipt Modal */}
      <Modal open={rcvOpen} onClose={() => setRcvOpen(false)} title="Receive Goods">
        <form onSubmit={handleReceive} className="space-y-4">
          <div>
            <FieldLabel>Against Purchase Order (Optional)</FieldLabel>
            <Select value={rcvPoId} onChange={setRcvPoId} placeholder="Direct Receipt" options={[{ value: "", label: "Direct Receipt (No PO)" }, ...pos.map((p) => ({ value: p.id, label: `${p.po_number} (${p.status})` }))]} />
          </div>
          <div>
            <FieldLabel required>Item</FieldLabel>
            <Select required value={rcvItemId} onChange={setRcvItemId} options={items.map((i) => ({ value: i.id, label: `${i.sku} — ${i.name_en}` }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Received Qty</FieldLabel><Input type="number" step="0.001" min={0.01} required value={rcvQty} onChange={(e) => setRcvQty(e.target.value)} /></div>
            <div><FieldLabel required>Unit Cost (USD)</FieldLabel><Input type="number" step="0.0001" min={0} required value={rcvCost} onChange={(e) => setRcvCost(e.target.value)} /></div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setRcvOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Post Receipt")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
