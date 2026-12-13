"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Calendar, CalendarCheck, FileText, Plus, Search, Users, XCircle } from "lucide-react";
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

export default function ReservationsPage() {
  const { locale, can } = useAuth();
  const [tab, setTab] = useState<"list" | "timeline" | "groups">("list");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [reservations, setReservations] = useState<any[]>([]);
  const [groups, setGroups] = useState<any[]>([]);
  const [calendarData, setCalendarData] = useState<any>(null);
  const [guests, setGuests] = useState<any[]>([]);
  const [roomTypes, setRoomTypes] = useState<any[]>([]);
  const [ratePlans, setRatePlans] = useState<any[]>([]);
  const [rooms, setRooms] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  // New Reservation Modal
  const [newOpen, setNewOpen] = useState(false);
  const [resGuestId, setResGuestId] = useState("");
  const [resRtId, setResRtId] = useState("");
  const [resRpId, setResRpId] = useState("");
  const [resRoomId, setResRoomId] = useState("");
  const [resArrival, setResArrival] = useState(() => new Date().toISOString().slice(0, 10));
  const [resDeparture, setResDeparture] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 2);
    return d.toISOString().slice(0, 10);
  });
  const [resAdults, setResAdults] = useState("2");
  const [resChildren, setResChildren] = useState("0");
  const [resSource, setResSource] = useState("PHONE");
  const [resDiscount, setResDiscount] = useState("0");
  const [resDiscountReason, setResDiscountReason] = useState("");
  const [resDepositAmt, setResDepositAmt] = useState("");
  const [resDepositRef, setResDepositRef] = useState("");
  const [quote, setQuote] = useState<any>(null);

  // Cancel Modal
  const [cancelTarget, setCancelTarget] = useState<any>(null);
  const [cancelReason, setCancelReason] = useState("");

  // Assign Room Modal
  const [assignTarget, setAssignTarget] = useState<any>(null);
  const [assignRoomId, setAssignRoomId] = useState("");

  const load = useCallback(async () => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("q", search.trim());
    if (statusFilter) params.set("status", statusFilter);
    const todayIso = new Date().toISOString().slice(0, 10);
    const [resData, grpData, calData, gData, rtData, rpData, rmData] = await Promise.all([
      apiFetch(`/reservations?${params.toString()}`),
      apiFetch("/groups"),
      apiFetch(`/reservations/calendar?start=${todayIso}&days=10`),
      apiFetch("/guests"),
      apiFetch("/room-types"),
      apiFetch("/rate-plans"),
      apiFetch("/rooms"),
    ]);
    setReservations(resData.items || []);
    setGroups(grpData.items || []);
    setCalendarData(calData);
    setGuests(gData.items || []);
    setRoomTypes(rtData.items || []);
    setRatePlans(rpData.items || []);
    setRooms(rmData.items || []);
  }, [search, statusFilter]);

  useEffect(() => {
    load();
  }, [load]);

  const checkQuote = async () => {
    if (!resRtId || !resRpId || !resArrival || !resDeparture) return;
    try {
      const q = await apiFetch(
        `/room-rates/quote?room_type_id=${resRtId}&rate_plan_id=${resRpId}&arrival=${resArrival}&departure=${resDeparture}&adults=${resAdults}&children=${resChildren}`
      );
      setQuote(q);
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to calculate quote" });
    }
  };

  const handleCreateReservation = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const payload: any = {
        primary_guest_id: resGuestId,
        rooms: [
          {
            room_type_id: resRtId,
            rate_plan_id: resRpId,
            arrival: resArrival,
            departure: resDeparture,
            adults: Number(resAdults),
            children: Number(resChildren),
            room_id: resRoomId || null,
          },
        ],
        source: resSource,
        discount_percent: resDiscount || "0",
        discount_reason: Number(resDiscount) > 0 ? resDiscountReason : null,
      };
      if (Number(resDepositAmt) > 0) {
        payload.deposit = {
          method: resDepositRef ? "BANK_TRANSFER" : "CASH",
          currency: "USD",
          amount: resDepositAmt,
          reference: resDepositRef || null,
        };
      }
      const created = await apiFetch("/reservations", {
        method: "POST",
        idempotencyKey: crypto.randomUUID(),
        body: JSON.stringify(payload),
      });
      setMsg({
        type: "success",
        text: `Reservation ${created.booking_ref} (${created.status}) created · Est. ${formatUsd(created.estimated_total)}`,
      });
      setNewOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Could not create reservation" });
    }
  };

  const handleCancel = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch(`/reservations/${cancelTarget.id}/cancel`, {
        method: "POST",
        body: JSON.stringify({ reason: cancelReason, apply_fee: false }),
      });
      setMsg({
        type: "success",
        text: `Cancelled ${cancelTarget.booking_ref}. Policy fee calculated: ${formatUsd(res.calculated_fee)}`,
      });
      setCancelTarget(null);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Cancellation failed" });
    }
  };

  const handleAssignRoom = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiFetch(`/reservations/${assignTarget.reservationId}/assign-room`, {
        method: "POST",
        body: JSON.stringify({
          reservation_room_id: assignTarget.roomLine.id,
          room_id: assignRoomId,
        }),
      });
      setMsg({ type: "success", text: `Assigned Room ${res.room_number}` });
      setAssignTarget(null);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Assignment failed" });
    }
  };

  const calDates: string[] = [];
  if (calendarData?.start) {
    const startD = new Date(calendarData.start);
    for (let i = 0; i < 10; i++) {
      const d = new Date(startD);
      d.setDate(startD.getDate() + i);
      calDates.push(d.toISOString().slice(0, 10));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        icon={CalendarCheck}
        title="Reservations"
        subtitle="Availability search, individual & group bookings, timeline calendar, and policies"
        action={
          can("reservations", "create") && (
            <Button
              onClick={() => {
                setNewOpen(true);
                setQuote(null);
              }}
            >
              <Plus className="h-4 w-4" />
              {tr("New Reservation")}
            </Button>
          )
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          {[
            { id: "list", label: "Reservations List", icon: CalendarCheck },
            { id: "timeline", label: "Timeline Calendar", icon: Calendar },
            { id: "groups", label: "Groups & Blocks", icon: Users },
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

        {tab === "list" && (
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative w-56">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-muted" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Booking ref or guest..."
                className="pl-8"
              />
            </div>
            <div className="w-40">
              <Select
                value={statusFilter}
                onChange={setStatusFilter}
                placeholder="All Statuses"
                options={[
                  { value: "", label: "All Statuses" },
                  { value: "CONFIRMED", label: "CONFIRMED" },
                  { value: "GUARANTEED", label: "GUARANTEED" },
                  { value: "CHECKED_IN", label: "CHECKED_IN" },
                  { value: "CHECKED_OUT", label: "CHECKED_OUT" },
                  { value: "TENTATIVE", label: "TENTATIVE" },
                  { value: "CANCELLED", label: "CANCELLED" },
                ]}
              />
            </div>
          </div>
        )}
      </div>

      {tab === "list" && (
        <Section title="Bookings Ledger" description="Prices shown are estimates until posted by night audit" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Booking Ref</Th>
                <Th>Guest</Th>
                <Th>Room Type & Room</Th>
                <Th>Stay Dates</Th>
                <Th>Source</Th>
                <Th align="right">Est. Total</Th>
                <Th>Status</Th>
                <Th align="right">Actions</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {reservations.length === 0 ? (
                <TableEmpty colSpan={8} />
              ) : (
                reservations.map((r) => {
                  const firstLine = r.rooms[0];
                  return (
                    <tr key={r.id} className="hover:bg-card-muted/50">
                      <td className="tabular-nums px-4 py-3 font-mono font-bold text-primary">{r.booking_ref}</td>
                      <td className="px-4 py-3 font-medium">
                        <div>{r.guest_name}</div>
                        <div className="text-[11px] text-muted">{r.guest_phone || "—"}</div>
                      </td>
                      <td className="px-4 py-3">
                        {firstLine ? (
                          <div>
                            <div className="font-medium">{firstLine.room_type_name}</div>
                            <div className="text-[11px] text-muted">
                              {firstLine.room_number ? `Room ${firstLine.room_number}` : tr("Unassigned")}
                            </div>
                          </div>
                        ) : "—"}
                      </td>
                      <td className="tabular-nums px-4 py-3">
                        {firstLine ? `${formatDateDMY(firstLine.arrival)} → ${formatDateDMY(firstLine.departure)}` : "—"}
                      </td>
                      <td className="px-4 py-3">{r.source}</td>
                      <td className="tabular-nums px-4 py-3 text-right font-semibold">
                        {formatUsd(r.estimated_total)}
                        {r.discount_status === "PENDING" && (
                          <div className="text-[10px] text-warning">{tr("Discount Pending")}</div>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <Badge variant={statusVariant(r.status)} dot>{r.status}</Badge>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="flex justify-end gap-1.5">
                          {firstLine && !["CHECKED_OUT", "CANCELLED", "NO_SHOW"].includes(r.status) && (
                            <Button
                              size="sm"
                              variant="secondary"
                              onClick={() => {
                                setAssignTarget({ reservationId: r.id, roomLine: firstLine });
                                setAssignRoomId(firstLine.room_id || "");
                              }}
                            >
                              {tr("Assign")}
                            </Button>
                          )}
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() =>
                              downloadFile(
                                `/reservations/${r.id}/confirmation.pdf?lang=${locale}`,
                                `confirmation-${r.booking_ref}.pdf`
                              )
                            }
                          >
                            <FileText className="h-3.5 w-3.5" />
                          </Button>
                          {["TENTATIVE", "CONFIRMED", "GUARANTEED"].includes(r.status) && can("reservations", "void") && (
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => {
                                setCancelTarget(r);
                                setCancelReason("");
                              }}
                            >
                              <XCircle className="h-3.5 w-3.5" />
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "timeline" && calendarData && (
        <Section title="Reservation Timeline Calendar" description="10-day room allocation grid (half-open stay ranges)" flush>
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr>
                <Th>Room</Th>
                {calDates.map((d) => (
                  <th key={d} className="tabular-nums border-b border-border bg-card-muted px-2 py-2 text-center text-[10px] font-semibold text-muted">
                    {d.slice(5)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {(calendarData.rooms || []).map((rm: any) => (
                <tr key={rm.id}>
                  <td className="whitespace-nowrap border-r border-border px-3 py-2 font-semibold">
                    {rm.room_number}
                  </td>
                  {calDates.map((d) => {
                    const bar = (calendarData.bars || []).find(
                      (b: any) => b.room_id === rm.id && b.arrival <= d && b.departure > d
                    );
                    return (
                      <td key={d} className="border-r border-border/50 p-1 text-center">
                        {bar ? (
                          <div
                            title={`${bar.booking_ref} — ${bar.guest_name} (${bar.status})`}
                            className="truncate rounded bg-accent px-1 py-0.5 text-[10px] font-semibold text-primary"
                          >
                            {bar.booking_ref}
                          </div>
                        ) : (
                          <span className="text-[10px] text-border">·</span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "groups" && (
        <Section title="Group Masters" description="Group reservations and billing arrangements" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Code</Th>
                <Th>Group Name</Th>
                <Th>Contact</Th>
                <Th>Billing</Th>
                <Th>Release Date</Th>
                <Th>Status</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {groups.length === 0 ? (
                <TableEmpty colSpan={6} message="No groups created yet" />
              ) : (
                groups.map((g) => (
                  <tr key={g.id}>
                    <td className="px-4 py-3 font-mono font-bold">{g.code}</td>
                    <td className="px-4 py-3 font-medium">{g.name}</td>
                    <td className="px-4 py-3">{g.contact_name || "—"}</td>
                    <td className="px-4 py-3">{g.billing_arrangement}</td>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(g.release_date)}</td>
                    <td className="px-4 py-3"><Badge variant={statusVariant(g.status)}>{g.status}</Badge></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {/* New Reservation Modal */}
      <Modal open={newOpen} onClose={() => setNewOpen(false)} title="Create Reservation" subtitle="Server-side availability locking & dynamic pricing" size="lg">
        <form onSubmit={handleCreateReservation} className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <FieldLabel required>Primary Guest</FieldLabel>
              <Select
                required
                value={resGuestId}
                onChange={setResGuestId}
                options={guests.map((g) => ({ value: g.id, label: `${g.first_name} ${g.last_name} (${g.phone_e164 || g.email || ""})` }))}
              />
            </div>
            <div>
              <FieldLabel>Booking Source</FieldLabel>
              <Select
                value={resSource}
                onChange={setResSource}
                options={[
                  { value: "PHONE", label: "Phone" },
                  { value: "EMAIL", label: "Email" },
                  { value: "WALK_IN", label: "Walk-in" },
                  { value: "WEBSITE", label: "Website" },
                  { value: "TRAVEL_AGENT", label: "Travel Agent" },
                  { value: "OTA", label: "OTA" },
                ]}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div>
              <FieldLabel required>Arrival</FieldLabel>
              <Input type="date" required value={resArrival} onChange={(e) => setResArrival(e.target.value)} />
            </div>
            <div>
              <FieldLabel required>Departure</FieldLabel>
              <Input type="date" required value={resDeparture} onChange={(e) => setResDeparture(e.target.value)} />
            </div>
            <div>
              <FieldLabel required>Adults</FieldLabel>
              <Input type="number" min={1} required value={resAdults} onChange={(e) => setResAdults(e.target.value)} />
            </div>
            <div>
              <FieldLabel>Children</FieldLabel>
              <Input type="number" min={0} value={resChildren} onChange={(e) => setResChildren(e.target.value)} />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <FieldLabel required>Room Type</FieldLabel>
              <Select required value={resRtId} onChange={setResRtId} options={roomTypes.map((rt) => ({ value: rt.id, label: `${rt.code} — ${rt.name_en}` }))} />
            </div>
            <div>
              <FieldLabel required>Rate Plan</FieldLabel>
              <Select required value={resRpId} onChange={setResRpId} options={ratePlans.map((rp) => ({ value: rp.id, label: `${rp.code} — ${rp.name_en}` }))} />
            </div>
            <div>
              <FieldLabel>Specific Room (Optional)</FieldLabel>
              <Select
                value={resRoomId}
                onChange={setResRoomId}
                placeholder="Assign later"
                options={[
                  { value: "", label: "Unassigned (Room Type level)" },
                  ...rooms.filter((r) => !resRtId || r.room_type_id === resRtId).map((r) => ({ value: r.id, label: `${r.room_number} (${r.housekeeping_status})` })),
                ]}
              />
            </div>
          </div>

          <div className="flex items-center justify-between rounded-xl border border-border bg-card-muted p-3">
            <div className="text-xs">
              {quote ? (
                <span>
                  {tr("Estimated Stay Total")}: <strong className="tabular-nums text-sm text-primary">{formatUsd(quote.estimated_total)}</strong> ({quote.nights.length} {tr("nights")})
                </span>
              ) : (
                <span className="text-muted">{tr("Calculate nightly breakdown before saving")}</span>
              )}
            </div>
            <Button type="button" size="sm" variant="secondary" onClick={checkQuote}>{tr("Quote Price")}</Button>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div>
              <FieldLabel>Discount (%)</FieldLabel>
              <Input type="number" min={0} max={100} value={resDiscount} onChange={(e) => setResDiscount(e.target.value)} />
            </div>
            <div>
              <FieldLabel>Discount Reason</FieldLabel>
              <Input value={resDiscountReason} onChange={(e) => setResDiscountReason(e.target.value)} placeholder="Required if > 0%" />
            </div>
            <div>
              <FieldLabel>Deposit (USD)</FieldLabel>
              <Input type="number" step="0.01" min={0} value={resDepositAmt} onChange={(e) => setResDepositAmt(e.target.value)} placeholder="0.00" />
            </div>
            <div>
              <FieldLabel>Deposit Reference</FieldLabel>
              <Input value={resDepositRef} onChange={(e) => setResDepositRef(e.target.value)} placeholder="Bank/QR ref" />
            </div>
          </div>

          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save Reservation")}</Button>
          </div>
        </form>
      </Modal>

      {/* Assign Room Modal */}
      <Modal open={Boolean(assignTarget)} onClose={() => setAssignTarget(null)} title="Assign Physical Room" subtitle="Checked against GiST overlap exclusion constraint">
        <form onSubmit={handleAssignRoom} className="space-y-4">
          <div>
            <FieldLabel required>Room</FieldLabel>
            <Select
              required
              value={assignRoomId}
              onChange={setAssignRoomId}
              options={rooms
                .filter((r) => r.inventory_status !== "INACTIVE" && r.inventory_status !== "OOO")
                .map((r) => ({ value: r.id, label: `${r.room_number} (${r.room_type_code} · ${r.housekeeping_status})` }))}
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setAssignTarget(null)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Assign Room")}</Button>
          </div>
        </form>
      </Modal>

      {/* Cancel Modal */}
      <Modal open={Boolean(cancelTarget)} onClose={() => setCancelTarget(null)} title={`Cancel Booking ${cancelTarget?.booking_ref || ""}`}>
        <form onSubmit={handleCancel} className="space-y-4">
          <div>
            <FieldLabel required>Mandatory Cancellation Reason</FieldLabel>
            <Input required value={cancelReason} onChange={(e) => setCancelReason(e.target.value)} placeholder="Reason for cancellation" />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCancelTarget(null)}>{tr("Close")}</Button>
            <Button type="submit" variant="danger">{tr("Confirm Cancellation")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
