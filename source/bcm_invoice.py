"""Generate BCM's blank, A4, hand-completed invoice form.

No patient data or invoice numbers are stored in this template.
Run: python3 source/bcm_invoice.py
"""
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'bcm' / 'invoice' / 'BCM-Blank-Invoice-A4.pdf'
OUT.parent.mkdir(parents=True, exist_ok=True)
W, H = A4
NAVY = colors.HexColor('#16233F')
BRAND_BLUE = colors.HexColor('#0000EA')
ACCENT_RED = colors.HexColor('#E51C23')
PALE = colors.HexColor('#EEF2F6')
BLACK = colors.HexColor('#141A22')


def y(top_mm):
    return H - top_mm * mm


def label(c, x, top, text, size=9, font='Helvetica', color=BLACK):
    c.setFillColor(color)
    c.setFont(font, size)
    c.drawString(x * mm, y(top), text)


def center(c, x, top, text, size=9, font='Helvetica', color=BLACK):
    c.setFillColor(color)
    c.setFont(font, size)
    c.drawCentredString(x * mm, y(top), text)


def line(c, x1, t1, x2, t2, width=0.55, color=BLACK):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.line(x1 * mm, y(t1), x2 * mm, y(t2))


def box(c, x, top, width, height, fill=None, stroke=BLACK):
    c.setStrokeColor(stroke)
    c.setLineWidth(0.6)
    if fill is not None:
        c.setFillColor(fill)
    c.rect(x * mm, y(top + height), width * mm, height * mm,
           stroke=1, fill=1 if fill is not None else 0)


c = canvas.Canvas(str(OUT), pagesize=A4, pageCompression=1)
c.setTitle('Bactimed Community Medical Centre (BCM) - Blank Invoice')
c.setAuthor('Bactimed Community Medical Centre (BCM)')
c.setSubject('Blank invoice template for handwritten completion')

# Facility name and both addresses are taken from the supplied medical form.
# Retain the invoice's existing telephone numbers; the photograph lists a different first number.
center(c, 105, 14, 'BACTIMED COMMUNITY MEDICAL CENTRE (BCM)', 17, 'Helvetica-Bold', BRAND_BLUE)
center(c, 105, 20, 'Bussabala Village, Makindye Branch', 9.5, 'Helvetica')
center(c, 105, 25, 'Mabirizi Complex, L4, Rm 18 & 19, Kampala Branch', 9.5, 'Helvetica')
center(c, 105, 30, 'Tel: 0788 323 815  /  0754 132 715', 9.5, 'Helvetica')
line(c, 13, 35, 197, 35, 1, NAVY)

# Document number and date are intentionally blank.
label(c, 13, 46, 'No:', 9, 'Helvetica-Bold')
line(c, 20, 47, 62, 47)
center(c, 105, 47, 'INVOICE', 18, 'Helvetica-Bold', ACCENT_RED)
label(c, 146, 46, 'Date:', 9, 'Helvetica-Bold')
line(c, 157, 47, 197, 47)

# Patient details, matching the reference form.
box(c, 13, 52, 184, 40)
line(c, 50, 52, 50, 92)
for i, name in enumerate(('Patient Name', 'Address', 'Contact No.', 'Gender', 'Age')):
    if i:
        line(c, 13, 52 + i * 8, 197, 52 + i * 8, 0.4)
    label(c, 16, 57.5 + i * 8, name, 9, 'Helvetica-Bold')

# Item table: generous blank lines for handwritten entries.
top, header, row_h, rows = 98, 8, 7.2, 17
bottom = top + header + row_h * rows
box(c, 13, top, 184, bottom - top)
# A lightly shaded header keeps the form legible on a black-and-white printer.
c.setFillColor(PALE)
c.rect(13 * mm, y(top + header), 184 * mm, header * mm, stroke=0, fill=1)
box(c, 13, top, 184, bottom - top)
line(c, 13, top + header, 197, top + header, 0.7)
for x in (24, 115, 132, 163):
    line(c, x, top, x, bottom, 0.5)
for i in range(1, rows):
    line(c, 13, top + header + i * row_h, 197, top + header + i * row_h, 0.35)
for x, text in ((18.5, 'SR'), (69.5, 'DESCRIPTION'), (123.5, 'QTY'),
                (147.5, 'PRICE'), (180, 'AMOUNT')):
    center(c, x, top + 5.5, text, 8.5, 'Helvetica-Bold', NAVY)

# The example includes payment and balance; all figures remain blank here.
summary_top = bottom
for i, text in enumerate(('TOTAL AMOUNT', 'AMOUNT PAID', 'BALANCE')):
    row_top = summary_top + i * 6.5
    box(c, 132, row_top, 65, 6.5)
    line(c, 163, row_top, 163, row_top + 6.5)
    center(c, 147.5, row_top + 4.4, text, 7.5, 'Helvetica-Bold')

label(c, 13, 257, 'Total amount in words:', 9, 'Helvetica-Bold')
line(c, 52, 258, 197, 258, 0.5)
label(c, 13, 271, 'Prepared by:', 9, 'Helvetica-Bold')
line(c, 38, 272, 95, 272, 0.5)
label(c, 107, 271, 'Designated by:', 9, 'Helvetica-Bold')
line(c, 135, 272, 197, 272, 0.5)
label(c, 13, 282, 'PATIENT ACKNOWLEDGEMENT', 8.5, 'Helvetica-Bold', NAVY)
label(c, 62, 282, 'I acknowledge receipt of this invoice.', 8.5)
label(c, 13, 291, 'Patient signature / thumbprint:', 8, 'Helvetica-Bold')
line(c, 54, 292, 130, 292, 0.5)
label(c, 145, 291, 'Date:', 8, 'Helvetica-Bold')
line(c, 155, 292, 197, 292, 0.5)
c.showPage()
c.save()
print(OUT)

