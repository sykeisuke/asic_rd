#!/usr/bin/env python3
"""prep_images.py -- crop the rendered schematic sheets and layout renders for the slides.

Reads the renders the block flows wrote (mixed_signal/<block>/assets, analog_layout/<block>/assets)
and writes fig/sch_<name>.png and fig/lay_<name>.png. Nothing is drawn on them here:
  - an xschem sheet loses its footer stamp (logo, file name, date) and its white margin;
  - a layout render loses its white margin.
A render that does not exist is reported and left out (the slide then says so).
"""
import os

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MS = os.path.join(ROOT, "mixed_signal")
FIG = os.path.join(HERE, "fig")
os.makedirs(FIG, exist_ok=True)
MAXW = 2000

SCH = {      # name -> (sheet, optional crop box in fractions of the sheet x0 y0 x1 y1)
    "analog_top": ("Analog_top/assets/analog_top.png", None),
    "cell": ("Analog_top/assets/atop_cell.png", None),
    "comparator": ("Analog_top/assets/comparator_d.png", None),
    "bias_gen": ("Analog_top/assets/bias_gen_s.png", None),
    "latch": ("latch/assets/latch_xschem.png", None),
    "sample_seq": ("sample_seq/assets/sample_seq.png", None),
    "seq_clkgen": ("sample_seq/assets/seq_clkgen.png", None),
    "midref_buf": ("midrail_ref/assets/midref_buf.png", None),
    "midref_div": ("midrail_ref/assets/midref_div.png", None),
    "vrlo_ref": ("vrlo_ref/assets/vrlo_ref.png", None),
    "ramp_simple": ("ramp_simple/assets/ramp_simple_xschem.png", None),
    "ic_source": ("ic_source/assets/ic_source_xschem.png", None),
}
LAY = {
    "analog_top": "analog_layout/Analog_top/assets/wsa_analog_top.png",
    "analog_top_wiring": "analog_layout/Analog_top/assets/wsa_analog_top_wiring.png",
    "cell_sw": "analog_layout/atop_sw/assets/atop_sw.png",
    "cell_sw_nomim": "analog_layout/atop_sw/assets/atop_sw_nomim.png",
    "comparator": "analog_layout/misc/assets/comparator_sk.png",
    "dig": "analog_layout/atop_dig/assets/atop_dig_nowell.png",
    "bias_gen": "analog_layout/bias_gen_s/assets/bias_gen_s_nomim.png",
    "bias_gen_mim": "analog_layout/bias_gen_s/assets/bias_gen_s.png",
    "midref": "analog_layout/midrail_ref/assets/midref_nomim.png",
    "vrlo_ref": "analog_layout/vrlo_ref/assets/vrlo_ref_nomim.png",
    "ramp_simple": "analog_layout/ramp_simple/assets/ramp_simple.png",
    "ic_source": "analog_layout/ic_source/assets/ic_source.png",
    "ic_source_nomim": "analog_layout/ic_source/assets/ic_source_nomim.png",
}


WHITEOUT = {"analog_top": (0.0, 0.79, 0.27, 0.845)}
NO_FOOTER = ("latch", "seq_clkgen", "ic_source")      # sheets rendered without the xschem footer


def to_light(a):
    """a render on a black background -> the same picture on white: lightness inverted, hue and
    saturation kept (so every layer / net keeps its colour family). Light renders pass unchanged."""
    if np.median(a.max(axis=2)) > 128:
        return a
    f = a.astype(np.float32) / 255.0
    mx, mn = f.max(axis=2, keepdims=True), f.min(axis=2, keepdims=True)
    out = f + (1.0 - mx - mn)                 # L -> 1 - L in HSL, chroma unchanged
    out = out * (0.55 + 0.45 * out.min(axis=2, keepdims=True))   # saturated colours darker: readable on white
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def content_box(a, pad):
    """bbox of the non-white pixels of an RGB array, padded."""
    nz = (a.min(axis=2) < 245)
    ys, xs = np.where(nz.any(axis=1))[0], np.where(nz.any(axis=0))[0]
    if not len(ys):
        return 0, 0, a.shape[1], a.shape[0]
    return (max(0, xs[0] - pad), max(0, ys[0] - pad), min(a.shape[1], xs[-1] + pad), min(a.shape[0], ys[-1] + pad))


