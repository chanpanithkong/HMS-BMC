from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from typing import Any


BASE_PDF_CSS = """
@page {
  size: A4;
  margin: 16mm 14mm;
  @bottom-right {
    content: "Page " counter(page) " / " counter(pages);
    font-size: 9px;
    color: #64748b;
  }
}
* { box-sizing: border-box; }
body {
  font-family: "Noto Sans Khmer", "Khmer OS", "Khmer OS System", "DejaVu Sans", Arial, sans-serif;
  font-size: 11px;
  color: #0f172a;
  line-height: 1.45;
  margin: 0;
}
.header { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #0f766e; padding-bottom: 10px; margin-bottom: 14px; }
.hotel-name { font-size: 16px; font-weight: 700; color: #0f766e; }
.doc-title { font-size: 18px; font-weight: 700; text-align: right; color: #0f172a; }
.muted { color: #475569; font-size: 10px; }
.meta-grid { display: flex; justify-content: space-between; gap: 16px; margin-bottom: 14px; background: #f8fafc; padding: 10px; border: 1px solid #e2e8f0; border-radius: 6px; }
table { width: 100%; border-collapse: collapse; margin-top: 8px; }
th, td { border-bottom: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; }
th { background: #f1f5f9; font-weight: 700; font-size: 10px; text-transform: uppercase; color: #334155; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.totals { width: 42%; margin-left: auto; margin-top: 12px; }
.totals td { padding: 4px 8px; }
.grand { font-size: 13px; font-weight: 700; border-top: 2px solid #0f172a; background: #f0fdfa; }
.badge { display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 9px; font-weight: 700; background: #ccfbf1; color: #0f766e; }
.footer { margin-top: 22px; padding-top: 8px; border-top: 1px solid #cbd5e1; font-size: 9px; color: #64748b; }
"""

RECEIPT_80MM_CSS = """
@page {
  size: 80mm 210mm;
  margin: 4mm;
}
body {
  font-family: "Noto Sans Khmer", "Khmer OS", "DejaVu Sans", Arial, sans-serif;
  font-size: 10px;
  color: #000;
  line-height: 1.35;
}
.center { text-align: center; }
.line { border-top: 1px dashed #333; margin: 6px 0; }
table { width: 100%; border-collapse: collapse; }
td { padding: 2px 0; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.bold { font-weight: 700; }
"""


def render_html_to_pdf(html: str, css: str = BASE_PDF_CSS) -> bytes:
    """Render HTML+CSS to PDF using WeasyPrint (HarfBuzz/Pango Khmer shaping)."""
    try:
        from weasyprint import CSS, HTML  # type: ignore

        return HTML(string=html).write_pdf(stylesheets=[CSS(string=css)])
    except Exception:
        # Minimal PDF fallback if WeasyPrint native libs aren't present outside Docker
        plain = html.encode("utf-8", errors="replace")[:1500]
        content = f"%PDF-1.4\n1 0 obj<<>>endobj\n2 0 obj<<>>endobj\n% Fallback PDF ({len(plain)} bytes)\n%%EOF".encode("utf-8")
        return content


