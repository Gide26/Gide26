"""Build the BCM red/blue sticker revision from the approved door services.

Run from the repository root:
    python3 source/bcm_redblue_doors.py

Finished trim sizes follow the client's per-panel measurements. Print PDFs carry
10 mm bleed plus a 20 mm slug; confirm those production allowances with the
printer/installer before cutting.
"""
from __future__ import annotations
import os, sys, math, shutil, zipfile, hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import numpy as np
import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib import colors

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "source"))
import bcm_doors as old
import cp_photos as P
import bcm_brand as BRAND

OUT = ROOT / "bcm" / "red-blue"
ART = OUT / "print"
PREV = OUT / "previews"
DOCS = OUT / "schedules"
CACHE = ROOT / "source" / ".work" / "bcm_redblue_photos"
BLUE = colors.HexColor("#16457D")
RED = colors.HexColor("#C02125")
PALE = colors.HexColor("#A3D4E2")
LIGHT = colors.HexColor("#F3F4F6")
WHITE = colors.white
INK = colors.HexColor("#18233B")
BLEED = 10.0
SLUG = 20.0

# Match the colors in the user's supplied invoice reference.
# Photo files are the same approved subjects used in the existing BCM doors.
for key, fname in old.EDITS.items():
    if key in P.PHOTOS:
        P.PHOTOS[key]["src"] = os.path.join("edited", fname)
        P.PHOTOS[key]["px"] = Image.open(ROOT / "assets" / "photos" / "edited" / fname).size
# Door 4 AI imagery was explicitly approved for its original door panels.
# Add records here for use in the new colorway without claiming stock licensing.
P.PHOTOS.update({
    "ai_orthopaedics": {"asset": "AI-01", "src": "ai-orthopaedics.jpg", "id": "AI",
        "creator": "AI-generated", "px": (768, 1376), "title": "Fictional knee examination",
        "use": "Orthopaedics", "ai_generated": True},
    "ai_family_planning": {"asset": "AI-03", "src": "ai-family-planning.jpg", "id": "AI",
        "creator": "AI-generated", "px": (768, 1376), "title": "Fictional family planning consultation",
        "use": "Family planning", "ai_generated": True},
    "ai_csection": {"asset": "AI-04", "src": "ai-c-section.jpg", "id": "AI",
        "creator": "AI-generated", "px": Image.open(ROOT / "assets" / "photos" / "ai-c-section.jpg").size,
        "title": "Fictional C-section delivery scene", "use": "C-section deliveries",
        "ai_generated": True},
})
P.CACHE_DIR = str(CACHE)

# Client-approved reduction for doors 1 and 2: two panels at each measured size.
# The existing order and service photographs are retained for the chosen first four.
DOORS = [
    {"n": 1, "film": "ONE-WAY VISION FILM", "panels": [
        ("HIV CARE", "hiv", 35.0, 39.4),
        ("PHARMACY", "tablets_hands", 32.3, 38.2),
        ("MALARIA", "malaria", 35.0, 39.4),
        ("CBC", "cbc", 32.3, 38.2),
    ]},
    {"n": 2, "film": "ONE-WAY VISION FILM", "panels": [
        ("WELCOME", "reception", 35.0, 39.5),
        ("SURGERIES", "surgery", 32.5, 38.2),
        ("OBS & GYN", "antenatal_consult", 35.0, 39.5),
        ("GENERAL OUTPATIENT", "consult_bp", 32.5, 38.2),
    ]},
    {"n": 3, "film": "OPAQUE WHITE VINYL", "panels": [
        ("ANTENATAL & POSTNATAL", "scan_obgyn", 20.0, 39.5),
        ("EYE SERVICES", "eye_exam", 18.0, 38.5),
        ("PAEDIATRICS", "paeds", 18.0, 38.5),
        ("C-SECTION", "ai_csection", 20.0, 39.5),
        ("ULTRASOUND", "scan_room", 18.0, 38.5),
        ("ENT", "ent_exam", 20.0, 39.0),
        ("INPATIENT CARE", "ward", 18.0, 38.5),
        ("OUR SERVICES", None, 20.0, 39.0),
    ]},
    {"n": 4, "film": "ONE-WAY VISION FILM", "panels": [
        ("PHARMACY", "pharmacy_counter", 20.0, 39.5),
        ("LABORATORY", "lab_scientist", 18.0, 38.5),
        ("ORTHOPAEDICS", "ai_orthopaedics", 18.0, 38.5),
        ("ULTRASOUND", "ultrasound", 20.0, 39.5),
        ("FAMILY PLANNING", "ai_family_planning", 18.0, 38.5),
        ("CBC", "cbc_rack_2", 20.0, 39.0),
        ("OPEN 24 HOURS", None, 18.0, 38.5),
        ("OUR SERVICES", None, 20.0, 39.0),
    ]},
]

