"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, UtensilsCrossed } from "lucide-react";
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

export default function ServicesPage() {
  const { can } = useAuth();
  const [outlets, setOutlets] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [folios, setFolios] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [orderOpen, setOrderOpen] = useState(false);
  const [ordOutletId, setOrdOutletId] = useState("");
  const [ordFolioId, setOrdFolioId] = useState("");
  const [ordProdId, setOrdProdId] = useState("");
  const [ordQty, setOrdQty] = useState("1");

  const load = useCallback(async () => {
    const [sRes, oRes] = await Promise.all([apiFetch("/services/outlets"), apiFetch("/services/orders")]);
    setOutlets(sRes.outlets || []);
    setProducts(sRes.products || []);
    setOrders(oRes.items || []);
    try {
      const fRes = await apiFetch("/folios?status_filter=OPEN");
      setFolios(fRes.items || []);
    } catch {
      // SVCSTAFF may not have folios.view
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const toggleOutlet = async (o: any) => {
    await apiFetch(`/services/outlets/${o.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_enabled: !o.is_enabled }),
    });
    load();
  };

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/services/orders", {
        method: "POST",
        idempotencyKey: crypto.randomUUID(),
        body: JSON.stringify({
          outlet_id: ordOutletId,
          folio_id: ordFolioId || null,
          lines: [{ product_id: ordProdId, quantity: ordQty }],
          post_immediately: Boolean(ordFolioId),
        }),
      });
      setMsg({ type: "success", text: `Service order ${res.order_number} (${res.status}) · ${formatUsd(res.total_net)}` });
      setOrderOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Order failed" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={UtensilsCrossed}
        title="Services & Outlets"
        subtitle="Restaurant, spa, laundry, and minibar charge posting to open guest folios"
        action={
          can("services", "create") && (
            <Button onClick={() => setOrderOpen(true)}>
              <Plus className="h-4 w-4" /> {tr("Post Service Order")}
            </Button>
          )
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {outlets.map((o) => (
          <div key={o.id} className="flex items-center justify-between rounded-xl border border-border bg-card p-4 shadow-xs">
            <div>
              <div className="text-sm font-bold text-foreground">{o.name_en}</div>
              {o.name_km && <div className="khmer-safe text-xs text-muted">{o.name_km}</div>}
              <div className="mt-1 text-[11px] text-muted">{o.outlet_type}</div>
            </div>
            <div className="flex flex-col items-end gap-2">
              <Badge variant={o.is_enabled ? "success" : "danger"}>{o.is_enabled ? "ACTIVE" : "DISABLED"}</Badge>
              {can("services", "edit") && (
                <button type="button" onClick={() => toggleOutlet(o)} className="text-[11px] font-medium text-primary hover:underline">
                  {o.is_enabled ? tr("Disable") : tr("Enable")}
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="Active Service Menu" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr><Th>Code</Th><Th>Product</Th><Th>Tax Cat</Th><Th align="right">Price</Th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {products.map((p) => (
                <tr key={p.id}>
                  <td className="font-mono px-4 py-2.5 font-semibold">{p.code}</td>
                  <td className="px-4 py-2.5">
                    <div className="font-medium">{p.name_en}</div>
                    {p.name_km && <div className="khmer-safe text-[11px] text-muted">{p.name_km}</div>}
                  </td>
                  <td className="px-4 py-2.5">{p.tax_category}</td>
                  <td className="tabular-nums px-4 py-2.5 text-right font-bold">{formatUsd(p.price)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>

        <Section title="Recent Service Orders" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr><Th>Order No</Th><Th>Outlet</Th><Th>Date</Th><Th align="right">Net Total</Th><Th>Status</Th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {orders.length === 0 ? <TableEmpty colSpan={5} /> : orders.map((o) => (
                <tr key={o.id}>
                  <td className="font-mono px-4 py-2.5 font-bold text-primary">{o.order_number}</td>
                  <td className="px-4 py-2.5">{o.outlet_name}</td>
                  <td className="tabular-nums px-4 py-2.5">{formatDateDMY(o.business_date)}</td>
                  <td className="tabular-nums px-4 py-2.5 text-right font-semibold">{formatUsd(o.total_net)}</td>
                  <td className="px-4 py-2.5"><Badge variant={statusVariant(o.status)}>{o.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      </div>

      <Modal open={orderOpen} onClose={() => setOrderOpen(false)} title="Post Service Order to Folio">
        <form onSubmit={handleCreateOrder} className="space-y-4">
          <div>
            <FieldLabel required>Outlet</FieldLabel>
            <Select required value={ordOutletId} onChange={setOrdOutletId} options={outlets.filter((o) => o.is_enabled).map((o) => ({ value: o.id, label: o.name_en }))} />
          </div>
          <div>
            <FieldLabel>Target Open Guest Folio (Optional for Walk-in)</FieldLabel>
            <Select value={ordFolioId} onChange={setOrdFolioId} placeholder="Non-resident walk-in" options={[{ value: "", label: "Non-resident Walk-in" }, ...folios.map((f) => ({ value: f.id, label: `${f.folio_number} — ${f.guest_name}` }))]} />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <FieldLabel required>Product</FieldLabel>
              <Select required value={ordProdId} onChange={setOrdProdId} options={products.filter((p) => !ordOutletId || p.outlet_id === ordOutletId).map((p) => ({ value: p.id, label: `${p.name_en} ($${p.price})` }))} />
            </div>
            <div>
              <FieldLabel required>Qty</FieldLabel>
              <Input type="number" min={1} required value={ordQty} onChange={(e) => setOrdQty(e.target.value)} />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setOrderOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Post Order")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