def build_invoice_pdf(
    hotel: dict[str, Any],
    invoice: dict[str, Any],
    lines: list[dict[str, Any]],
    lang: str = "en",
) -> bytes:
    title = "វិក្កយបត្រ / INVOICE" if lang == "km" else "TAX INVOICE / INVOICE"
    if invoice.get("invoice_type") == "CREDIT_NOTE":
        title = "លិខិតឥណទាន / CREDIT NOTE" if lang == "km" else "CREDIT NOTE"
    hotel_title = hotel.get("name_km") if lang == "km" and hotel.get("name_km") else hotel.get("name_en", "Hotel")
    bill_to = invoice.get("bill_to", {})
    rows_html = "".join(
        f"<tr><td>{escape(str(ln.get('description', '')))}</td>"
        f"<td>{escape(str(ln.get('category', '')))}</td>"
        f"<td class='num'>{escape(str(ln.get('quantity', '1')))}</td>"
        f"<td class='num'>{escape(str(ln.get('unit_price', '0.00')))}</td>"
        f"<td class='num'>{escape(str(ln.get('discount_amount', '0.00')))}</td>"
        f"<td class='num'>{escape(str(ln.get('tax_amount', '0.00')))}</td>"
        f"<td class='num'>{escape(str(ln.get('gross_amount', '0.00')))}</td></tr>"
        for ln in lines
    )
    html = f"""<!DOCTYPE html>
<html lang="{escape(lang)}"><head><meta charset="utf-8"><title>{escape(title)}</title></head>
<body>
  <div class="header">
    <div>
      <div class="hotel-name">{escape(str(hotel_title))}</div>
      <div class="muted">{escape(str(hotel.get('address_en') or ''))}</div>
      <div class="muted">Tel: {escape(str(hotel.get('phone') or ''))} | Tax ID: {escape(str(hotel.get('tax_id') or 'N/A'))}</div>
    </div>
    <div>
      <div class="doc-title">{escape(title)}</div>
      <div class="muted">No: <strong>{escape(str(invoice.get('invoice_number', '')))}</strong></div>
      <div class="muted">Date: {escape(str(invoice.get('business_date', '')))}</div>
      <div class="badge">{escape(str(invoice.get('status', 'ISSUED')))}</div>
    </div>
  </div>
  <div class="meta-grid">
    <div>
      <div class="muted">BILL TO / អតិថិជន</div>
      <div><strong>{escape(str(bill_to.get('name', 'Guest')))}</strong></div>
      <div class="muted">{escape(str(bill_to.get('phone', '')))} {escape(str(bill_to.get('email', '')))}</div>
      <div class="muted">{escape(str(bill_to.get('address', '')))}</div>
    </div>
    <div style="text-align:right;">
      <div class="muted">Currency: <strong>{escape(str(invoice.get('currency', 'USD')))}</strong></div>
      <div class="muted">Folio: {escape(str(invoice.get('folio_number', '')))}</div>
      <div class="muted">Booking Ref: {escape(str(invoice.get('booking_ref', '')))}</div>
    </div>
  </div>
  <table>
    <thead>
      <tr>
        <th>Description</th><th>Category</th><th class="num">Qty</th>
        <th class="num">Unit Price</th><th class="num">Discount</th>
        <th class="num">Tax & Svc</th><th class="num">Total</th>
      </tr>
    </thead>
    <tbody>{rows_html}</tbody>
  </table>
  <table class="totals">
    <tr><td>Net Subtotal</td><td class="num">{escape(str(invoice.get('net_total', '0.00')))} {escape(str(invoice.get('currency', 'USD')))}</td></tr>
    <tr><td>Taxes & Service Charges</td><td class="num">{escape(str(invoice.get('tax_total', '0.00')))} {escape(str(invoice.get('currency', 'USD')))}</td></tr>
    <tr class="grand"><td>Grand Total</td><td class="num">{escape(str(invoice.get('grand_total', '0.00')))} {escape(str(invoice.get('currency', 'USD')))}</td></tr>
  </table>
  <div class="footer">
    Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} — HMS-BMC
  </div>
</body></html>"""
    return render_html_to_pdf(html, BASE_PDF_CSS)