def strip_footer(a):
    dark = np.median(a.max(axis=2)) < 128
    if dark:                                   # work on the negative, give the sheet back as it came
        b, found = strip_footer(255 - a)
        return 255 - b, found
    return _strip_footer(a)


def _strip_footer(a):
    """white out the xschem footer: the red logo (a long run of red in a row), the text right of it
    and the file-name line under it."""
    red = (a[:, :, 0] > 150) & (a[:, :, 1] < 70) & (a[:, :, 2] < 50)
    red |= (a[:, :, 0] < 105) & (a[:, :, 1] > 185) & (a[:, :, 2] > 205)      # the logo's red on a negative
    h, w = red.shape
    need = max(12, w // 130)
    # rows that hold a horizontal run of red at least `need` long, in the left 20 % of the sheet
    k = np.ones(need, dtype=int)
    rows = [y for y in range(h // 2, h) if (np.convolve(red[y, :w // 5].astype(int), k, "valid") >= need).any()]
    if not rows:
        return a, False
    y1 = rows[-1]                                   # the lowest cluster of such rows is the logo
    y0 = y1
    for y in reversed(rows):
        if y0 - y > 6:
            break
        y0 = y
    hh = y1 - y0
    ya, yb = max(0, y0 - hh // 2), min(h, y1 + int(1.1 * hh))
    band = (a[ya:yb].min(axis=2) < 200).any(axis=0)
    xs = np.where(band)[0]
    if hh < 8 or not len(xs):
        return a, False
    x_end, gap = xs[0], int(0.035 * w)          # extend right over the footer text until a wide gap
    for x in xs:
        if x - x_end > gap:
            break
        x_end = x
    a = a.copy()
    a[ya:yb, :min(w, x_end + 8)] = 255
    return a, True


def save(a, name):
    im = Image.fromarray(a)
    if im.width > MAXW:
        im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
    im.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(os.path.join(FIG, name + ".png"), optimize=True)
    return im.size


for name, (rel, box) in SCH.items():
    p = os.path.join(MS, rel)
    if not os.path.exists(p):
        print("MISSING schematic render:", rel)
        continue
    a = np.asarray(Image.open(p).convert("RGB"))
    a, found = strip_footer(a) if name not in NO_FOOTER else (a, False)
    if name in WHITEOUT:                       # footer too small for the detector: its place on the sheet
        h, w = a.shape[:2]
        fx0, fy0, fx1, fy1 = WHITEOUT[name]
        a = a.copy()
        a[int(fy0 * h):int(fy1 * h), int(fx0 * w):int(fx1 * w)] = 255
        found = True
    a = to_light(a)
    if box:
        h, w = a.shape[:2]
        a = a[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)]
    x0, y0, x1, y1 = content_box(a, 14)
    print("sch_%-12s" % name, save(a[y0:y1, x0:x1], "sch_" + name), "footer removed" if found else "NO FOOTER FOUND")

for name, rel in LAY.items():
    p = os.path.join(MS, rel)
    if not os.path.exists(p):
        print("MISSING layout render:", rel)
        continue
    a = to_light(np.asarray(Image.open(p).convert("RGB")))
    x0, y0, x1, y1 = content_box(a, 6)
    print("lay_%-12s" % name, save(a[y0:y1, x0:x1], "lay_" + name))

# contact sheet for checking the crops (not used on a slide)
names = sorted(f for f in os.listdir(FIG) if f.startswith("sch_"))
tw, th, cols = 800, 520, 4
sheet = Image.new("RGB", (cols * tw, ((len(names) + cols - 1) // cols) * th), "white")
for i, f in enumerate(names):
    im = Image.open(os.path.join(FIG, f))
    im.thumbnail((tw - 10, th - 10))
    sheet.paste(im, ((i % cols) * tw + 5, (i // cols) * th + 5))
os.makedirs(os.path.join(HERE, "check"), exist_ok=True)
sheet.save(os.path.join(HERE, "check", "contact.png"))
print(names)
