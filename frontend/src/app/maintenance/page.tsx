"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Plus, Wrench } from "lucide-react";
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

export default function MaintenancePage() {
  const { can } = useAuth();
  const [tab, setTab] = useState<"orders" | "equipment">("orders");
  const [orders, setOrders] = useState<any[]>([]);
  const [equipment, setEquipment] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [rooms, setRooms] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [newOpen, setNewOpen] = useState(false);
  const [woRoomId, setWoRoomId] = useState("");
  const [woLoc, setWoLoc] = useState("");
  const [woPriority, setWoPriority] = useState("HIGH");
  const [woTitle, setWoTitle] = useState("");
  const [woDesc, setWoDesc] = useState("");

  const load = useCallback(async () => {
    const [wRes, eqRes, rmRes] = await Promise.all([
      apiFetch("/maintenance/work-orders"),
      apiFetch("/maintenance/equipment"),
      apiFetch("/rooms"),
    ]);
    setOrders(wRes.items || []);
    setEquipment(eqRes.items || []);
    setSchedules(eqRes.schedules || []);
    setRooms(rmRes.items || []);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreateWo = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const rm = rooms.find((r) => r.id === woRoomId);
      await apiFetch("/maintenance/work-orders", {
        method: "POST",
        body: JSON.stringify({
          room_id: woRoomId || null,
          location: woLoc || (rm ? `Room ${rm.room_number}` : "General Property"),
          priority: woPriority,
          title: woTitle,
          description: woDesc,
        }),
      });
      setMsg({ type: "success", text: "Work order created." });
      setNewOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to create work order" });
    }
  };

  const updateWoStatus = async (woId: string, status: string) => {
    let notes: string | undefined;
    if (status === "VERIFIED" || status === "COMPLETED") {
      notes = window.prompt(tr("Enter completion/verification notes:")) || "Completed";
    }
    setMsg(null);
    try {
      await apiFetch(`/maintenance/work-orders/${woId}`, {
        method: "PATCH",
        body: JSON.stringify({ status, completion_notes: notes }),
      });
      setMsg({ type: "success", text: `Work order updated to ${status}.` });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Update failed" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={Wrench}
        title="Maintenance"
        subtitle="Work orders, OOO/OOS room release verification, equipment registry, and preventive schedules"
        action={
          can("maintenance", "create") && (
            <Button onClick={() => setNewOpen(true)}>
              <Plus className="h-4 w-4" /> {tr("New Work Order")}
            </Button>
          )
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setTab("orders")}
          className={`khmer-safe rounded-xl px-4 py-2 text-xs font-semibold ${tab === "orders" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"}`}
        >
          {tr("Work Orders")} ({orders.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("equipment")}
          className={`khmer-safe rounded-xl px-4 py-2 text-xs font-semibold ${tab === "equipment" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"}`}
        >
          {tr("Equipment & Preventive")} ({equipment.length})
        </button>
      </div>

      {tab === "orders" && (
        <Section title="Maintenance Work Orders" description="Verifying a work order automatically releases linked OOO blocks to Dirty" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>WO No</Th>
                <Th>Location</Th>
                <Th>Title</Th>
                <Th>Priority</Th>
                <Th>Status</Th>
                <Th align="right">Costs</Th>
                <Th align="right">Actions</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {orders.length === 0 ? (
                <TableEmpty colSpan={7} />
              ) : (
                orders.map((w) => (
                  <tr key={w.id}>
                    <td className="font-mono px-4 py-3 font-bold text-primary">{w.work_order_number}</td>
                    <td className="px-4 py-3 font-medium">{w.location}</td>
                    <td className="px-4 py-3">{w.title}</td>
                    <td className="px-4 py-3"><Badge variant={w.priority === "CRITICAL" || w.priority === "HIGH" ? "danger" : "warning"}>{w.priority}</Badge></td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(w.status)} dot>{w.status}</Badge></td>
                    <td className="tabular-nums px-4 py-3 text-right">{formatUsd(Number(w.labour_cost) + Number(w.contractor_cost))}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex justify-end gap-1.5">
                        {w.status === "OPEN" && (
                          <Button size="sm" variant="secondary" onClick={() => updateWoStatus(w.id, "IN_PROGRESS")}>{tr("Start")}</Button>
                        )}
                        {["OPEN", "ASSIGNED", "IN_PROGRESS"].includes(w.status) && (
                          <Button size="sm" variant="secondary" onClick={() => updateWoStatus(w.id, "COMPLETED")}>{tr("Complete")}</Button>
                        )}
                        {w.status === "COMPLETED" && can("maintenance", "approve") && (
                          <Button size="sm" onClick={() => updateWoStatus(w.id, "VERIFIED")}>
                            <CheckCircle2 className="h-3.5 w-3.5" /> {tr("Verify & Release")}
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "equipment" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Section title="Equipment Assets" flush>
            <table className="w-full text-left text-xs">
              <thead>
                <tr><Th>Asset Tag</Th><Th>Name</Th><Th>Location</Th><Th>Warranty</Th></tr>
              </thead>
              <tbody className="divide-y divide-border">
                {equipment.length === 0 ? <TableEmpty colSpan={4} /> : equipment.map((e) => (
                  <tr key={e.id}>
                    <td className="font-mono px-4 py-3 font-bold">{e.asset_tag}</td>
                    <td className="px-4 py-3">{e.name}</td>
                    <td className="px-4 py-3">{e.location}</td>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(e.warranty_until)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
          <Section title="Preventive Schedules" flush>
            <table className="w-full text-left text-xs">
              <thead>
                <tr><Th>Title</Th><Th>Frequency</Th><Th>Next Due</Th><Th>Priority</Th></tr>
              </thead>
              <tbody className="divide-y divide-border">
                {schedules.length === 0 ? <TableEmpty colSpan={4} /> : schedules.map((s) => (
                  <tr key={s.id}>
                    <td className="px-4 py-3 font-medium">{s.title}</td>
                    <td className="tabular-nums px-4 py-3">{s.frequency_days} days</td>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(s.next_due_date)}</td>
                    <td className="px-4 py-3"><Badge variant="info">{s.priority}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
        </div>
      )}

      <Modal open={newOpen} onClose={() => setNewOpen(false)} title="Create Work Order">
        <form onSubmit={handleCreateWo} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel>Room (Optional)</FieldLabel>
              <Select value={woRoomId} onChange={setWoRoomId} placeholder="Common Area" options={[{ value: "", label: "Common Area" }, ...rooms.map((r) => ({ value: r.id, label: r.room_number }))]} />
            </div>
            <div>
              <FieldLabel required>Priority</FieldLabel>
              <Select
                required
                value={woPriority}
                onChange={setWoPriority}
                options={[
                  { value: "CRITICAL", label: "CRITICAL" },
                  { value: "HIGH", label: "HIGH" },
                  { value: "MEDIUM", label: "MEDIUM" },
                  { value: "LOW", label: "LOW" },
                ]}
              />
            </div>
          </div>
          <div><FieldLabel>Location Label</FieldLabel><Input value={woLoc} onChange={(e) => setWoLoc(e.target.value)} placeholder="e.g. Room 204 or Pool Pump" /></div>
          <div><FieldLabel required>Title</FieldLabel><Input required value={woTitle} onChange={(e) => setWoTitle(e.target.value)} /></div>
          <div><FieldLabel required>Description</FieldLabel><Input required value={woDesc} onChange={(e) => setWoDesc(e.target.value)} /></div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Create Work Order")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