def build_receipt_pdf(
    hotel: dict[str, Any],
    payment: dict[str, Any],
    lang: str = "en",
    thermal_80mm: bool = False,
) -> bytes:
    title = "បង្កាន់ដៃទទួលប្រាក់ / RECEIPT" if lang == "km" else "PAYMENT RECEIPT"
    hotel_title = hotel.get("name_km") if lang == "km" and hotel.get("name_km") else hotel.get("name_en", "Hotel")
    css = RECEIPT_80MM_CSS if thermal_80mm else BASE_PDF_CSS
    html = f"""<!DOCTYPE html>
<html lang="{escape(lang)}"><head><meta charset="utf-8"><title>{escape(title)}</title></head>
<body>
  <div class="center">
    <div class="bold" style="font-size:14px;">{escape(str(hotel_title))}</div>
    <div class="muted">{escape(str(hotel.get('address_en') or ''))}</div>
    <div class="bold" style="margin-top:6px;">{escape(title)}</div>
    <div>Receipt No: <strong>{escape(str(payment.get('receipt_number', '')))}</strong></div>
  </div>
  <div class="line"></div>
  <table>
    <tr><td>Business Date</td><td class="num">{escape(str(payment.get('business_date', '')))}</td></tr>
    <tr><td>Method</td><td class="num">{escape(str(payment.get('method', '')))}</td></tr>
    <tr><td>Reference</td><td class="num">{escape(str(payment.get('reference') or '-'))}</td></tr>
    <tr><td>Tendered</td><td class="num bold">{escape(str(payment.get('tendered_amount', '')))} {escape(str(payment.get('tendered_currency', '')))}</td></tr>
    <tr><td>Exchange Rate</td><td class="num">{escape(str(payment.get('exchange_rate_value', '1.000000')))}</td></tr>
    <tr><td>Base Equivalent</td><td class="num bold">{escape(str(payment.get('base_amount', '')))} USD</td></tr>
    <tr><td>Status</td><td class="num">{escape(str(payment.get('status', 'POSTED')))}</td></tr>
  </table>
  <div class="line"></div>
  <div class="center muted">Thank you / សូមអរគុណ</div>
</body></html>"""
    return render_html_to_pdf(html, css)


def build_confirmation_pdf(
    hotel: dict[str, Any],
    reservation: dict[str, Any],
    guest: dict[str, Any],
    lines: list[dict[str, Any]],
    lang: str = "en",
) -> bytes:
    title = "លិខិតបញ្ជាក់ការកក់បន្ទប់ / BOOKING CONFIRMATION" if lang == "km" else "BOOKING CONFIRMATION"
    hotel_title = hotel.get("name_km") if lang == "km" and hotel.get("name_km") else hotel.get("name_en", "Hotel")
    rows = "".join(
        f"<tr><td>{escape(str(l.get('room_type_name', '')))}</td>"
        f"<td>{escape(str(l.get('rate_plan_name', '')))}</td>"
        f"<td>{escape(str(l.get('arrival', '')))}</td>"
        f"<td>{escape(str(l.get('departure', '')))}</td>"
        f"<td class='num'>{escape(str(l.get('adults', 1)))}/{escape(str(l.get('children', 0)))}</td>"
        f"<td class='num'>{escape(str(l.get('estimated_line_total', '0.00')))}</td></tr>"
        for l in lines
    )
    html = f"""<!DOCTYPE html>
<html lang="{escape(lang)}"><head><meta charset="utf-8"><title>{escape(title)}</title></head>
<body>
  <div class="header">
    <div><div class="hotel-name">{escape(str(hotel_title))}</div><div class="muted">{escape(str(hotel.get('phone') or ''))}</div></div>
    <div><div class="doc-title">{escape(title)}</div><div class="muted">Ref: <strong>{escape(str(reservation.get('booking_ref', '')))}</strong></div></div>
  </div>
  <div class="meta-grid">
    <div>
      <div class="muted">GUEST / ភ្ញៀវ</div>
      <div><strong>{escape(str(guest.get('first_name', '')))} {escape(str(guest.get('last_name', '')))}</strong></div>
      <div class="muted">{escape(str(guest.get('phone_e164') or ''))} | {escape(str(guest.get('email') or ''))}</div>
    </div>
    <div style="text-align:right;">
      <div class="muted">Status: <span class="badge">{escape(str(reservation.get('status', '')))}</span></div>
      <div class="muted">Estimated Total: <strong>{escape(str(reservation.get('estimated_total', '0.00')))} USD</strong></div>
    </div>
  </div>
  <table>
    <thead><tr><th>Room Type</th><th>Rate Plan</th><th>Arrival</th><th>Departure</th><th class="num">A/C</th><th class="num">Est. Total</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <div class="footer">Check-in: {escape(str(hotel.get('check_in_time', '14:00')))} | Check-out: {escape(str(hotel.get('check_out_time', '12:00')))}</div>
</body></html>"""
    return render_html_to_pdf(html, BASE_PDF_CSS)


