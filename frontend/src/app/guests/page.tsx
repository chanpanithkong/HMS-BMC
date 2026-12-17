"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Building2, Eye, Plus, Search, ShieldAlert, Star, Users } from "lucide-react";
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
  TableEmpty,
  Th,
} from "@/components/ui";
import { apiFetch, formatDateDMY, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function GuestsPage() {
  const { can } = useAuth();
  const [tab, setTab] = useState<"guests" | "companies">("guests");
  const [query, setQuery] = useState("");
  const [guests, setGuests] = useState<any[]>([]);
  const [companies, setCompanies] = useState<any[]>([]);
  const [selectedGuest, setSelectedGuest] = useState<any>(null);
  const [revealedIds, setRevealedIds] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [newOpen, setNewOpen] = useState(false);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [nameKm, setNameKm] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [nationality, setNationality] = useState("KH");
  const [idType, setIdType] = useState("PASSPORT");
  const [idNumber, setIdNumber] = useState("");
  const [dupOverride, setDupOverride] = useState("");

  const load = useCallback(async () => {
    const [gRes, cRes] = await Promise.all([
      apiFetch(`/guests${query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ""}`),
      apiFetch("/companies"),
    ]);
    setGuests(gRes.items || []);
    setCompanies(cRes.items || []);
  }, [query]);

  useEffect(() => {
    load();
  }, [load]);

  const openGuestDetail = async (id: string) => {
    const detail = await apiFetch(`/guests/${id}`);
    setSelectedGuest(detail);
    setRevealedIds({});
  };

  const revealId = async (guestId: string, identId: string) => {
    setMsg(null);
    try {
      const res = await apiFetch(`/guests/${guestId}/identifications/${identId}/reveal`);
      setRevealedIds((prev) => ({ ...prev, [identId]: res.id_number }));
      setMsg({ type: "success", text: "ID number revealed and recorded in audit log." });
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Permission denied to reveal full ID" });
    }
  };

  const handleCreateGuest = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const payload: any = {
        first_name: firstName,
        last_name: lastName,
        name_km: nameKm || null,
        phone_e164: phone || null,
        email: email || null,
        nationality: nationality || null,
        override_duplicate_reason: dupOverride || null,
      };
      if (idNumber.trim()) {
        payload.identification = { id_type: idType, id_number: idNumber.trim() };
      }
      await apiFetch("/guests", { method: "POST", body: JSON.stringify(payload) });
      setMsg({ type: "success", text: `Guest profile created for ${firstName} ${lastName}` });
      setNewOpen(false);
      setDupOverride("");
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to create guest" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={Users}
        title="Guests & Companies"
        subtitle="Encrypted guest identification, duplicate prevention, stay history, and corporate profiles"
        action={
          can("guests", "create") && (
            <Button onClick={() => setNewOpen(true)}>
              <Plus className="h-4 w-4" />
              {tr("New Guest")}
            </Button>
          )
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setTab("guests")}
            className={`khmer-safe inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold ${
              tab === "guests" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"
            }`}
          >
            <Users className="h-3.5 w-3.5" />
            {tr("Guests")} ({guests.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("companies")}
            className={`khmer-safe inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold ${
              tab === "companies" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"
            }`}
          >
            <Building2 className="h-3.5 w-3.5" />
            {tr("Companies & Agents")} ({companies.length})
          </button>
        </div>
        {tab === "guests" && (
          <div className="relative w-64">
            <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-muted" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, Khmer, phone, email..."
              className="pl-8"
            />
          </div>
        )}
      </div>

      {tab === "guests" && (
        <Section title="Guest Profiles" description="ID document numbers remain masked unless explicitly revealed by authorised roles" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Guest Name</Th>
                <Th>Nationality</Th>
                <Th>Phone</Th>
                <Th>Email</Th>
                <Th>ID (Masked)</Th>
                <Th>Flags</Th>
                <Th align="right">Profile</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {guests.length === 0 ? (
                <TableEmpty colSpan={7} />
              ) : (
                guests.map((g) => (
                  <tr key={g.id} className="hover:bg-card-muted/50">
                    <td className="px-4 py-3">
                      <div className="font-semibold">{g.first_name} {g.last_name}</div>
                      {g.name_km && <div className="khmer-safe text-[11px] text-muted">{g.name_km}</div>}
                    </td>
                    <td className="px-4 py-3">{g.nationality || "—"}</td>
                    <td className="tabular-nums px-4 py-3">{g.phone_e164 || "—"}</td>
                    <td className="px-4 py-3">{g.email || "—"}</td>
                    <td className="tabular-nums px-4 py-3 font-mono">
                      {g.identifications?.[0] ? `${g.identifications[0].id_type}: ${g.identifications[0].masked_number}` : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-1">
                        {g.vip_flag && <Badge variant="warning"><Star className="h-3 w-3" /> VIP</Badge>}
                        {g.restricted_flag && <Badge variant="danger"><ShieldAlert className="h-3 w-3" /> Restricted</Badge>}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button size="sm" variant="secondary" onClick={() => openGuestDetail(g.id)}>
                        {tr("View")}
                      </Button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "companies" && (
        <Section title="Corporate & Travel Agent Profiles" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Code</Th>
                <Th>Company Name</Th>
                <Th>Type</Th>
                <Th>Contact</Th>
                <Th align="right">Credit Limit</Th>
                <Th align="right">Terms (Days)</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {companies.map((c) => (
                <tr key={c.id}>
                  <td className="px-4 py-3 font-mono font-bold text-primary">{c.code}</td>
                  <td className="px-4 py-3">
                    <div className="font-semibold">{c.name_en}</div>
                    {c.name_km && <div className="khmer-safe text-[11px] text-muted">{c.name_km}</div>}
                  </td>
                  <td className="px-4 py-3">{c.company_type}</td>
                  <td className="px-4 py-3">{c.contact_name || "—"} · {c.phone || ""}</td>
                  <td className="tabular-nums px-4 py-3 text-right font-semibold">{formatUsd(c.credit_limit)}</td>
                  <td className="tabular-nums px-4 py-3 text-right">{c.payment_terms_days}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {/* Guest Detail Modal */}
      <Modal
        open={Boolean(selectedGuest)}
        onClose={() => setSelectedGuest(null)}
        title={`${selectedGuest?.first_name || ""} ${selectedGuest?.last_name || ""}`}
        subtitle={selectedGuest?.name_km || selectedGuest?.email || ""}
        size="lg"
      >
        {selectedGuest && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-3 rounded-xl border border-border bg-card-muted p-3.5 sm:grid-cols-4">
              <div><div className="text-muted">{tr("Phone")}</div><div className="tabular-nums font-semibold">{selectedGuest.phone_e164 || "—"}</div></div>
              <div><div className="text-muted">{tr("Nationality")}</div><div className="font-semibold">{selectedGuest.nationality || "—"}</div></div>
              <div><div className="text-muted">{tr("Stays")}</div><div className="tabular-nums font-semibold">{selectedGuest.history?.reservations_count ?? 0}</div></div>
              <div><div className="text-muted">{tr("Total Spend")}</div><div className="tabular-nums font-semibold text-primary">{formatUsd(selectedGuest.history?.total_spend)}</div></div>
            </div>

            <div>
              <h4 className="mb-2 font-semibold">{tr("Identification Documents (Encrypted at Rest)")}</h4>
              {(selectedGuest.identifications || []).length === 0 ? (
                <div className="text-muted">{tr("No ID documents recorded")}</div>
              ) : (
                selectedGuest.identifications.map((gi: any) => (
                  <div key={gi.id} className="flex items-center justify-between rounded-lg border border-border p-3">
                    <div>
                      <span className="font-semibold">{gi.id_type}</span> ·{" "}
                      <span className="tabular-nums font-mono">
                        {revealedIds[gi.id] ? revealedIds[gi.id] : gi.masked_number}
                      </span>
                      {gi.expiry_date && <span className="ml-2 text-muted">Exp: {formatDateDMY(gi.expiry_date)}</span>}
                    </div>
                    {can("guest_id", "view") && !revealedIds[gi.id] && (
                      <Button size="sm" variant="secondary" onClick={() => revealId(selectedGuest.id, gi.id)}>
                        <Eye className="h-3.5 w-3.5" />
                        {tr("Reveal (Audited)")}
                      </Button>
                    )}
                  </div>
                ))
              )}
            </div>

            <div>
              <h4 className="mb-2 font-semibold">{tr("Preferences & Notes")}</h4>
              <div className="flex flex-wrap gap-1.5">
                {(selectedGuest.preferences || []).map((p: any) => (
                  <Badge key={p.id} variant="info">{p.category}: {p.value}</Badge>
                ))}
              </div>
            </div>

            <div>
              <h4 className="mb-2 font-semibold">{tr("Reservation & Stay History")}</h4>
              <div className="space-y-1.5">
                {(selectedGuest.history?.reservations || []).map((r: any) => (
                  <div key={r.id} className="flex items-center justify-between rounded-lg border border-border px-3 py-2">
                    <span className="font-mono font-bold text-primary">{r.booking_ref}</span>
                    <span className="tabular-nums">{r.rooms?.[0] ? `${formatDateDMY(r.rooms[0].arrival)} → ${formatDateDMY(r.rooms[0].departure)}` : ""}</span>
                    <span className="tabular-nums font-semibold">{formatUsd(r.estimated_total)}</span>
                    <Badge variant="neutral">{r.status}</Badge>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* New Guest Modal */}
      <Modal open={newOpen} onClose={() => setNewOpen(false)} title="Create Guest Profile">
        <form onSubmit={handleCreateGuest} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>First Name</FieldLabel><Input required value={firstName} onChange={(e) => setFirstName(e.target.value)} /></div>
            <div><FieldLabel required>Last Name</FieldLabel><Input required value={lastName} onChange={(e) => setLastName(e.target.value)} /></div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel>Khmer Name (Optional)</FieldLabel><Input value={nameKm} onChange={(e) => setNameKm(e.target.value)} /></div>
            <div><FieldLabel>Nationality (ISO2)</FieldLabel><Input value={nationality} onChange={(e) => setNationality(e.target.value.toUpperCase())} maxLength={3} /></div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel>Phone (E.164)</FieldLabel><Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+85512345678" /></div>
            <div><FieldLabel>Email</FieldLabel><Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel>ID Type</FieldLabel>
              <Select
                value={idType}
                onChange={setIdType}
                options={[
                  { value: "PASSPORT", label: "Passport" },
                  { value: "NATIONAL_ID", label: "National ID" },
                  { value: "DRIVER_LICENSE", label: "Driver License" },
                ]}
              />
            </div>
            <div><FieldLabel>ID Number</FieldLabel><Input value={idNumber} onChange={(e) => setIdNumber(e.target.value)} /></div>
          </div>
          <div>
            <FieldLabel>Duplicate Override Reason (if duplicate detected)</FieldLabel>
            <Input value={dupOverride} onChange={(e) => setDupOverride(e.target.value)} placeholder="Leave blank unless overriding match" />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save Guest")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
