"""config_register -> config_register_slides.pdf (16:9, one figure per page).

Each fig/config_register_slideNN_*.png is a whole slide; this only puts them in order.
Run (host venv): source /root/github/asic_rd/asic/bin/activate && python make_pdf.py
"""
import glob
import os

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "config_register_slides.pdf")
W, H = 960, 540

pngs = sorted(glob.glob(os.path.join(HERE, "fig", "config_register_slide*.png")))
doc = pymupdf.open()
for p in pngs:
    page = doc.new_page(width=W, height=H)
    page.insert_image(pymupdf.Rect(0, 0, W, H), filename=p)
doc.set_metadata({"title": "Configuration register: a proposal, step by step"})
doc.save(OUT, garbage=4, deflate=True)
print("wrote %s: %d pages, %.1f MB" % (OUT, doc.page_count, os.path.getsize(OUT) / 1e6))
os.makedirs(os.path.join(HERE, "check"), exist_ok=True)
for i, page in enumerate(doc):
    page.get_pixmap(dpi=100).save(os.path.join(HERE, "check", "p%02d.png" % (i + 1)))