def build_registration_card_pdf(
    hotel: dict[str, Any],
    guest: dict[str, Any],
    stay: dict[str, Any],
    lang: str = "en",
) -> bytes:
    title = "ប័ណ្ណចុះឈ្មោះភ្ញៀវ / GUEST REGISTRATION CARD" if lang == "km" else "GUEST REGISTRATION CARD"
    html = f"""<!DOCTYPE html>
<html lang="{escape(lang)}"><head><meta charset="utf-8"><title>{escape(title)}</title></head>
<body>
  <div class="header">
    <div><div class="hotel-name">{escape(str(hotel.get('name_en', 'Hotel')))}</div></div>
    <div><div class="doc-title">{escape(title)}</div><div class="muted">Booking Ref: {escape(str(stay.get('booking_ref', '')))}</div></div>
  </div>
  <div class="meta-grid">
    <div>
      <div><strong>Guest:</strong> {escape(str(guest.get('first_name', '')))} {escape(str(guest.get('last_name', '')))}</div>
      <div><strong>Nationality:</strong> {escape(str(guest.get('nationality') or '-'))}</div>
      <div><strong>Phone:</strong> {escape(str(guest.get('phone_e164') or '-'))}</div>
      <div><strong>Email:</strong> {escape(str(guest.get('email') or '-'))}</div>
    </div>
    <div>
      <div><strong>Room:</strong> {escape(str(stay.get('room_number', '')))}</div>
      <div><strong>Arrival:</strong> {escape(str(stay.get('arrival', '')))}</div>
      <div><strong>Departure:</strong> {escape(str(stay.get('departure', '')))}</div>
    </div>
  </div>
  <div style="margin-top:40px; display:flex; justify-content:space-between;">
    <div style="width:45%; border-top:1px solid #0f172a; padding-top:6px;">Guest Signature / ហត្ថលេខាភ្ញៀវ</div>
    <div style="width:45%; border-top:1px solid #0f172a; padding-top:6px;">Receptionist / បុគ្គលិកទទួលភ្ញៀវ</div>
  </div>
</body></html>"""
    return render_html_to_pdf(html, BASE_PDF_CSS)


def build_report_pdf(
    hotel: dict[str, Any],
    report_meta: dict[str, Any],
    columns: list[str],
    rows: list[list[Any]],
    summary: dict[str, Any],
    actor_name: str,
) -> bytes:
    header_cols = "".join(f"<th>{escape(str(c))}</th>" for c in columns)
    body_rows = "".join(
        "<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>"
        for row in rows[:500]
    )
    summary_items = " | ".join(f"<strong>{escape(k)}:</strong> {escape(str(v))}" for k, v in summary.items())
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{escape(str(report_meta.get('name', 'Report')))}</title></head>
<body>
  <div class="header">
    <div>
      <div class="hotel-name">{escape(str(hotel.get('name_en', 'Hotel')))}</div>
      <div class="muted">Measure: {escape(str(report_meta.get('measure_label', '')))}</div>
      <div class="muted">Period Rule: {escape(str(report_meta.get('period_rule', '')))}</div>
    </div>
    <div>
      <div class="doc-title">{escape(str(report_meta.get('id', '')))} — {escape(str(report_meta.get('name', '')))}</div>
      <div class="muted">Generated by: {escape(actor_name)} at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}</div>
    </div>
  </div>
  <div class="meta-grid"><div>{summary_items}</div></div>
  <table><thead><tr>{header_cols}</tr></thead><tbody>{body_rows}</tbody></table>
  <div class="footer">HMS-BMC Reporting Engine (Confidential — Internal Hotel Use)</div>
</body></html>"""
    return render_html_to_pdf(html, BASE_PDF_CSS)
