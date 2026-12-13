"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  ArrowRightLeft,
  CheckCircle2,
  DoorOpen,
  FileText,
  KeyRound,
  LogOut,
  UserPlus,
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
import { apiFetch, downloadFile, formatDateDMY, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function FrontOfficePage() {
  const { locale, can } = useAuth();
  const [tab, setTab] = useState<"board" | "arrivals" | "departures">("board");
  const [rooms, setRooms] = useState<any[]>([]);
  const [arrivals, setArrivals] = useState<any[]>([]);
  const [departures, setDepartures] = useState<any[]>([]);
  const [guests, setGuests] = useState<any[]>([]);
  const [roomTypes, setRoomTypes] = useState<any[]>([]);
  const [ratePlans, setRatePlans] = useState<any[]>([]);
  const [companies, setCompanies] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  // Check-in Modal
  const [ciModal, setCiModal] = useState<any>(null);
  const [ciRoomId, setCiRoomId] = useState("");
  const [ciOverride, setCiOverride] = useState("");

  // Check-out Modal
  const [coModal, setCoModal] = useState<any>(null);
  const [coWaive, setCoWaive] = useState(false);
  const [coForceFee, setCoForceFee] = useState(false);
  const [coArCompId, setCoArCompId] = useState("");

  // Room Move Modal
  const [moveModal, setMoveModal] = useState<any>(null);
  const [moveToRoomId, setMoveToRoomId] = useState("");
  const [moveReason, setMoveReason] = useState("");

  // Walk-in Modal
  const [walkInOpen, setWalkInOpen] = useState(false);
  const [wiGuestId, setWiGuestId] = useState("");
  const [wiRtId, setWiRtId] = useState("");
  const [wiRpId, setWiRpId] = useState("");
  const [wiRoomId, setWiRoomId] = useState("");
  const [wiDeparture, setWiDeparture] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    return d.toISOString().slice(0, 10);
  });

  const loadAll = useCallback(async () => {
    const [rmRes, arrRes, depRes, gRes, rtRes, rpRes, compRes] = await Promise.all([
      apiFetch("/rooms"),
      apiFetch("/check-ins/arrivals"),
      apiFetch("/check-outs/departures"),
      apiFetch("/guests"),
      apiFetch("/room-types"),
      apiFetch("/rate-plans"),
      apiFetch("/companies"),
    ]);
    setRooms(rmRes.items || []);
    setArrivals(arrRes.items || []);
    setDepartures(depRes.items || []);
    setGuests(gRes.items || []);
    setRoomTypes(rtRes.items || []);
    setRatePlans(rpRes.items || []);
    setCompanies(compRes.items || []);
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCheckIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/check-ins", {
        method: "POST",
        idempotencyKey: crypto.randomUUID(),
        body: JSON.stringify({
          reservation_room_id: ciModal.reservation_room_id,
          room_id: ciRoomId,
          deposit_override_reason: ciOverride || null,
        }),
      });
      setMsg({ type: "success", text: `Checked in Room ${res.room_number} · Folio ${res.folio_number}` });
      setCiModal(null);
      loadAll();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Check-in failed" });
    }
  };

  const handleCheckOut = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/check-outs", {
        method: "POST",
        idempotencyKey: crypto.randomUUID(),
        body: JSON.stringify({
          reservation_room_id: coModal.reservation_room_id,
          late_checkout_waive: coWaive,
          late_checkout_force_fee: coForceFee,
          ar_company_id: coArCompId || null,
        }),
      });
      setMsg({ type: "success", text: `Checked out Room ${res.room_number}. Housekeeping departure task created.` });
      setCoModal(null);
      loadAll();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Check-out failed" });
    }
  };

  const handleRoomMove = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/room-moves", {
        method: "POST",
        body: JSON.stringify({
          reservation_room_id: moveModal.reservation_room_id,
          to_room_id: moveToRoomId,
          reason: moveReason,
        }),
      });
      setMsg({ type: "success", text: `Moved guest from Room ${res.from_room} to Room ${res.to_room}` });
      setMoveModal(null);
      loadAll();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Room move failed" });
    }
  };

  const handleWalkIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch("/walk-ins", {
        method: "POST",
        body: JSON.stringify({
          guest_id: wiGuestId,
          room_type_id: wiRtId,
          rate_plan_id: wiRpId,
          room_id: wiRoomId,
          departure: wiDeparture,
          adults: 2,
          children: 0,
        }),
      });
      setMsg({ type: "success", text: `Walk-in ${res.booking_ref} checked into Room ${res.room_number}` });
      setWalkInOpen(false);
      loadAll();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Walk-in failed" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={KeyRound}
        title="Front Office"
        subtitle="Room status board, arrivals check-in, in-house moves, and settlement check-out"
        action={
          <div className="flex flex-wrap gap-2">
            {can("front_office", "create") && (
              <Button onClick={() => setWalkInOpen(true)}>
                <UserPlus className="h-4 w-4" />
                {tr("Walk-in Check-in")}
              </Button>
            )}
          </div>
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      {/* Tab Bar */}
      <div className="flex flex-wrap gap-2 border-b border-border pb-3">
        {[
          { id: "board", label: `Room Status Board (${rooms.length})` },
          { id: "arrivals", label: `Arrivals Today (${arrivals.length})` },
          { id: "departures", label: `In-House & Departures (${departures.length})` },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id as any)}
            className={`khmer-safe rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === t.id
                ? "bg-primary text-primary-foreground shadow-xs"
                : "border border-border bg-card text-muted hover:text-foreground"
            }`}
          >
            {tr(t.label)}
          </button>
        ))}
      </div>

      {/* Room Status Board */}
      {tab === "board" && (
        <Section
          title="Live Room Status Board"
          description="Three independent status dimensions: Inventory, Housekeeping, Occupancy"
        >
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
            {rooms.map((rm) => (
              <div
                key={rm.id}
                className="flex flex-col justify-between rounded-xl border border-border bg-card-muted p-3.5 shadow-2xs transition hover:border-primary/40"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="tabular-nums text-lg font-bold text-foreground">{rm.room_number}</div>
                    <div className="text-[11px] font-medium text-muted">{rm.room_type_code} · {rm.floor_name_en}</div>
                  </div>
                  <Badge variant={statusVariant(rm.occupancy_status)} dot>
                    {rm.occupancy_status}
                  </Badge>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  <Badge variant={statusVariant(rm.housekeeping_status)}>{rm.housekeeping_status}</Badge>
                  {rm.inventory_status !== "ACTIVE" && (
                    <Badge variant={statusVariant(rm.inventory_status)}>{rm.inventory_status}</Badge>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Section>
      )}

      {/* Arrivals */}
      {tab === "arrivals" && (
        <Section title="Expected Arrivals" description="Confirm guest identity, eligible room, and deposit before check-in" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Booking Ref</Th>
                <Th>Guest</Th>
                <Th>Room Type</Th>
                <Th>Stay</Th>
                <Th>Assigned Room</Th>
                <Th>Status</Th>
                <Th align="right">Actions</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {arrivals.length === 0 ? (
                <TableEmpty colSpan={7} message="No arrivals scheduled for this date" />
              ) : (
                arrivals.map((a) => (
                  <tr key={a.reservation_room_id} className="hover:bg-card-muted/50">
                    <td className="tabular-nums px-4 py-3 font-mono font-bold text-primary">{a.booking_ref}</td>
                    <td className="px-4 py-3 font-medium">
                      {a.guest_name}
                      {!a.guest_has_id && (
                        <span className="ml-2 rounded bg-warning-soft px-1.5 py-0.5 text-[10px] text-warning">
                          {tr("No ID")}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">{a.room_type_name}</td>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(a.arrival)} → {formatDateDMY(a.departure)}</td>
                    <td className="px-4 py-3">
                      {a.assigned_room_number ? (
                        <span className="font-semibold">
                          {a.assigned_room_number}{" "}
                          <Badge variant={statusVariant(a.assigned_room_hk || "")}>{a.assigned_room_hk}</Badge>
                        </span>
                      ) : (
                        <span className="text-muted">{tr("Unassigned")}</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={statusVariant(a.status)} dot>{a.status}</Badge>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex justify-end gap-1.5">
                        {a.status !== "CHECKED_IN" && can("front_office", "create") && (
                          <Button
                            size="sm"
                            onClick={() => {
                              setCiModal(a);
                              setCiRoomId(a.assigned_room_id || "");
                              setCiOverride("");
                            }}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            {tr("Check In")}
                          </Button>
                        )}
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() =>
                            downloadFile(
                              `/front-office/registration-card/${a.reservation_room_id}.pdf?lang=${locale}`,
                              `regcard-${a.booking_ref}.pdf`
                            )
                          }
                        >
                          <FileText className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {/* In-House & Departures */}
      {tab === "departures" && (
        <Section title="In-House Stays & Departures" description="Room moves, folio balance checks, and check-out" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Booking Ref</Th>
                <Th>Guest</Th>
                <Th>Room</Th>
                <Th>Departure</Th>
                <Th align="right">Folio Balance</Th>
                <Th>Status</Th>
                <Th align="right">Actions</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {departures.length === 0 ? (
                <TableEmpty colSpan={7} message="No in-house stays" />
              ) : (
                departures.map((d) => (
                  <tr key={d.reservation_room_id} className="hover:bg-card-muted/50">
                    <td className="tabular-nums px-4 py-3 font-mono font-bold text-primary">{d.booking_ref}</td>
                    <td className="px-4 py-3 font-medium">{d.guest_name}</td>
                    <td className="tabular-nums px-4 py-3 font-bold">{d.room_number || "—"}</td>
                    <td className="tabular-nums px-4 py-3">
                      {formatDateDMY(d.departure)}
                      {d.is_due_today && (
                        <span className="ml-2 rounded bg-info-soft px-1.5 py-0.5 text-[10px] font-semibold text-info">
                          {tr("Due Today")}
                        </span>
                      )}
                    </td>
                    <td className="tabular-nums px-4 py-3 text-right font-bold">
                      <span className={Number(d.folio_balance) > 0 ? "text-danger" : "text-success"}>
                        {formatUsd(d.folio_balance)}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={statusVariant(d.status)} dot>{d.status}</Badge>
                    </td>
                    <td className="px-4 py-3 text-right">
                      {d.status === "CHECKED_IN" && (
                        <div className="flex justify-end gap-1.5">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => {
                              setMoveModal(d);
                              setMoveToRoomId("");
                              setMoveReason("");
                            }}
                          >
                            <ArrowRightLeft className="h-3.5 w-3.5" />
                            {tr("Move")}
                          </Button>
                          <Button
                            size="sm"
                            onClick={() => {
                              setCoModal(d);
                              setCoWaive(false);
                              setCoForceFee(false);
                              setCoArCompId("");
                            }}
                          >
                            <LogOut className="h-3.5 w-3.5" />
                            {tr("Check Out")}
                          </Button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {/* Check-in Modal */}
      <Modal
        open={Boolean(ciModal)}
        onClose={() => setCiModal(null)}
        title={`Check In: ${ciModal?.booking_ref || ""}`}
        subtitle={ciModal?.guest_name}
      >
        <form onSubmit={handleCheckIn} className="space-y-4">
          <div>
            <FieldLabel required>Select Eligible Room</FieldLabel>
            <Select
              required
              value={ciRoomId}
              onChange={setCiRoomId}
              options={rooms
                .filter((r) => r.occupancy_status === "VACANT" && r.inventory_status !== "OOO" && r.inventory_status !== "INACTIVE")
                .map((r) => ({
                  value: r.id,
                  label: `${r.room_number} (${r.room_type_code} · ${r.housekeeping_status})`,
                }))}
            />
          </div>
          <div>
            <FieldLabel>Deposit Override Reason (if applicable)</FieldLabel>
            <Input value={ciOverride} onChange={(e) => setCiOverride(e.target.value)} placeholder="Optional override note" />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCiModal(null)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Confirm Check-in")}</Button>
          </div>
        </form>
      </Modal>

      {/* Check-out Modal */}
      <Modal
        open={Boolean(coModal)}
        onClose={() => setCoModal(null)}
        title={`Check Out: Room ${coModal?.room_number || ""}`}
        subtitle={`${coModal?.guest_name} · Folio ${coModal?.folio_number || ""}`}
      >
        <form onSubmit={handleCheckOut} className="space-y-4">
          <div className="rounded-xl border border-border bg-card-muted p-4 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-muted">{tr("Current Folio Balance")}:</span>
              <span className="tabular-nums text-lg font-bold text-foreground">{formatUsd(coModal?.folio_balance)}</span>
            </div>
          </div>
          {Number(coModal?.folio_balance || 0) !== 0 && (
            <div>
              <FieldLabel>Transfer Unpaid Balance to Company AR (Optional)</FieldLabel>
              <Select
                value={coArCompId}
                onChange={setCoArCompId}
                placeholder="Select corporate AR account..."
                options={companies.map((c) => ({ value: c.id, label: `${c.code} — ${c.name_en}` }))}
              />
            </div>
          )}
          <div className="flex flex-wrap gap-4 text-xs">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={coForceFee} onChange={(e) => setCoForceFee(e.target.checked)} />
              <span>{tr("Apply Late Check-out Fee (50%)")}</span>
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={coWaive} onChange={(e) => setCoWaive(e.target.checked)} />
              <span>{tr("Waive Late Fee")}</span>
            </label>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCoModal(null)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Complete Check-out")}</Button>
          </div>
        </form>
      </Modal>

      {/* Room Move Modal */}
      <Modal
        open={Boolean(moveModal)}
        onClose={() => setMoveModal(null)}
        title={`Move Room: ${moveModal?.room_number || ""}`}
        subtitle={moveModal?.guest_name}
      >
        <form onSubmit={handleRoomMove} className="space-y-4">
          <div>
            <FieldLabel required>Target Eligible Room</FieldLabel>
            <Select
              required
              value={moveToRoomId}
              onChange={setMoveToRoomId}
              options={rooms
                .filter((r) => r.occupancy_status === "VACANT" && (r.housekeeping_status === "CLEAN" || r.housekeeping_status === "INSPECTED"))
                .map((r) => ({ value: r.id, label: `${r.room_number} (${r.room_type_code} · ${r.housekeeping_status})` }))}
            />
          </div>
          <div>
            <FieldLabel required>Reason for Room Move</FieldLabel>
            <Input required value={moveReason} onChange={(e) => setMoveReason(e.target.value)} placeholder="e.g., Guest requested quieter floor" />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setMoveModal(null)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Confirm Move")}</Button>
          </div>
        </form>
      </Modal>

      {/* Walk-in Modal */}
      <Modal open={walkInOpen} onClose={() => setWalkInOpen(false)} title="Walk-in Check-in" subtitle="Immediate arrival on current business date">
        <form onSubmit={handleWalkIn} className="space-y-4">
          <div>
            <FieldLabel required>Guest</FieldLabel>
            <Select required value={wiGuestId} onChange={setWiGuestId} options={guests.map((g) => ({ value: g.id, label: `${g.first_name} ${g.last_name} (${g.phone_e164 || g.email || ""})` }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Room Type</FieldLabel>
              <Select required value={wiRtId} onChange={setWiRtId} options={roomTypes.map((rt) => ({ value: rt.id, label: `${rt.code} — ${rt.name_en}` }))} />
            </div>
            <div>
              <FieldLabel required>Rate Plan</FieldLabel>
              <Select required value={wiRpId} onChange={setWiRpId} options={ratePlans.map((rp) => ({ value: rp.id, label: `${rp.code} — ${rp.name_en}` }))} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Eligible Room</FieldLabel>
              <Select
                required
                value={wiRoomId}
                onChange={setWiRoomId}
                options={rooms
                  .filter((r) => (!wiRtId || r.room_type_id === wiRtId) && r.occupancy_status === "VACANT" && (r.housekeeping_status === "INSPECTED" || r.housekeeping_status === "CLEAN"))
                  .map((r) => ({ value: r.id, label: `${r.room_number} (${r.housekeeping_status})` }))}
              />
            </div>
            <div>
              <FieldLabel required>Departure Date</FieldLabel>
              <Input type="date" required value={wiDeparture} onChange={(e) => setWiDeparture(e.target.value)} />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setWalkInOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">
              <DoorOpen className="h-4 w-4" />
              {tr("Check In Walk-in")}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