# Matching blank receipt with the same facility identity, navy and pale-blue accents.
RECEIPT = ROOT / 'bcm' / 'invoice' / 'BCM-Blank-Receipt-A4.pdf'
r = canvas.Canvas(str(RECEIPT), pagesize=A4, pageCompression=1)
r.setTitle('Bactimed Community Medical Centre (BCM) - Blank Receipt')
r.setAuthor('Bactimed Community Medical Centre (BCM)')
r.setSubject('Blank receipt template with patient acknowledgement')
center(r, 105, 14, 'BACTIMED COMMUNITY MEDICAL CENTRE (BCM)', 17, 'Helvetica-Bold', BRAND_BLUE)
center(r, 105, 20, 'Bussabala Village, Makindye Branch', 9.5, 'Helvetica')
center(r, 105, 25, 'Mabirizi Complex, L4, Rm 18 & 19, Kampala Branch', 9.5, 'Helvetica')
center(r, 105, 30, 'Tel: 0788 323 815  /  0754 132 715', 9.5, 'Helvetica')
line(r, 13, 35, 197, 35, 1, NAVY)

label(r, 13, 46, 'Receipt No:', 9, 'Helvetica-Bold')
line(r, 33, 47, 75, 47)
center(r, 105, 47, 'RECEIPT', 18, 'Helvetica-Bold', ACCENT_RED)
label(r, 146, 46, 'Date:', 9, 'Helvetica-Bold')
line(r, 157, 47, 197, 47)

# Patient identity and cross-reference to the related invoice.
box(r, 13, 53, 184, 32)
line(r, 50, 53, 50, 85)
for i, name in enumerate(('Patient Name', 'Address', 'Contact No.', 'Invoice No.')):
    if i:
        line(r, 13, 53 + i * 8, 197, 53 + i * 8, 0.4)
    label(r, 16, 58.5 + i * 8, name, 9, 'Helvetica-Bold')

# Receipt itemization: description, quantity and amount paid per item.
top, hdr, row_h, rows = 91, 8, 8, 10
bottom = top + hdr + row_h * rows
box(r, 13, top, 184, bottom - top)
r.setFillColor(PALE)
r.rect(13 * mm, y(top + hdr), 184 * mm, hdr * mm, stroke=0, fill=1)
box(r, 13, top, 184, bottom - top)
line(r, 13, top + hdr, 197, top + hdr, 0.7)
for x in (24, 132, 155):
    line(r, x, top, x, bottom, 0.5)
for i in range(1, rows):
    line(r, 13, top + hdr + i * row_h, 197, top + hdr + i * row_h, 0.35)
for x, text in ((18.5, 'SR'), (78, 'DESCRIPTION'), (143.5, 'QTY'), (176, 'AMOUNT')):
    center(r, x, top + 5.5, text, 8.5, 'Helvetica-Bold', NAVY)

# Payment summary blanks allow full or partial payment receipts.
summary_top = bottom + 3
for i, text in enumerate(('INVOICE TOTAL', 'AMOUNT RECEIVED', 'BALANCE DUE')):
    row_top = summary_top + i * 6.5
    box(r, 126, row_top, 71, 6.5)
    line(r, 162, row_top, 162, row_top + 6.5)
    center(r, 144, row_top + 4.4, text, 7.3, 'Helvetica-Bold')
label(r, 13, 195, 'Payment method:', 9, 'Helvetica-Bold')
label(r, 44, 195, 'Cash  [  ]    Mobile money  [  ]    Bank  [  ]    Other  [  ]', 8.5)
label(r, 13, 207, 'Amount in words:', 9, 'Helvetica-Bold')
line(r, 43, 208, 197, 208, 0.5)

# Patient confirmation area, explicitly linked to both documents.
box(r, 13, 220, 184, 43, fill=colors.white, stroke=NAVY)
r.setFillColor(NAVY)
r.rect(13 * mm, y(228), 184 * mm, 8 * mm, stroke=0, fill=1)
label(r, 17, 225, 'PATIENT ACKNOWLEDGEMENT', 9, 'Helvetica-Bold', colors.white)
label(r, 17, 235, 'I acknowledge receipt of this receipt and the related invoice, and confirm', 8.5)
label(r, 17, 241, 'the payment details recorded above.', 8.5)
label(r, 17, 254, 'Patient signature / thumbprint:', 8, 'Helvetica-Bold')
line(r, 58, 255, 139, 255, 0.5)
label(r, 151, 254, 'Date:', 8, 'Helvetica-Bold')
line(r, 161, 255, 193, 255, 0.5)
label(r, 13, 277, 'Received by:', 9, 'Helvetica-Bold')
line(r, 36, 278, 112, 278, 0.5)
label(r, 126, 277, 'Authorized signature:', 9, 'Helvetica-Bold')
line(r, 161, 278, 197, 278, 0.5)
r.showPage()
r.save()
print(RECEIPT)
