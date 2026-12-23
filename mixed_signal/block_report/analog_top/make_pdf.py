"""analog_top -> analog_top_slides.pdf (16:9, one figure per page): the one deck of the analog macro.

Each picture is a whole slide (fig_oNN_*.py, fig_fNN_*.py; look of slide_kit.py). This puts them in the order of
pages.py, adds the links a slide declared (a "page:<tag>" link goes to that page) and the outline, and writes
check/pNN.png + check/titles.txt (not in git).
Run (host venv): source /root/github/asic_rd/asic/bin/activate && python make_pdf.py
(all slides first: python build.py)
"""
import glob
import io
import json
import os
import zlib

import pymupdf
from PIL import Image

import pages

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "analog_top_slides.pdf")
W, H = 960, 540
BR = os.path.dirname(HERE)
nvec = 0

SECTIONS = [("o01", "Overview"), ("o08", "The blocks"), ("o31", "The macro in simulation"), ("o33", "Noise of one cell"),
            ("o17", "Layout"), ("o24", "Chip and digital part"), ("o28", "What failed and what is open")]


def place_picture(page, png):
    """The slide picture over the whole page, as JPEG or as a palette image, whichever is smaller."""
    im = Image.open(png)
    pal = im if im.mode == "P" else im.convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    raw, jpg = zlib.compress(pal.tobytes(), 9), io.BytesIO()
    im.convert("RGB").save(jpg, "JPEG", quality=88, subsampling=0)
    rect = pymupdf.Rect(0, 0, W, H)
    if len(jpg.getvalue()) < len(raw):
        page.insert_image(rect, stream=jpg.getvalue())
        return
    dot = io.BytesIO()                                   # a placeholder image, then its data replaced by the palette image
    Image.new("RGB", (16, 9), tuple(len(titles) * k % 251 for k in (1, 7, 13))).save(dot, "PNG")
    x = page.insert_image(rect, stream=dot.getvalue())
    colours = bytes(pal.getpalette("RGB"))
    doc.update_object(x, "<</Type/XObject/Subtype/Image/Width %d/Height %d/BitsPerComponent 8/ColorSpace[/Indexed/DeviceRGB %d<%s>]>>"
                      % (pal.width, pal.height, len(colours) // 3 - 1, colours.hex()))
    doc.update_stream(x, pal.tobytes(), new=True, compress=True)


doc = pymupdf.open()
titles, metas = [], []
for tag in pages.tags():
    p = pages.png(tag)
    if p is None:
        raise SystemExit("no picture for %s: run build.py" % pages.scripts()[tag])
    page = doc.new_page(width=W, height=H)
    place_picture(page, p)
    meta = json.load(open(p[:-4] + ".json"))
    metas.append(meta)
    titles.append(meta["title"].replace("$_{DD}$", "_DD"))
    for x0, y0, x1, y1, rel, crop in meta.get("vectors", []):      # block figures as vector graphics over their raster copy
        src = pymupdf.open(os.path.join(BR, rel))
        r = src[0].rect
        clip = pymupdf.Rect(r.x0 + crop[0] * r.width, r.y0 + crop[1] * r.height, r.x0 + crop[2] * r.width,
                            r.y0 + crop[3] * r.height) if crop else None
        page.show_pdf_page(pymupdf.Rect(x0 * W, (1 - y1) * H, x1 * W, (1 - y0) * H), src, 0, clip=clip)
        nvec += 1
for i, meta in enumerate(metas):
    for x0, y0, x1, y1, uri in meta.get("links", []):
        box = pymupdf.Rect(x0 * W, (1 - y1) * H, x1 * W, (1 - y0) * H)
        if uri.startswith("page:"):
            doc[i].insert_link({"kind": pymupdf.LINK_GOTO, "from": box, "page": pages.page(uri[5:]) - 1,
                                "to": pymupdf.Point(0, 0)})
        else:
            if "://" not in uri and not os.path.exists(os.path.join(HERE, uri.split("#")[0])):
                print("LINK TARGET MISSING: page %d: %s" % (i + 1, uri))
            doc[i].insert_link({"kind": pymupdf.LINK_URI, "from": box, "uri": uri})
starts = {pages.page(t): s for t, s in SECTIONS}
toc = []
for i, t in enumerate(titles):
    if i + 1 in starts:
        toc.append([1, starts[i + 1], i + 1])
    toc.append([2, t, i + 1])
doc.set_toc(toc)
doc.set_metadata({"title": "The analog macro of the waveform-sampling chip"})
doc.save(OUT, garbage=4, deflate=True)
print("wrote %s: %d pages, %d vector figures, %.1f MB" % (OUT, doc.page_count, nvec, os.path.getsize(OUT) / 1e6))
os.makedirs(os.path.join(HERE, "check"), exist_ok=True)
for f in glob.glob(os.path.join(HERE, "check", "p*.png")):
    os.remove(f)
for i, page in enumerate(doc):
    page.get_pixmap(dpi=100).save(os.path.join(HERE, "check", "p%02d.png" % (i + 1)))
open(os.path.join(HERE, "check", "titles.txt"), "w").write(
    "".join("%d. %s\n" % (i + 1, t) for i, t in enumerate(titles)))
