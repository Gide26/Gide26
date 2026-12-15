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
c.setTitle('BCM Medical Centre - Blank Invoice')
c.setAuthor('BCM Medical Centre')
c.setSubject('Blank invoice template for handwritten completion')

# Facility header: the branch name and phone numbers are from the clinic's artwork.
center(c, 105, 18, 'BCM MEDICAL CENTRE', 20, 'Helvetica-Bold', NAVY)
center(c, 105, 25, 'BUSSABALA', 10, 'Helvetica-Bold', NAVY)
center(c, 105, 31, 'Tel: 0788 323 815  /  0754 132 715', 10, 'Helvetica')
line(c, 13, 35, 197, 35, 1, NAVY)

# Document number and date are intentionally blank.
label(c, 13, 46, 'No:', 9, 'Helvetica-Bold')
line(c, 20, 47, 62, 47)
center(c, 105, 47, 'INVOICE', 18, 'Helvetica-Bold', NAVY)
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
c.showPage()
c.save()
print(OUT)