SUB = dict(old.SUB)
SUB.update({"WELCOME": "OPEN 24 HOURS", "OUR SERVICES": "SERVICES OFFERED",
            "SURGERIES": "MAJOR SURGERIES · MINOR SURGERIES · C-SECTION DELIVERIES",
            "C-SECTION": "DELIVERIES"})
PHOTO_FOCUS = {
    "hiv": (0.50, 0.42), "tablets_hands": (0.50, 0.48), "malaria": (0.50, 0.55),
    "cbc": (0.50, 0.45), "reception": (0.52, 0.26), "surgery": (0.48, 0.58),
    "antenatal_consult": (0.50, 0.45), "consult_bp": (0.52, 0.40),
    "scan_obgyn": (0.46, 0.50), "eye_exam": (0.72, 0.45), "paeds": (0.52, 0.42),
    "surgery_tools": (0.50, 0.50), "scan_room": (0.95, 0.85), "ent_exam": (0.50, 0.50),
    "ward": (0.00, 0.55), "pharmacy_counter": (0.44, 0.46),
    "lab_scientist": (0.46, 0.46), "ai_orthopaedics": (0.50, 0.50),
    "ultrasound": (0.44, 0.72), "ai_family_planning": (0.50, 0.50),
    "ai_csection": (0.50, 0.50), "cbc_rack_2": (0.46, 0.50),
}
FIT = {"ai_orthopaedics", "ai_family_planning", "ai_csection"}


def rgb(c):
    return tuple(round(v * 255) for v in c.rgb())


def text_width(text, font, tracking=0):
    return font.stringWidth(text) + max(0, len(text) - 1) * tracking


def wrap_fit(text, max_width, cap, weight="Manrope-800", tracking=0):
    """Return 1–2 balanced lines and a cap height that fits the panel."""
    BRAND.register_fonts()
    words = text.split()
    for size in [cap - i * 0.5 for i in range(max(1, int((cap - 6) / 0.5) + 1))]:
        font = BRAND.font_for(size, "Manrope")
        from reportlab.pdfbase import pdfmetrics
        if pdfmetrics.stringWidth(text, weight, font) + tracking * (len(text) - 1) <= max_width * mm:
            return [text], size
        best = None
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            wa = pdfmetrics.stringWidth(a, weight, font) + tracking * (len(a) - 1)
            wb = pdfmetrics.stringWidth(b, weight, font) + tracking * (len(b) - 1)
            if max(wa, wb) <= max_width * mm:
                score = max(wa, wb)
                if best is None or score < best[0]:
                    best = (score, [a, b])
        if best:
            return best[1], size
    return [text], 6.0


