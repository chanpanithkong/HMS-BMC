"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { CalendarCheck, CheckCircle2, Globe, Hotel, Search } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { AlertBanner, Badge, Button, FieldLabel, Input, Section } from "@/components/ui";
import { apiFetch, formatUsd } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function GuestPortalPage() {
  const { locale, setLocale } = useAuth();
  const [arrival, setArrival] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 3);
    return d.toISOString().slice(0, 10);
  });
  const [departure, setDeparture] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 5);
    return d.toISOString().slice(0, 10);
  });
  const [adults, setAdults] = useState("2");
  const [availData, setAvailData] = useState<any>(null);
  const [bookingForm, setBookingForm] = useState<{ rt: any; plan: any } | null>(null);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [confirmation, setConfirmation] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  const searchRooms = useCallback(async () => {
    setErr(null);
    try {
      const res = await apiFetch(`/portal/availability?arrival=${arrival}&departure=${departure}&adults=${adults}`);
      setAvailData(res);
    } catch (e: any) {
      setErr(e?.message || "Availability search failed");
    }
  }, [arrival, departure, adults]);

  useEffect(() => {
    searchRooms();
  }, [searchRooms]);

  const submitBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bookingForm) return;
    setErr(null);
    try {
      const res = await apiFetch("/portal/reservations", {
        method: "POST",
        body: JSON.stringify({
          room_type_id: bookingForm.rt.room_type_id,
          rate_plan_id: bookingForm.plan.rate_plan_id,
          arrival,
          departure,
          adults: Number(adults),
          children: 0,
          first_name: firstName,
          last_name: lastName,
          email,
          phone_e164: phone || null,
          require_prepayment: false,
        }),
      });
      setConfirmation(res);
      setBookingForm(null);
    } catch (e: any) {
      setErr(e?.message || "Could not complete online reservation");
    }
  };

  return (
    <div className="min-h-screen bg-bg text-foreground">
      <header className="border-b border-border bg-card px-6 py-4">
        <div className="mx-auto flex max-w-5xl items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-primary-foreground">
              <Hotel className="h-5 w-5" />
            </div>
            <div>
              <div className="khmer-safe text-base font-bold">
                {locale === "km" && availData?.hotel?.name_km ? availData.hotel.name_km : availData?.hotel?.name_en || "Angkor Heritage Boutique Hotel"}
              </div>
              <div className="khmer-safe text-xs text-muted">{tr("Online Guest Booking Portal")}</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setLocale(locale === "en" ? "km" : "en")}
              className="khmer-safe inline-flex items-center gap-1 rounded-lg border border-border px-2.5 py-1 text-xs font-semibold"
            >
              <Globe className="h-3.5 w-3.5" /> {locale === "en" ? "ខ្មែរ" : "EN"}
            </button>
            <Link href="/login" className="text-xs font-semibold text-primary hover:underline">
              {tr("Staff Sign In")}
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 p-6">
        <Section title="Check Room Availability" description="Real-time inventory directly from our property PMS">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
            <div><FieldLabel>Check-in</FieldLabel><Input type="date" value={arrival} onChange={(e) => setArrival(e.target.value)} /></div>
            <div><FieldLabel>Check-out</FieldLabel><Input type="date" value={departure} onChange={(e) => setDeparture(e.target.value)} /></div>
            <div><FieldLabel>Adults</FieldLabel><Input type="number" min={1} value={adults} onChange={(e) => setAdults(e.target.value)} /></div>
            <div className="flex items-end">
              <Button onClick={searchRooms} className="w-full"><Search className="h-4 w-4" /> {tr("Search Rooms")}</Button>
            </div>
          </div>
        </Section>

        {err && <AlertBanner variant="danger">{err}</AlertBanner>}

        {confirmation && (
          <AlertBanner variant="success">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4" />
              <span>
                {tr("Reservation Confirmed!")} Reference: <strong className="font-mono">{confirmation.booking_ref}</strong> · Total: {formatUsd(confirmation.estimated_total)}
              </span>
            </div>
          </AlertBanner>
        )}

        {bookingForm && (
          <Section title={`Complete Reservation: ${bookingForm.rt.name_en}`} description={`${bookingForm.plan.name_en} · ${formatUsd(bookingForm.plan.total)}`}>
            <form onSubmit={submitBooking} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div><FieldLabel required>First Name</FieldLabel><Input required value={firstName} onChange={(e) => setFirstName(e.target.value)} /></div>
              <div><FieldLabel required>Last Name</FieldLabel><Input required value={lastName} onChange={(e) => setLastName(e.target.value)} /></div>
              <div><FieldLabel required>Email</FieldLabel><Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></div>
              <div><FieldLabel>Phone</FieldLabel><Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+855..." /></div>
              <div className="sm:col-span-2 flex justify-end gap-2">
                <Button type="button" variant="secondary" onClick={() => setBookingForm(null)}>{tr("Cancel")}</Button>
                <Button type="submit"><CalendarCheck className="h-4 w-4" /> {tr("Confirm Online Booking")}</Button>
              </div>
            </form>
          </Section>
        )}

        <div className="grid grid-cols-1 gap-4">
          {(availData?.room_types || []).map((rt: any) => (
            <div key={rt.room_type_id} className="rounded-xl border border-border bg-card p-5 shadow-xs">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="khmer-safe text-base font-bold">
                      {locale === "km" && rt.name_km ? rt.name_km : rt.name_en}
                    </h3>
                    <Badge variant="success">{rt.available_count} {tr("available")}</Badge>
                  </div>
                  <p className="khmer-safe mt-1 text-xs text-muted">
                    {locale === "km" && rt.description_km ? rt.description_km : rt.description_en}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {(rt.rate_plans || []).map((pl: any) => (
                    <div key={pl.rate_plan_id} className="flex items-center gap-3 rounded-xl border border-border bg-card-muted px-3.5 py-2">
                      <div className="text-xs">
                        <div className="khmer-safe font-semibold">{locale === "km" && pl.name_km ? pl.name_km : pl.name_en}</div>
                        <div className="tabular-nums font-bold text-primary">{formatUsd(pl.total)}</div>
                      </div>
                      <Button size="sm" onClick={() => setBookingForm({ rt, plan: pl })}>{tr("Book")}</Button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
