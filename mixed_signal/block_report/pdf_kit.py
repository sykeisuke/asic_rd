"""Shared page helpers of the slide PDFs (<block>/make_pdf.py): page size, colours, header,
footer, bullets and the figure + bullets page. A caller sets HERE to its own folder;
figure paths are relative to it.
"""
import io
import os

import pymupdf
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FONTDIR = "/usr/share/fonts/truetype/dejavu"

W, H = 960, 540          # 16:9 page in pt
M = 36                   # side margin
ACCENT = (0.10, 0.23, 0.45)
GREY = (0.45, 0.45, 0.45)

CSS = """
@font-face {font-family: dv; src: url(DejaVuSans.ttf);}
@font-face {font-family: dv; src: url(DejaVuSans-Bold.ttf); font-weight: bold;}
* {font-family: dv;}
body {font-size: 10.5pt; color: #222; line-height: 1.32;}
ul {margin: 0; padding-left: 14pt;}
li {margin-bottom: 5pt;}
.fail {color: #b3261e; font-weight: bold;}
.pass {color: #1e7a34; font-weight: bold;}
.open {color: #9a6700; font-weight: bold;}
table {border-collapse: collapse; width: 100%;}
td, th {border-bottom: 0.5pt solid #bbb; padding: 2.5pt 4pt; font-size: 9.2pt; vertical-align: top;}
th {text-align: left; color: #1a3a73;}
h3 {font-size: 11.5pt; color: #1a3a73; margin: 0 0 4pt 0;}
"""
ARCH = pymupdf.Archive(FONTDIR)

F = "<span class='fail'>FAIL</span>"
P = "<span class='pass'>PASS</span>"
O = "<span class='open'>OPEN</span>"


def image_bytes(path, max_px=2000):
    im = Image.open(path)
    if im.mode not in ("RGB", "L"):
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
        im = bg
    if im.size[0] > max_px:
        h = round(im.size[1] * max_px / im.size[0])
        im = im.resize((max_px, h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue(), im.size[0] / im.size[1]


def html(page, rect, body, warn=""):
    spare, scale = page.insert_htmlbox(rect, body, css=CSS, archive=ARCH)
    if spare < 0 or scale < 0.999:
        print(f"  note: text scaled {scale:.2f} on page {page.number + 1} {warn}")


def header(page, section, title, headline):
    page.draw_rect(pymupdf.Rect(0, 0, W, 6), color=None, fill=ACCENT)
    html(page, pymupdf.Rect(M, 14, W - M, 30),
         f"<div style='font-size:9pt;color:#6b7a90'>{section}</div>")
    html(page, pymupdf.Rect(M, 28, W - M, 58),
         f"<div style='font-size:19pt;font-weight:bold;color:#1a3a73'>{title}</div>")
    html(page, pymupdf.Rect(M, 58, W - M, 92),
         f"<div style='font-size:11.5pt;font-weight:bold;color:#333'>{headline}</div>")


def footer(page, record, n, total):
    page.draw_line((M, H - 26), (W - M, H - 26), color=(0.8, 0.8, 0.8), width=0.5)
    html(page, pymupdf.Rect(M, H - 23, W - M - 60, H - 6),
         f"<div style='font-size:7.5pt;color:#777'>Record: {record}</div>")
    html(page, pymupdf.Rect(W - M - 60, H - 23, W - M, H - 6),
         f"<div style='font-size:7.5pt;color:#777;text-align:right'>{n} / {total}</div>")


def bullets(items):
    return "<ul>" + "".join(f"<li>{b}</li>" for b in items) + "</ul>"


def slide(doc, s, n, total):
    section, title, headline, fig, items, record = s
    page = doc.new_page(width=W, height=H)
    header(page, section, title, headline)
    data, ar = image_bytes(os.path.join(HERE, fig))
    top, bot = 96, H - 32
    if ar >= 2.4:                       # wide figure on top, bullets below
        fh = min(285, (W - 2 * M) / ar)
        fw = fh * ar
        x0 = (W - fw) / 2
        page.insert_image(pymupdf.Rect(x0, top, x0 + fw, top + fh), stream=data)
        html(page, pymupdf.Rect(M + 10, top + fh + 10, W - M - 10, bot), bullets(items), title)
    else:                               # figure left, bullets right
        fw = min(575, (bot - top) * ar)
        fh = fw / ar
        y0 = top + max(0, (bot - top - fh) / 2 - 10)
        page.insert_image(pymupdf.Rect(M, y0, M + fw, y0 + fh), stream=data)
        html(page, pymupdf.Rect(M + fw + 18, top + 4, W - M, bot), bullets(items), title)
    footer(page, record, n, total)