def contain_scene(key, w_mm, h_mm):
    """Whole-frame image with a soft blurred fill, no stretching/cropping."""
    src = Image.open(ROOT / "assets" / "photos" / P.PHOTOS[key]["src"]).convert("RGB")
    src = P.grade(src)
    target = (max(500, int(w_mm * 3.6)), max(600, int(h_mm * 3.6)))
    from PIL import ImageFilter, ImageOps
    bg = ImageOps.fit(src, target, method=Image.Resampling.LANCZOS).filter(
        ImageFilter.GaussianBlur(max(16, target[1] // 28)))
    scale = min(target[0] / src.width, target[1] / src.height)
    fg = src.resize((int(src.width * scale), int(src.height * scale)), Image.Resampling.LANCZOS)
    bg.paste(fg, ((target[0] - fg.width) // 2, (target[1] - fg.height) // 2))
    os.makedirs(CACHE, exist_ok=True)
    out = CACHE / f"{key}_{target[0]}x{target[1]}_contain.jpg"
    bg.save(out, quality=91)
    return str(out)


def draw_logo_plate(c, w, h):
    BRAND.register_fonts()
    pad = min(7.0, w * 0.045)
    plate_h = min(62.0, h * 0.17)
    x, y = pad, h - pad - plate_h
    plate_w = w - 2 * pad
    c.setFillColor(WHITE); c.rect(x, y, plate_w, plate_h, stroke=0, fill=1)
    badge = min(36.0, plate_h * 0.70)
    BRAND.monogram(c, x + 5, y + (plate_h - badge) / 2, badge,
                   dark=BLUE, accent=RED, knock=WHITE)
    tx = x + badge + 10
    cap = min(11.0, max(6.0, w * 0.034))
    BRAND.caps(c, tx, y + plate_h * .61, "BACTIMED COMMUNITY", cap,
               BLUE, "Inter-600", cap * .025, max_w=plate_w - badge - 18)
    BRAND.caps(c, tx, y + plate_h * .39, "MEDICAL CENTRE (BCM)", cap,
               BLUE, "Manrope-800", cap * .015, max_w=plate_w - badge - 18)
    BRAND.label(c, tx, y + plate_h * .17, BRAND.SLOGAN, min(3.3, cap * .34),
                INK, "Inter-400", .08, max_w=plate_w - badge - 18)
    return y, plate_h, plate_w


def draw_photo_panel(c, panel, bleed):
    w, h, svc, photo = panel["w"], panel["h"], panel["service"], panel["photo"]
    caption_h = h * 0.32
    c.setFillColor(BLUE); c.rect(-bleed, -bleed, w + 2*bleed, h + 2*bleed, stroke=0, fill=1)
    if photo in FIT:
        path = contain_scene(photo, w, h - caption_h)
        c.drawImage(path, -bleed, caption_h, w + 2*bleed, h + bleed - caption_h)
    else:
        focus = PHOTO_FOCUS.get(photo, (0.5, 0.4))
        dpi = 85 if photo in FIT else 120
        path = P.prepare(photo, w, h - caption_h, focus, dpi=dpi,
                         zoom=1.0, fit=False)
        c.drawImage(path, -bleed, caption_h, w + 2*bleed, h + bleed - caption_h)
    c.setFillColor(BLUE); c.rect(-bleed, -bleed, w + 2*bleed, caption_h + bleed,
                                  stroke=0, fill=1)
    draw_logo_plate(c, w, h)
    margin = min(11.0, w * 0.065)
    maxw = w - 2 * margin
    cap = min(22.0, w * 0.105)
    lines, cap = wrap_fit(svc, maxw, cap, tracking=cap * 0.015)
    lead = cap * 1.08
    title_top = (caption_h - cap - 12.0 if len(lines) == 1
                 else caption_h - cap * 2.15 - 8.0)
    title_bottom = title_top - (len(lines) - 1) * lead
    band_bottom = max(0.0, title_bottom - cap * 0.28)
    c.setFillColor(LIGHT)
    c.rect(-bleed, band_bottom, w + 2*bleed, caption_h + bleed - band_bottom,
           stroke=0, fill=1)
    for i, line in enumerate(lines):
        BRAND.caps(c, margin, title_top - i * lead, line, cap, RED,
                   "Manrope-800", tracking=cap * 0.015, max_w=maxw)
    red_y = max(25.0, caption_h * 0.30 - (len(lines) - 1) * lead)
    c.setFillColor(RED); c.rect(margin, red_y, min(120.0, w * 0.55), 7.5, stroke=0, fill=1)
    sub = SUB.get(svc, "HEALTH SERVICES")
    sub_cap = min(5.0, max(3.6, w * 0.024))
    BRAND.label(c, margin, red_y - 9.5, sub, sub_cap, PALE, "Inter-600", 0.25,
                max_w=maxw)
    BRAND.label(c, margin, 8.0, panel["tel"], min(3.5, w * 0.018), WHITE,
                "Inter-500", 0.10)
    BRAND.label(c, w - margin, 8.0, panel["id"], min(3.2, w * 0.016), PALE,
                "Inter-500", 0.10, "right")


def draw_text_panel(c, panel, bleed):
    w, h, svc = panel["w"], panel["h"], panel["service"]
    c.setFillColor(BLUE); c.rect(-bleed, -bleed, w + 2*bleed, h + 2*bleed, stroke=0, fill=1)
    # Brand plate at top and a simple red motif make directory/access panes part
    # of the same system without inventing a service photograph.
    draw_logo_plate(c, w, h)
    margin = min(11.0, w * 0.065)
    cap = min(22.0, w * 0.10)
    lines, cap = wrap_fit(svc, w - 2*margin, cap, tracking=cap * .015)
    title_y = h - 112
    title_bottom = title_y - (len(lines) - 1) * cap * 1.1
    band_bottom = title_bottom - cap * .28
    band_top = title_y + cap * .80
    c.setFillColor(LIGHT)
    c.rect(-bleed, band_bottom, w + 2*bleed, band_top - band_bottom,
           stroke=0, fill=1)
    for i, line in enumerate(lines):
        BRAND.caps(c, margin, title_y - i * cap * 1.1, line, cap, RED,
                   "Manrope-800", tracking=cap*.015, max_w=w-2*margin)
    c.setFillColor(RED); c.rect(margin, title_y - len(lines)*cap*1.1 - 8,
                                min(120.0, w*.55), 7.5, stroke=0, fill=1)
    sub = SUB.get(svc, "")
    BRAND.label(c, margin, title_y - len(lines)*cap*1.1 - 24, sub,
                min(5.2, w*.025), PALE, "Inter-600", .25, max_w=w-2*margin)
    if svc == "OUR SERVICES":
        items = old.SERVICES
        top = title_y - len(lines)*cap*1.1 - 43
        col_gap = 6.0
        col_w = (w - 2*margin - col_gap) / 2
        line_h = min(8.0, (h * .47) / 8)
        fs = min(4.1, max(3.0, col_w * .048))
        for idx, item in enumerate(items):
            col, row = divmod(idx, 8)
            x = margin + col * (col_w + col_gap)
            yy = top - row * line_h
            c.setFillColor(RED); c.circle(x + 1.1, yy + 1.5, 0.9, stroke=0, fill=1)
            BRAND.label(c, x + 4, yy, item, fs, WHITE, "Inter-500", .03, max_w=col_w-4)
    elif svc == "OPEN 24 HOURS":
        items = old.OPEN24
        top = title_y - len(lines)*cap*1.1 - 52
        for idx, item in enumerate(items):
            yy = top - idx * 14
            c.setFillColor(RED); c.circle(margin+2, yy+2, 1.6, stroke=0, fill=1)
            BRAND.caps(c, margin+8, yy, item.upper(), 6.3, WHITE, "Inter-600", .1,
                       max_w=w-2*margin-8)
    BRAND.label(c, margin, 8.0, panel["tel"], min(3.5, w * .018), WHITE,
                "Inter-500", 0.1)
    BRAND.label(c, w-margin, 8.0, panel["id"], min(3.2, w*.016), PALE,
                "Inter-500", .1, "right")


def add_marks(c, w, h, page_w, page_h):
    c.saveState(); c.setStrokeColor(colors.black); c.setLineWidth(.25)
    x0, x1 = BLEED*mm, (BLEED+w)*mm
    y0, y1 = (SLUG+BLEED)*mm, (SLUG+BLEED+h)*mm
    l, gap = 5*mm, 1.5*mm
    for x in (x0, x1):
        for y in (y0, y1):
            if x == x0: c.line(x-l, y, x-gap, y)
            else: c.line(x+gap, y, x+l, y)
            if y == y0: c.line(x, y-l, x, y-gap)
            else: c.line(x, y+gap, x, y+l)
    c.restoreState()


def make_pdf(panel, path):
    """Print page with measured trim, crop marks, bleed and foot slug."""
    w,h=panel["w"],panel["h"]
    pw,ph=w+2*BLEED,h+2*BLEED+SLUG
    c=canvas.Canvas(str(path),pagesize=(pw*mm,ph*mm),pageCompression=1)
    c.setTitle(f"{panel['id']} — {panel['service']} — {w:g} × {h:g} cm trim + bleed")
    c.setAuthor("Bactimed Community Medical Centre (BCM)")
    c.setSubject("BCM red and blue door sticker; trim size shown in slug")
    c.setFillColor(BLUE); c.rect(0,0,pw*mm,ph*mm,stroke=0,fill=1)
    c.saveState(); c.translate(BLEED*mm,(BLEED+SLUG)*mm); c.scale(mm,mm)
    if panel["photo"]: draw_photo_panel(c,panel,BLEED)
    else: draw_text_panel(c,panel,BLEED)
    c.restoreState()
    c.setFillColor(WHITE); c.rect(0,0,pw*mm,SLUG*mm,stroke=0,fill=1)
    c.setFillColor(BLUE); c.setFont("Helvetica-Bold",7)
    c.drawString(3*mm,SLUG*mm-5*mm,
        f"{panel['id']}  |  {panel['service']}  |  TRIM {w:g} × {h:g} cm  |  {panel['film']}")
    c.setFillColor(INK); c.setFont("Helvetica",6)
    c.drawString(3*mm,SLUG*mm-10*mm,
        f"10 mm bleed (confirm with printer)  ·  BCM red/blue colourway")
    add_marks(c,w,h,pw,ph)
    c.showPage();c.save()


def make_trim_pdf(panel, path):
    """One-page artwork whose MediaBox is exactly the client's finished trim."""
    w,h=panel["w"],panel["h"]
    c=canvas.Canvas(str(path),pagesize=(w*mm,h*mm),pageCompression=1)
    c.setTitle(f"{panel['id']} — {panel['service']} — exact trim {w:g} × {h:g} cm")
    c.setAuthor("Bactimed Community Medical Centre (BCM)")
    c.setSubject("Exact finished trim size; use bleed PDF for print if requested")
    c.saveState();c.scale(mm,mm)
    if panel["photo"]:draw_photo_panel(c,panel,0)
    else:draw_text_panel(c,panel,0)
    c.restoreState();c.showPage();c.save()


def build_panels():
    if CACHE.exists(): shutil.rmtree(CACHE)
    for d in DOORS:
        seq=0; door_print=[]; door_trim=[]; data=[]
        for idx,(service,photo,w,h) in enumerate(d["panels"],1):
            seq+=1; global_id=sum(len(x["panels"]) for x in DOORS[:d["n"]-1])+idx
            panel={"id":f"D{d['n']}-P{idx}","service":service,"photo":photo,
                   "w":w*10,"h":h*10,"film":d["film"],"global":global_id}
            # Convert cm from client into mm for artwork math; labels preserve cm.
            panel["w_cm"],panel["h_cm"]=w,h
            panel["tel"]=("TEL 0788 323 815  ·  0754 132 715" if global_id<=18
                          else "TEL 0771 240 104  ·  0754 132 715")
            ddir=ART/f"door-{d['n']}"; ddir.mkdir(parents=True,exist_ok=True)
            path=ddir/f"{panel['id']}-{w:g}x{h:g}cm.pdf"
            make_pdf(panel,path);door_print.append(path)
            trimdir=OUT/"trim"/f"door-{d['n']}";trimdir.mkdir(parents=True,exist_ok=True)
            trim_path=trimdir/f"{panel['id']}-{w:g}x{h:g}cm-TRIM.pdf"
            make_trim_pdf(panel,trim_path);door_trim.append(trim_path)
            data.append(panel)
            # Exact-trim PDF also supplies a clean no-marks visual preview.
            doc=pdfium.PdfDocument(str(trim_path)); page=doc[0]
            scale=2.5
            raster=page.render(scale=scale).to_pil().convert('RGB')
            pdir=PREV/f"door-{d['n']}";pdir.mkdir(parents=True,exist_ok=True)
            raster.save(pdir/f"{panel['id']}.jpg",quality=90,optimize=True)
            doc.close()
        # Door-specific one-file proof, matching the independent print pages.
        writer=PdfWriter()
        for path in door_trim:
            writer.append(str(path))
        combined=OUT/f"BCM-Red-Blue-Door-{d['n']}-Panels.pdf"
        with combined.open('wb') as f: writer.write(f)
        d['built']=data;d['combined']=combined
        write_schedule(d)
    # Complete print set carries bleed; the separate proof has exact trim MediaBoxes.
    writer=PdfWriter(); trim_writer=PdfWriter()
    for d in DOORS:
        for path in sorted((ART/f"door-{d['n']}").glob('*.pdf')):
            writer.append(str(path))
        for path in sorted((OUT/'trim'/f"door-{d['n']}").glob('*.pdf')):
            trim_writer.append(str(path))
    with (OUT/'BCM-Red-Blue-Print-Files.pdf').open('wb') as f: writer.write(f)
    with (OUT/'BCM-Red-Blue-Trim-Size-Proof.pdf').open('wb') as f: trim_writer.write(f)
    make_package()
    write_index()
    write_readme()


def write_schedule(d):
    p=DOCS/f"BCM-Red-Blue-Door-{d['n']}-Schedule.pdf";p.parent.mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas(str(p),pagesize=(210*mm,297*mm))
    c.setFillColor(BLUE);c.rect(0,270*mm,210*mm,27*mm,stroke=0,fill=1)
    c.setFillColor(WHITE);c.setFont('Helvetica-Bold',17)
    c.drawString(14*mm,285*mm,f"BCM · RED / BLUE · DOOR {d['n']}")
    c.setFont('Helvetica',8);c.drawString(14*mm,277*mm,d['film']+'  |  Finished trim sizes')
    c.setFillColor(INK);c.setFont('Helvetica-Bold',8)
    y=255*mm
    for x,text in ((14,'PANEL'),(43,'SERVICE'),(123,'TRIM W × H'),(164,'IMAGE / CONTENT')):
        c.drawString(x*mm,y,text)
    c.setStrokeColor(RED);c.setLineWidth(1);c.line(14*mm,(y-3*mm),196*mm,(y-3*mm))
    y-=12*mm
    for p in d['built']:
        c.setFillColor(INK);c.setFont('Helvetica-Bold',8);c.drawString(14*mm,y,p['id'])
        c.setFont('Helvetica',8);c.drawString(43*mm,y,p['service'][:28])
        c.drawString(123*mm,y,f"{p['w_cm']:g} × {p['h_cm']:g} cm")
        label=(P.PHOTOS[p['photo']]['asset']+' · '+P.PHOTOS[p['photo']]['title'] if p['photo'] else 'Type only')
        c.setFont('Helvetica',6.5);c.drawString(164*mm,y,label[:35])
        y-=10*mm
    y-=8*mm
    c.setFont('Helvetica-Bold',8);c.setFillColor(BLUE);c.drawString(14*mm,y,'PRODUCTION NOTE')
    y-=6*mm;c.setFillColor(INK);c.setFont('Helvetica',7)
    notes=["Trim dimensions transcribed from client measurements; verify on the glass before print.",
           "PDF pages include 10 mm bleed and 20 mm foot slug; confirm printer requirements.",
           "Bleed/crop marks are outside finished trim. Do not scale artwork to fit paper.",
           "Door 3 is opaque white vinyl; doors 1, 2 and 4 are one-way vision film.",
           "Phone line follows the established 1–18 / 19–24 panel-number split."]
    for t in notes:
        c.drawString(14*mm,y,'• '+t);y-=5*mm
    c.save()


def write_index():
    cards=[]
    for d in DOORS:
        for p in d['built']:
            img=f"previews/door-{d['n']}/{p['id']}.jpg"
            pdf=f"print/door-{d['n']}/{p['id']}-{p['w_cm']:g}x{p['h_cm']:g}cm.pdf"
            cards.append(f'<article><a href="{pdf}"><img src="{img}" alt="{p["service"]}"></a><b>{p["id"]} · {p["service"]}</b><small>Door {d["n"]} · {p["w_cm"]:g} × {p["h_cm"]:g} cm</small></article>')
    html='''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BCM Red & Blue Door Stickers</title><style>
body{margin:0;background:#f3f4f6;color:#18233b;font:15px/1.45 Arial,sans-serif}header{background:#16457d;color:white;padding:32px 6vw;border-bottom:7px solid #c02125}h1{margin:0 0 8px}main{padding:28px 5vw}.door{margin:28px 0}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:16px}article{background:white;padding:10px;border:1px solid #a3d4e2}img{width:100%;height:auto;display:block;margin-bottom:8px}small{display:block;color:#58677e;margin-top:4px}a{color:#16457d}footer{padding:22px 6vw;border-top:1px solid #a3d4e2}
</style></head><body><header><h1>BCM · Red & Blue Sticker Set</h1><div>24 measured panels · individual print PDFs · exact finished trim sizes listed per panel</div></header><main>'''
    for d in DOORS:
        html+=f'<section class="door"><h2>Door {d["n"]}</h2><p>{d["film"]} · {len(d["built"])} panels · <a href="BCM-Red-Blue-Door-{d["n"]}-Panels.pdf">combined door proof</a> · <a href="schedules/BCM-Red-Blue-Door-{d["n"]}-Schedule.pdf">schedule</a></p><div class="grid">'
        html+=''.join(x for x in cards if f'D{d["n"]}-P' in x)
        html+='</div></section>'
    html+="</main><footer>Color reference: the user's supplied red/blue invoice. Photographs and AI provenance are itemized in README.md. Print bleed values are artwork allowances; confirm with printer/installer.</footer></body></html>"
    (OUT/'index.html').write_text(html)


def write_readme():
    rows=[]
    for d in DOORS:
        rows.append(f"\n## Door {d['n']} — {d['film']}\n\n| Panel | Service | Finished trim (W × H) | Image/content | Source |\n|---|---|---:|---|---|")
        for p in d['built']:
            if p['photo']:
                ph=P.PHOTOS[p['photo']]
                provenance=(f"AI-generated: {ph['title']}" if ph.get('ai_generated') else
                            f"{ph['creator']} · Pexels {ph['id']}")
                content=ph['title'];src=provenance
            else: content='Typography only';src='No photograph'
            rows.append(f"| {p['id']} | {p['service']} | {p['w_cm']:g} × {p['h_cm']:g} cm | {content} | {src} |")
    text='''# BCM Medical Centre — red/blue door sticker set

This colourway follows the client's supplied BCM sticker reference, with a slightly brighter navy (#16457D), red (#C02125), pale blue (#A3D4E2), white and light grey (#F3F4F6). Service headings are red on a light-grey band for stronger red lettering and clear contrast. The approved BCM identity, services and photo subjects are retained, with the user's requested surgery update: Door 2 P2 is SURGERIES, listing major surgeries, minor surgeries and C-section deliveries; Door 3 P4 is C-SECTION / DELIVERIES. Door 1 and Door 2 use the four panels the client selected; Doors 3 and 4 have eight panels each. The vector B monogram is a recreation from the earlier approved set; replace it only if BCM provides an official master artwork.

Finished measurements below are the client's **width × length/height** values, not inferred from the former panes. The print PDFs include 10 mm bleed and a 20 mm slug, carried over as an artwork allowance; **confirm required bleed, crop marks and film handling with the printer/installer before production**. No file should be scaled to fit another size. Door 3 remains opaque white vinyl; Doors 1, 2 and 4 remain one-way vision film.

Panel counts and the current user-approved trim schedule:

- Door 1: 2 × 35 × 39.4 cm; 2 × 32.3 × 38.2 cm.
- Door 2: 2 × 35 × 39.5 cm; 2 × 32.5 × 38.2 cm.
- Door 3: 2 × 20 × 39.5 cm; 4 × 18 × 38.5 cm; 2 × 20 × 39 cm.
- Door 4: same eight-panel mix as Door 3.

## Deliverables

- `print/door-N/` — one bleed-ready PDF per sticker.
- `trim/door-N/` — individual exact-trim PDFs; their page boxes equal the measured size.
- `BCM-Red-Blue-Door-N-Panels.pdf` — combined exact-trim proof for each door.
- `BCM-Red-Blue-Trim-Size-Proof.pdf` — exact-trim pages for all doors.
- `BCM-Red-Blue-Print-Files.pdf` — combined bleed-ready print pages for all doors.
- `schedules/` — trim sizes, image subjects and film schedule per door.
- `previews/` and `index.html` — visual review.

## Photography and image rights

Stock photographs remain the previously selected Pexels images; their IDs and creators are recorded panel by panel below. Pexels' standard free-use terms were used in the prior BCM package; reconfirm current licensing at print release. The Orthopaedics, Family Planning and C-section scenes are AI-generated at the client's request, depict fictional people, and are not Pexels images. AI-04 (C-section) is 768 × 1376 px; have the printer review its output at the 20 × 39.5 cm trim before production. Some stock frames have an AI colour retouch noted in the source door package. The panel photographs are not BCM staff or patients.

The 0788 323 815 / 0754 132 715 line is used on global panels 1–18; global panels 19–24 retain 0771 240 104 / 0754 132 715, per the client's established instruction. Check that this split still matches current panel numbering before print.

'''+'\n'.join(rows)+'\n'
    (OUT/'README.md').write_text(text)


def make_package():
    zpath=OUT/'BCM-Red-Blue-Door-Stickers.zip'
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in [*ART.rglob('*.pdf'),*(OUT/'trim').rglob('*.pdf'),*PREV.rglob('*.jpg'),*DOCS.rglob('*.pdf'),
                  OUT/'BCM-Red-Blue-Print-Files.pdf',OUT/'BCM-Red-Blue-Trim-Size-Proof.pdf',
                  *(OUT/f"BCM-Red-Blue-Door-{n}-Panels.pdf" for n in range(1,5)),
                  OUT/'README.md',OUT/'index.html']:
            if p.exists():z.write(p,p.relative_to(OUT))


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for d in DOORS:
        ddir=ART/f"door-{d['n']}"
        if ddir.exists(): shutil.rmtree(ddir)
    for p in (PREV,DOCS,OUT/"trim"):
        if p.exists(): shutil.rmtree(p)
    build_panels()
    print('Built 24 individually measured red/blue sticker PDFs.')
    print(f'Preview: {OUT / "index.html"}')
    print(f'Package: {OUT / "BCM-Red-Blue-Door-Stickers.zip"}')

if __name__=='__main__':
    main()
