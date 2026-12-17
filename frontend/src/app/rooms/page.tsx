"use client";

import React, { useCallback, useEffect, useState } from "react";
import { BedDouble, Ban, DollarSign, History, Layers, Plus } from "lucide-react";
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

export default function RoomsPage() {
  const { can } = useAuth();
  const [tab, setTab] = useState<"rooms" | "types" | "rates" | "blocks">("rooms");
  const [rooms, setRooms] = useState<any[]>([]);
  const [roomTypes, setRoomTypes] = useState<any[]>([]);
  const [ratePlans, setRatePlans] = useState<any[]>([]);
  const [rates, setRates] = useState<any[]>([]);
  const [blocks, setBlocks] = useState<any[]>([]);
  const [floors, setFloors] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [newRoomOpen, setNewRoomOpen] = useState(false);
  const [rmNumber, setRmNumber] = useState("");
  const [rmTypeId, setRmTypeId] = useState("");
  const [rmFloorId, setRmFloorId] = useState("");

  const [newRateOpen, setNewRateOpen] = useState(false);
  const [rtPlanId, setRtPlanId] = useState("");
  const [rtTypeId, setRtTypeId] = useState("");
  const [rtKind, setRtKind] = useState("SEASON");
  const [rtFrom, setRtFrom] = useState("");
  const [rtTo, setRtTo] = useState("");
  const [rtAmount, setRtAmount] = useState("80.00");
  const [rtLabel, setRtLabel] = useState("");

  const [newBlockOpen, setNewBlockOpen] = useState(false);
  const [blkRoomId, setBlkRoomId] = useState("");
  const [blkType, setBlkType] = useState("OOO");
  const [blkStart, setBlkStart] = useState(() => new Date().toISOString().slice(0, 10));
  const [blkEnd, setBlkEnd] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 2);
    return d.toISOString().slice(0, 10);
  });
  const [blkReason, setBlkReason] = useState("");

  const [historyRoom, setHistoryRoom] = useState<any>(null);

  const load = useCallback(async () => {
    const [rRes, rtRes, rpRes, rrRes, bRes, blRes] = await Promise.all([
      apiFetch("/rooms"),
      apiFetch("/room-types"),
      apiFetch("/rate-plans"),
      apiFetch("/room-rates"),
      apiFetch("/buildings"),
      apiFetch("/room-blocks"),
    ]);
    setRooms(rRes.items || []);
    setRoomTypes(rtRes.items || []);
    setRatePlans(rpRes.items || []);
    setRates(rrRes.items || []);
    setFloors(bRes.floors || []);
    setBlocks(blRes.items || []);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreateRoom = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/rooms", {
        method: "POST",
        body: JSON.stringify({ room_number: rmNumber, room_type_id: rmTypeId, floor_id: rmFloorId }),
      });
      setMsg({ type: "success", text: `Room ${rmNumber} created.` });
      setNewRoomOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to create room" });
    }
  };

  const handleCreateRate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/room-rates", {
        method: "POST",
        body: JSON.stringify({
          rate_plan_id: rtPlanId,
          room_type_id: rtTypeId,
          rate_kind: rtKind,
          valid_from: rtFrom || null,
          valid_to: rtTo || null,
          amount: rtAmount,
          label: rtLabel || null,
        }),
      });
      setMsg({ type: "success", text: "Rate rule saved." });
      setNewRateOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Rate rule failed" });
    }
  };

  const handleCreateBlock = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/room-blocks", {
        method: "POST",
        body: JSON.stringify({
          room_id: blkRoomId,
          block_type: blkType,
          start_date: blkStart,
          end_date: blkEnd,
          reason: blkReason,
        }),
      });
      setMsg({ type: "success", text: `Room block (${blkType}) created.` });
      setNewBlockOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to create block" });
    }
  };

  const openRoomHistory = async (rm: any) => {
    const h = await apiFetch(`/rooms/${rm.id}/history`);
    setHistoryRoom({ room: rm, ...h });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={BedDouble}
        title="Rooms & Rates"
        subtitle="Physical room inventory, room types, dynamic rate precedence, and OOO/OOS blocks"
        action={
          <div className="flex flex-wrap gap-2">
            {can("rooms", "create") && (
              <Button onClick={() => setNewRoomOpen(true)}>
                <Plus className="h-4 w-4" />
                {tr("New Room")}
              </Button>
            )}
            {can("rates", "create") && (
              <Button variant="secondary" onClick={() => setNewRateOpen(true)}>
                <DollarSign className="h-4 w-4" />
                {tr("Add Rate Rule")}
              </Button>
            )}
            {can("maintenance", "create") && (
              <Button variant="secondary" onClick={() => setNewBlockOpen(true)}>
                <Ban className="h-4 w-4" />
                {tr("Block Room")}
              </Button>
            )}
          </div>
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex flex-wrap gap-2">
        {[
          { id: "rooms", label: `Rooms (${rooms.length})`, icon: BedDouble },
          { id: "types", label: `Room Types (${roomTypes.length})`, icon: Layers },
          { id: "rates", label: `Rates & Plans (${rates.length})`, icon: DollarSign },
          { id: "blocks", label: `Room Blocks (${blocks.length})`, icon: Ban },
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

      {tab === "rooms" && (
        <Section title="Rooms Inventory" description="Independent Inventory, Housekeeping, and Occupancy dimensions" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Room</Th>
                <Th>Type</Th>
                <Th>Floor</Th>
                <Th>Inventory</Th>
                <Th>Housekeeping</Th>
                <Th>Occupancy</Th>
                <Th align="right">History</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {rooms.length === 0 ? (
                <TableEmpty colSpan={7} />
              ) : (
                rooms.map((r) => (
                  <tr key={r.id} className="hover:bg-card-muted/50">
                    <td className="tabular-nums px-4 py-3 font-bold text-foreground">{r.room_number}</td>
                    <td className="px-4 py-3">{r.room_type_code} — {r.room_type_name_en}</td>
                    <td className="px-4 py-3">{r.floor_name_en}</td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(r.inventory_status)} dot>{r.inventory_status}</Badge></td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(r.housekeeping_status)} dot>{r.housekeeping_status}</Badge></td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(r.occupancy_status)} dot>{r.occupancy_status}</Badge></td>
                    <td className="px-4 py-3 text-right">
                      <Button size="sm" variant="secondary" onClick={() => openRoomHistory(r)}>
                        <History className="h-3.5 w-3.5" />
                      </Button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "types" && (
        <Section title="Room Types & Occupancy Limits" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Code</Th>
                <Th>Name (EN / KM)</Th>
                <Th>Category</Th>
                <Th>Base Occ</Th>
                <Th>Max Adults / Children</Th>
                <Th>Beds</Th>
                <Th>Status</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {roomTypes.map((rt) => (
                <tr key={rt.id}>
                  <td className="px-4 py-3 font-mono font-bold text-primary">{rt.code}</td>
                  <td className="px-4 py-3">
                    <div className="font-semibold">{rt.name_en}</div>
                    {rt.name_km && <div className="khmer-safe text-[11px] text-muted">{rt.name_km}</div>}
                  </td>
                  <td className="px-4 py-3">{rt.category}</td>
                  <td className="tabular-nums px-4 py-3">{rt.base_occupancy}</td>
                  <td className="tabular-nums px-4 py-3">{rt.max_adults}A / {rt.max_children}C (Max {rt.max_occupancy})</td>
                  <td className="px-4 py-3">{(rt.beds || []).map((b: any) => `${b.quantity}× ${b.bed_type}`).join(", ")}</td>
                  <td className="px-4 py-3"><Badge variant={rt.is_active ? "success" : "danger"}>{rt.is_active ? "ACTIVE" : "INACTIVE"}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "rates" && (
        <Section title="Rate Rules (BR-010 Precedence: Special Date > Season > Weekend > Standard)" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Rate Plan</Th>
                <Th>Room Type</Th>
                <Th>Kind</Th>
                <Th>Valid Period</Th>
                <Th>Label</Th>
                <Th align="right">Nightly Rate</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {rates.map((r) => {
                const rp = ratePlans.find((p) => p.id === r.rate_plan_id);
                const rt = roomTypes.find((t) => t.id === r.room_type_id);
                return (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-semibold">{rp?.code || "—"}</td>
                    <td className="px-4 py-3">{rt?.name_en || "—"}</td>
                    <td className="px-4 py-3"><Badge variant="info">{r.rate_kind}</Badge></td>
                    <td className="tabular-nums px-4 py-3">
                      {r.valid_from ? `${formatDateDMY(r.valid_from)} → ${formatDateDMY(r.valid_to)}` : (r.weekdays ? `Days: ${r.weekdays.join(",")}` : "All Dates")}
                    </td>
                    <td className="px-4 py-3">{r.label || "—"}</td>
                    <td className="tabular-nums px-4 py-3 text-right font-bold">{formatUsd(r.amount)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "blocks" && (
        <Section title="Room Blocks (OOO / OOS / Hold / House Use)" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Room</Th>
                <Th>Type</Th>
                <Th>Range</Th>
                <Th>Reason</Th>
                <Th>Status</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {blocks.length === 0 ? (
                <TableEmpty colSpan={5} />
              ) : (
                blocks.map((b) => (
                  <tr key={b.id}>
                    <td className="tabular-nums px-4 py-3 font-bold">{b.room_number}</td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(b.block_type)}>{b.block_type}</Badge></td>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(b.start_date)} → {formatDateDMY(b.end_date)}</td>
                    <td className="px-4 py-3">{b.reason}</td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(b.status)} dot>{b.status}</Badge></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {/* New Room Modal */}
      <Modal open={newRoomOpen} onClose={() => setNewRoomOpen(false)} title="Create New Room">
        <form onSubmit={handleCreateRoom} className="space-y-4">
          <div>
            <FieldLabel required>Room Number</FieldLabel>
            <Input required value={rmNumber} onChange={(e) => setRmNumber(e.target.value)} placeholder="e.g. 209" />
          </div>
          <div>
            <FieldLabel required>Room Type</FieldLabel>
            <Select required value={rmTypeId} onChange={setRmTypeId} options={roomTypes.map((rt) => ({ value: rt.id, label: `${rt.code} — ${rt.name_en}` }))} />
          </div>
          <div>
            <FieldLabel required>Floor</FieldLabel>
            <Select required value={rmFloorId} onChange={setRmFloorId} options={floors.map((f) => ({ value: f.id, label: f.name_en }))} />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewRoomOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save")}</Button>
          </div>
        </form>
      </Modal>

      {/* New Rate Rule Modal */}
      <Modal open={newRateOpen} onClose={() => setNewRateOpen(false)} title="Add Rate Rule">
        <form onSubmit={handleCreateRate} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Rate Plan</FieldLabel>
              <Select required value={rtPlanId} onChange={setRtPlanId} options={ratePlans.map((p) => ({ value: p.id, label: `${p.code} — ${p.name_en}` }))} />
            </div>
            <div>
              <FieldLabel required>Room Type</FieldLabel>
              <Select required value={rtTypeId} onChange={setRtTypeId} options={roomTypes.map((t) => ({ value: t.id, label: `${t.code} — ${t.name_en}` }))} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Rate Kind</FieldLabel>
              <Select
                required
                value={rtKind}
                onChange={setRtKind}
                options={[
                  { value: "STANDARD", label: "STANDARD" },
                  { value: "WEEKEND", label: "WEEKEND" },
                  { value: "SEASON", label: "SEASON" },
                  { value: "SPECIAL_DATE", label: "SPECIAL_DATE" },
                ]}
              />
            </div>
            <div>
              <FieldLabel required>Amount (USD)</FieldLabel>
              <Input type="number" step="0.01" min={0} required value={rtAmount} onChange={(e) => setRtAmount(e.target.value)} />
            </div>
          </div>
          {(rtKind === "SEASON" || rtKind === "SPECIAL_DATE") && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <FieldLabel required>Valid From</FieldLabel>
                <Input type="date" required value={rtFrom} onChange={(e) => setRtFrom(e.target.value)} />
              </div>
              <div>
                <FieldLabel required>Valid To (Exclusive)</FieldLabel>
                <Input type="date" required value={rtTo} onChange={(e) => setRtTo(e.target.value)} />
              </div>
            </div>
          )}
          <div>
            <FieldLabel>Label</FieldLabel>
            <Input value={rtLabel} onChange={(e) => setRtLabel(e.target.value)} placeholder="e.g. High Season Dec" />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewRateOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save")}</Button>
          </div>
        </form>
      </Modal>

      {/* Room Block Modal */}
      <Modal open={newBlockOpen} onClose={() => setNewBlockOpen(false)} title="Create Room Block">
        <form onSubmit={handleCreateBlock} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Room</FieldLabel>
              <Select required value={blkRoomId} onChange={setBlkRoomId} options={rooms.map((r) => ({ value: r.id, label: `${r.room_number} (${r.room_type_code})` }))} />
            </div>
            <div>
              <FieldLabel required>Block Type</FieldLabel>
              <Select
                required
                value={blkType}
                onChange={setBlkType}
                options={[
                  { value: "OOO", label: "Out of Order (OOO)" },
                  { value: "OOS", label: "Out of Service (OOS)" },
                  { value: "HOLD", label: "Hold" },
                  { value: "HOUSE_USE", label: "House Use" },
                ]}
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Start Date</FieldLabel>
              <Input type="date" required value={blkStart} onChange={(e) => setBlkStart(e.target.value)} />
            </div>
            <div>
              <FieldLabel required>End Date</FieldLabel>
              <Input type="date" required value={blkEnd} onChange={(e) => setBlkEnd(e.target.value)} />
            </div>
          </div>
          <div>
            <FieldLabel required>Reason</FieldLabel>
            <Input required value={blkReason} onChange={(e) => setBlkReason(e.target.value)} placeholder="Maintenance or hold reason" />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewBlockOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save Block")}</Button>
          </div>
        </form>
      </Modal>

      {/* Room History Modal */}
      <Modal
        open={Boolean(historyRoom)}
        onClose={() => setHistoryRoom(null)}
        title={`Room ${historyRoom?.room?.room_number || ""} History`}
        size="lg"
      >
        <div className="space-y-4 text-xs">
          <div>
            <h4 className="mb-1.5 font-semibold">{tr("Recent Status Transitions")}</h4>
            <div className="space-y-1">
              {(historyRoom?.status_logs || []).length === 0 ? (
                <div className="text-muted">{tr("No status changes recorded")}</div>
              ) : (
                historyRoom.status_logs.map((l: any, idx: number) => (
                  <div key={idx} className="flex justify-between rounded border border-border px-3 py-1.5">
                    <span>{l.dimension}: {l.from} → <strong>{l.to}</strong></span>
                    <span className="tabular-nums text-muted">{l.at.slice(0, 16)}</span>
                  </div>
                ))
              )}
            </div>
          </div>
          <div>
            <h4 className="mb-1.5 font-semibold">{tr("Work Orders")}</h4>
            {(historyRoom?.work_orders || []).map((w: any) => (
              <div key={w.id} className="flex justify-between rounded border border-border px-3 py-1.5">
                <span>{w.number} — {w.title}</span>
                <Badge variant={statusVariant(w.status)}>{w.status}</Badge>
              </div>
            ))}
          </div>
        </div>
      </Modal>
    </div>
  );
}
