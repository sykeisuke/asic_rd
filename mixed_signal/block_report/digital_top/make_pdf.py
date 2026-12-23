"""digital_top -> digital_top_slides.pdf (16:9, one figure per page).

Order: fig/digital_slide01..89, then the failure slides fig/f*.png (fig_f*.py) by name, then digital_slide90...
Block figures are placed as vector graphics; links a slide declared are added; check/pNN.png + check/titles.txt
are written for looking at the pages. Run (host venv): python make_pdf.py   (everything: python build.py)
"""
import glob
import json
import os

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "digital_top_slides.pdf")
W, H = 960, 540
BR = os.path.dirname(HERE)
nvec = 0

main = sorted(glob.glob(os.path.join(HERE, "fig", "digital_slide*.png")))
end = [p for p in main if os.path.basename(p) >= "digital_slide90"]
pngs = [p for p in main if p not in end] + sorted(glob.glob(os.path.join(HERE, "fig", "f[0-9]*.png"))) + end
doc = pymupdf.open()
titles = []
for p in pngs:
    page = doc.new_page(width=W, height=H)
    page.insert_image(pymupdf.Rect(0, 0, W, H), filename=p)
    meta = {"title": os.path.basename(p)[:-4], "links": []}
    if os.path.exists(p[:-4] + ".json"):
        meta.update(json.load(open(p[:-4] + ".json")))
    titles.append("%d. %s" % (len(titles) + 1, meta["title"]))
    for x0, y0, x1, y1, rel, crop in meta.get("vectors", []):      # block figures as vector graphics over their raster copy
        src = pymupdf.open(os.path.join(BR, rel))
        r = src[0].rect
        clip = pymupdf.Rect(r.x0 + crop[0] * r.width, r.y0 + crop[1] * r.height, r.x0 + crop[2] * r.width,
                            r.y0 + crop[3] * r.height) if crop else None
        page.show_pdf_page(pymupdf.Rect(x0 * W, (1 - y1) * H, x1 * W, (1 - y0) * H), src, 0, clip=clip)
        nvec += 1
    for x0, y0, x1, y1, uri in meta["links"]:
        page.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(x0 * W, (1 - y1) * H, x1 * W, (1 - y0) * H),
                          "uri": uri})
doc.set_metadata({"title": "The digital part and the chip top of the waveform-sampling chip"})
doc.save(OUT, garbage=4, deflate=True)
print("wrote %s: %d pages, %d vector figures, %.1f MB" % (os.path.basename(OUT), doc.page_count, nvec, os.path.getsize(OUT) / 1e6))
os.makedirs(os.path.join(HERE, "check"), exist_ok=True)
for f in glob.glob(os.path.join(HERE, "check", "p*.png")):
    os.remove(f)
for i, page in enumerate(doc):
    page.get_pixmap(dpi=100).save(os.path.join(HERE, "check", "p%02d.png" % (i + 1)))
open(os.path.join(HERE, "check", "titles.txt"), "w", encoding="utf-8").write("\n".join(titles) + "\n")
